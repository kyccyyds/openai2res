"""
请求格式转换: Responses API -> Chat Completions API
工具注入: emulate 模式下将工具描述添加到 system prompt
"""

import json
import logging

logger = logging.getLogger("proxy")


def convert_responses_to_chat(body: dict, target_model: str, tools_mode: str) -> dict:
    messages = []

    instructions = body.get("instructions")
    if instructions:
        messages.append({"role": "system", "content": instructions})

    for item in body.get("input", []):
        item_type = item.get("type", "")

        if item_type == "message":
            role = item.get("role", "user")
            text_parts = []
            for part in item.get("content", []):
                if isinstance(part, dict) and "text" in part:
                    text_parts.append(part["text"])
                elif isinstance(part, str):
                    text_parts.append(part)
            if text_parts:
                if role == "developer":
                    role = "system"
                messages.append({"role": role, "content": "\n".join(text_parts)})

        elif item_type == "function_call_output":
            # Codex sends tool results as function_call_output
            call_id = item.get("call_id", "")
            output = item.get("output", "")
            if isinstance(output, dict):
                output = json.dumps(output, ensure_ascii=False)
            messages.append({
                "role": "tool",
                "tool_call_id": call_id,
                "content": str(output)
            })
            logger.info("Added function_call_output: call_id=%s", call_id)

        elif item_type == "function_call":
            # Codex sends function calls in the input for multi-turn
            call_id = item.get("call_id", item.get("id", ""))
            name = item.get("name", "")
            arguments = item.get("arguments", "{}")
            if isinstance(arguments, dict):
                arguments = json.dumps(arguments, ensure_ascii=False)
            # Include reasoning_content if available (required by some APIs with thinking mode)
            reasoning = item.get("reasoning_content", "")
            assistant_msg = {
                "role": "assistant",
                "tool_calls": [{
                    "id": call_id,
                    "type": "function",
                    "function": {"name": name, "arguments": arguments}
                }],
                "reasoning_content": reasoning
            }
            messages.append(assistant_msg)
            logger.info("Added function_call: name=%s, call_id=%s", name, call_id)

    chat_body = {"model": target_model, "messages": messages}

    if "temperature" in body:
        chat_body["temperature"] = body["temperature"]
    if "max_tokens" in body:
        chat_body["max_tokens"] = body["max_tokens"]
    if "max_output_tokens" in body:
        chat_body["max_tokens"] = body["max_output_tokens"]

    if "stream" in body:
        if tools_mode == "emulate":
            chat_body["stream"] = False
            logger.info("emulate 模式: stream 强制设为 false")
        else:
            chat_body["stream"] = body["stream"]

    if "tools" in body:
        _process_tools(body["tools"], chat_body, messages, tools_mode)

    return chat_body


def _process_tools(tools: list, chat_body: dict, messages: list, tools_mode: str):
    if tools_mode == "remove":
        logger.info("tools_mode=remove, 移除 tools 参数")
        return

    if tools_mode == "convert":
        converted = []
        for tool in tools:
            if tool.get("type") == "function" and "function" not in tool:
                converted.append({
                    "type": "function",
                    "function": {
                        "name": tool.get("name"),
                        "description": tool.get("description", ""),
                        "parameters": tool.get("parameters", {}),
                    }
                })
            else:
                converted.append(tool)
        chat_body["tools"] = converted
        logger.info("tools_mode=convert, 转换 %d 个工具", len(converted))
        return

    if tools_mode == "emulate":
        tools_desc = "\n\n## Available Tools\n"
        tools_desc += "You have access to the following tools. To use a tool, output EXACTLY this format:\n\n"
        tools_desc += '<tool_call>\n{"name": "tool_name", "arguments": {"param": "value"}}\n</tool_call>\n\n'
        for tool in tools:
            name = tool.get("name") or tool.get("function", {}).get("name", "unknown")
            desc = tool.get("description") or tool.get("function", {}).get("description", "")
            params = tool.get("parameters") or tool.get("function", {}).get("parameters", {})
            tools_desc += f"### {name}\n{desc}\n"
            if params.get("properties"):
                tools_desc += "Parameters:\n"
                for pname, pinfo in params["properties"].items():
                    tools_desc += f"- `{pname}`: {pinfo.get('description', '')}\n"
            tools_desc += "\n"

        if messages and messages[0]["role"] == "system":
            messages[0]["content"] += tools_desc
        else:
            messages.insert(0, {"role": "system", "content": tools_desc})
        logger.info("tools_mode=emulate, 注入 %d 个工具描述到 system prompt", len(tools))
        return

    chat_body["tools"] = tools
    logger.info("tools_mode=pass_through, 直接透传 tools")
