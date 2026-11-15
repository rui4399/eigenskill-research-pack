"""General short edit tool: executor binds edits to the model's last file observation."""
import json
import re

from round271_native_tools import CALL, PARAM, QwenNativeBoundaryBackend

TOOLS = [
    {'type': 'function', 'function': {'name': 'read_file', 'description': 'Read an allowed project file. The executor remembers the observed version of editable files.',
                                    'parameters': {'type': 'object', 'properties': {'path': {'type': 'string'}},
                                                   'required': ['path'], 'additionalProperties': False}}},
    {'type': 'function', 'function': {'name': 'run_public_tests', 'description': 'Run the public tests on the current workspace.',
                                    'parameters': {'type': 'object', 'properties': {}, 'additionalProperties': False}}},
    {'type': 'function', 'function': {'name': 'edit_replace', 'description': 'Replace one exact snippet in a file you have read. The executor checks that the file has not changed since your read; on stale state, read it again.',
                                    'parameters': {'type': 'object', 'properties': {'path': {'type': 'string'},
                                                                                    'old': {'type': 'string'}, 'new': {'type': 'string'}},
                                                   'required': ['path', 'old', 'new'], 'additionalProperties': False}}},
    {'type': 'function', 'function': {'name': 'submit', 'description': 'Submit the current workspace.',
                                    'parameters': {'type': 'object', 'properties': {}, 'additionalProperties': False}}},
]

EXPECTED = {'read_file': {'path'}, 'run_public_tests': set(), 'edit_replace': {'path', 'old', 'new'}, 'submit': set()}

TOOLS_LINE = [tool for tool in TOOLS if tool['function']['name'] != 'edit_replace']
TOOLS_LINE.insert(2, {'type': 'function', 'function': {
    'name': 'edit_line',
    'description': 'Replace one numbered source line in a file you have read. The executor checks the observed file version. Supply the complete new line, without a newline character.',
    'parameters': {'type': 'object', 'properties': {
        'path': {'type': 'string'}, 'line_number': {'type': 'integer'}, 'new': {'type': 'string'}},
        'required': ['path', 'line_number', 'new'], 'additionalProperties': False}}})
EXPECTED['edit_line'] = {'path', 'line_number', 'new'}
TOOLS_CONTENT = [tool for tool in TOOLS if tool['function']['name'] != 'edit_replace']
TOOLS_CONTENT.insert(2, {'type': 'function', 'function': {
    'name': 'edit_content',
    'description': 'Replace the entire content of a file you have read with your corrected content. The executor rejects stale observed versions; read again if stale.',
    'parameters': {'type': 'object', 'properties': {'path': {'type': 'string'},
                                                   'content': {'type': 'string'}},
                   'required': ['path', 'content'], 'additionalProperties': False}}})
EXPECTED['edit_content'] = {'path', 'content'}


def parse_action(raw):
    matches = list(re.finditer(r'<tool_call>.*?</tool_call>', raw, re.S))
    if len(matches) != 1 or raw.count('<tool_call>') != 1 or raw.count('</tool_call>') != 1:
        raise ValueError('expected exactly one complete tool call')
    outside = raw[:matches[0].start()] + raw[matches[0].end():]
    if '<function=' in outside or '<parameter=' in outside:
        raise ValueError('tool markup outside call')
    parsed = CALL.fullmatch(matches[0].group())
    if not parsed:
        raise ValueError('invalid tool call wrapper')
    op, body = parsed.groups()
    if op not in EXPECTED:
        raise ValueError('unsupported tool')
    args = {}
    pos = 0
    for field in PARAM.finditer(body):
        if body[pos:field.start()].strip():
            raise ValueError('unexpected content in tool call')
        name, value = field.groups()
        if name in args or any(marker in value for marker in ('<parameter=', '</parameter>', '<tool_call>', '</tool_call>')):
            raise ValueError('duplicate or nested parameter')
        args[name] = value
        if name == 'line_number':
            try:
                args[name] = json.loads(value)
            except json.JSONDecodeError as exc:
                raise ValueError('invalid line number') from exc
        pos = field.end()
    if body[pos:].strip() or set(args) != EXPECTED[op]:
        raise ValueError('unexpected tool parameters')
    if op in ('edit_replace', 'edit_line', 'edit_content'):
        mode = {'edit_replace': 'replace', 'edit_line': 'line',
                'edit_content': 'overwrite'}[op]
        op = 'edit_file'
        args['mode'] = mode
    return {'op': op, 'args': args}


class Backend(QwenNativeBoundaryBackend):
    parse_action = staticmethod(parse_action)

    def _encode(self, messages):
        return self.tokenizer.apply_chat_template(messages, tools=TOOLS, tokenize=True,
                                                  add_generation_prompt=True, enable_thinking=False,
                                                  return_tensors='pt')


def parse_line_action(raw):
    action = parse_action(raw)
    if action['op'] == 'edit_file' and action['args'].get('mode') != 'line':
        raise ValueError('tool not available in line protocol')
    return action


class LineBackend(Backend):
    parse_action = staticmethod(parse_line_action)
    def _encode(self, messages):
        return self.tokenizer.apply_chat_template(messages, tools=TOOLS_LINE, tokenize=True,
                                                  add_generation_prompt=True, enable_thinking=False,
                                                  return_tensors='pt')


def parse_content_action(raw):
    action = parse_action(raw)
    if action['op'] == 'edit_file' and action['args'].get('mode') != 'overwrite':
        raise ValueError('tool not available in content protocol')
    return action


class ContentBackend(Backend):
    parse_action = staticmethod(parse_content_action)

    def _encode(self, messages):
        return self.tokenizer.apply_chat_template(messages, tools=TOOLS_CONTENT, tokenize=True,
                                                  add_generation_prompt=True, enable_thinking=False,
                                                  return_tensors='pt')
