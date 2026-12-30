"""Convert Chat Completions response to Responses API SSE event stream."""

import json
import logging
import uuid
from datetime import datetime

logger = logging.getLogger("proxy")


def _now_ts():
    return int(datetime.now().timestamp())


def _make_sse(event_type, data):
    return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def convert_json_to_responses_sse(resp_json, request_id, target_model):
    """Convert a Chat Completions JSON response to Responses API SSE events."""
    resp_id = f"resp_{uuid.uuid4().hex[:12]}"
    item_id = f"msg_{uuid.uuid4().hex[:12]}"

    choices = resp_json.get("choices", [])
    content = ""
    tool_calls = None
    finish_reason = "stop"

    if choices:
        msg = choices[0].get("message", {})
        content = msg.get("content", "") or ""
        tool_calls = msg.get("tool_calls")
        finish_reason = choices[0].get("finish_reason", "stop")

    events = []

    # response.created
    events.append(_make_sse("response.created", {
        "type": "response.created",
        "response": {
            "id": resp_id, "object": "response", "created_at": _now_ts(),
            "status": "in_progress", "output": [], "model": target_model
        }
    }))

    if tool_calls:
        # Function call output
        for i, tc in enumerate(tool_calls):
            fn = tc.get("function", {})
            call_id = tc.get("id") or tc.get("call_id") or f"call_{uuid.uuid4().hex[:12]}"
            item = {
                "type": "function_call",
                "id": call_id,
                "call_id": call_id,
                "name": fn.get("name", ""),
                "arguments": fn.get("arguments", "{}"),
            }
            events.append(_make_sse("response.output_item.added", {
                "type": "response.output_item.added",
                "output_index": i,
                "item": item
            }))
            events.append(_make_sse("response.output_item.done", {
                "type": "response.output_item.done",
                "output_index": i,
                "item": item
            }))
    else:
        # Text output
        events.append(_make_sse("response.output_item.added", {
            "type": "response.output_item.added",
            "output_index": 0,
            "item": {"id": item_id, "type": "message", "role": "assistant", "status": "in_progress", "content": []}
        }))
        events.append(_make_sse("response.content_part.added", {
            "type": "response.content_part.added",
            "output_index": 0, "content_index": 0,
            "part": {"type": "output_text", "text": "", "annotations": []}
        }))
        events.append(_make_sse("response.output_text.delta", {
            "type": "response.output_text.delta",
            "output_index": 0, "content_index": 0,
            "delta": content
        }))
        events.append(_make_sse("response.content_part.done", {
            "type": "response.content_part.done",
            "output_index": 0, "content_index": 0,
            "part": {"type": "output_text", "text": content, "annotations": []}
        }))
        events.append(_make_sse("response.output_item.done", {
            "type": "response.output_item.done",
            "output_index": 0,
            "item": {
                "id": item_id, "type": "message", "role": "assistant", "status": "completed",
                "content": [{"type": "output_text", "text": content, "annotations": []}]
            }
        }))

    # response.completed
    output_items = []
    if tool_calls:
        for tc in tool_calls:
            fn = tc.get("function", {})
            call_id = tc.get("id") or tc.get("call_id") or f"call_{uuid.uuid4().hex[:12]}"
            output_items.append({
                "type": "function_call",
                "id": call_id,
                "call_id": call_id,
                "name": fn.get("name", ""),
                "arguments": fn.get("arguments", "{}"),
            })
    elif content:
        output_items.append({
            "id": item_id, "type": "message", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": content, "annotations": []}]
        })

    events.append(_make_sse("response.completed", {
        "type": "response.completed",
        "response": {
            "id": resp_id, "object": "response", "created_at": _now_ts(),
            "status": "completed", "output": output_items, "model": target_model
        }
    }))

    logger.info("[%s] Converted to Responses API: %d events, tool_calls=%s",
                request_id, len(events), bool(tool_calls))

    return events
