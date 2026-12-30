"""Tool call parser for emulate mode."""

import re
import json
import uuid
import logging

logger = logging.getLogger('proxy')

JSON_PAT = re.compile(r'<tool_call>\s*(\{.*?\})\s*</tool_call>', re.DOTALL)
XML_FUNC_PAT = re.compile(r'<function\s*=\s*(\w+)>(.*?)</function>', re.DOTALL)
XML_PARAM_PAT = re.compile(r'<parameter\s*=\s*(\w+)>(.*?)</parameter>', re.DOTALL)


def _make_tool_call(name, arguments, request_id):
    cid = f'call_{uuid.uuid4().hex[:12]}'
    logger.info('[%s] Parsed tool_call: %s (id=%s)', request_id, name, cid)
    return {
        'id': cid, 'call_id': cid, 'type': 'function',
        'function': {'name': name, 'arguments': json.dumps(arguments, ensure_ascii=False)}
    }


def parse_tool_calls(resp_json, request_id):
    try:
        choices = resp_json.get('choices', [])
        if not choices:
            return resp_json
        msg = choices[0].get('message', {})
        content = msg.get('content', '')
        if not content:
            return resp_json
        m = JSON_PAT.search(content)
        if m:
            try:
                d = json.loads(m.group(1))
                msg['content'] = JSON_PAT.sub('', content).strip() or None
                msg['tool_calls'] = [_make_tool_call(d.get('name', ''), d.get('arguments', {}), request_id)]
                choices[0]['finish_reason'] = 'tool_calls'
                return resp_json
            except json.JSONDecodeError:
                pass
        m = XML_FUNC_PAT.search(content)
        if m:
            func_name = m.group(1)
            body = m.group(2)
            args = {}
            for pm in XML_PARAM_PAT.finditer(body):
                args[pm.group(1)] = pm.group(2).strip()
            msg['content'] = XML_FUNC_PAT.sub('', content).strip() or None
            msg['tool_calls'] = [_make_tool_call(func_name, args, request_id)]
            choices[0]['finish_reason'] = 'tool_calls'
            return resp_json
    except Exception as e:
        logger.error('[%s] parse_tool_calls error: %s', request_id, e)
    return resp_json
