"""FastAPI routes for proxy service."""

import json
import logging
import traceback
from datetime import datetime

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, StreamingResponse

from converter import convert_responses_to_chat
from parser import parse_tool_calls
from response_converter import convert_json_to_responses_sse

logger = logging.getLogger("proxy")
router = APIRouter()


def _extract_json_from_sse(text):
    t = text.strip()
    if t.startswith("data:"):
        t = t[5:].strip()
    if t.endswith("[DONE]"):
        t = t[:-6].strip()
    return t


async def _do_proxy(request, target_url, api_key, target_model, tools_mode, is_responses_api):
    rid = datetime.now().strftime("%H%M%S_%f")
    logger.info("=" * 50)
    logger.info("[%s] New request (responses_api=%s)", rid, is_responses_api)

    try:
        body = await request.json()
    except Exception as e:
        return JSONResponse(status_code=400, content={"error": str(e)})

    orig_model = body.get("model", "?")
    if is_responses_api:
        body = convert_responses_to_chat(body, target_model, tools_mode)
    else:
        body["model"] = target_model
    logger.info("[%s] Model: %s -> %s", rid, orig_model, target_model)

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    for k, v in request.headers.items():
        if k.lower() not in ("host", "authorization", "content-type", "content-length", "accept"):
            headers[k] = v

    client = httpx.AsyncClient(timeout=300.0)
    try:
        resp = await client.send(client.build_request("POST", target_url, json=body, headers=headers), stream=True)
        ct = resp.headers.get("content-type", "")
        logger.info("[%s] Upstream %d, Content-Type: %s", rid, resp.status_code, ct)

        if resp.status_code != 200:
            err = (await resp.aread()).decode("utf-8", errors="replace")
            logger.error("[%s] Upstream error: %s", rid, err[:500])
            await resp.aclose(); await client.aclose()
            return JSONResponse(status_code=resp.status_code, content={"error": err})

        # Non-stream response
        if "text/event-stream" not in ct:
            txt = (await resp.aread()).decode("utf-8", errors="replace")
            jtxt = _extract_json_from_sse(txt)
            try:
                rj = json.loads(jtxt)
            except json.JSONDecodeError:
                logger.error("[%s] JSON parse failed: %s", rid, jtxt[:300])
                await resp.aclose(); await client.aclose()
                return JSONResponse(status_code=502, content={"error": "Invalid JSON from upstream"})
            if tools_mode == "emulate":
                logger.debug("[%s] Before parse: content=%s", rid, str(rj.get("choices", [{}])[0].get("message", {}).get("content", ""))[:500])
                rj = parse_tool_calls(rj, rid)
                logger.debug("[%s] After parse: tool_calls=%s", rid, rj.get("choices", [{}])[0].get("message", {}).get("tool_calls"))
            await resp.aclose(); await client.aclose()

            # Responses API: convert to SSE event stream
            if is_responses_api:
                events = convert_json_to_responses_sse(rj, rid, target_model)
                async def event_gen():
                    for ev in events:
                        yield ev.encode("utf-8")
                return StreamingResponse(event_gen(), media_type="text/event-stream",
                                         headers={"Cache-Control": "no-cache", "Connection": "keep-alive"})

            return JSONResponse(content=rj)

        # Stream response (non-emulate)
        if is_responses_api:
            # Stream + Responses API: buffer and convert
            async def gen():
                buffer = ""
                try:
                    async for chunk in resp.aiter_bytes():
                        buffer += chunk.decode("utf-8", errors="replace")
                finally:
                    await resp.aclose(); await client.aclose()

                # Parse buffered Chat Completions SSE
                rj = None
                for line in buffer.split("\n"):
                    if line.startswith("data: ") and "[DONE]" not in line:
                        try:
                            rj = json.loads(line[6:])
                        except json.JSONDecodeError:
                            pass
                if rj:
                    if tools_mode == "emulate":
                        rj = parse_tool_calls(rj, rid)
                    for ev in convert_json_to_responses_sse(rj, rid, target_model):
                        yield ev.encode("utf-8")

            return StreamingResponse(gen(), media_type="text/event-stream",
                                     headers={"Cache-Control": "no-cache", "Connection": "keep-alive"})

        # Stream response (Chat Completions passthrough)
        async def gen():
            try:
                async for chunk in resp.aiter_bytes():
                    yield chunk
            finally:
                await resp.aclose(); await client.aclose()

        return StreamingResponse(gen(), media_type="text/event-stream",
                                 headers={"Content-Type": "text/event-stream",
                                          "Cache-Control": "no-cache", "Connection": "keep-alive"})

    except httpx.ConnectError as e:
        return JSONResponse(status_code=502, content={"error": f"Connection error: {e}"})
    except httpx.TimeoutException as e:
        return JSONResponse(status_code=504, content={"error": f"Timeout: {e}"})
    except Exception as e:
        logger.error("[%s] Error: %s", rid, traceback.format_exc())
        return JSONResponse(status_code=500, content={"error": str(e)})


def create_routes(config):
    target = config["target_base_url"].rstrip("/")
    key = config["api_key"]
    model = config.get("target_model", "gpt-3.5-turbo")
    mode = config.get("tools_mode", "convert")
    url = f"{target}/chat/completions"

    @router.post("/v1/responses")
    async def proxy_responses(request: Request):
        return await _do_proxy(request, url, key, model, mode, True)

    @router.post("/v1/chat/completions")
    async def proxy_chat(request: Request):
        return await _do_proxy(request, url, key, model, mode, False)
