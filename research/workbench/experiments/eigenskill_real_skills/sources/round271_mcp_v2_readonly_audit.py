"""Read-only replay and integrity audit of the completed v2 engineering smoke."""
import json
import tempfile
from pathlib import Path

from round271_mcp_checker import check_mcp
from round271_native_qwen_mcp_v2 import SERVER
from round271_workflow_engine import digest

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / 'outputs/round271_native_qwen_mcp_bugfix_v2.json'
AUDIT = ROOT / 'outputs/round271_native_qwen_mcp_bugfix_v2_readonly_audit.json'


def main():
    if AUDIT.exists():
        raise FileExistsError(AUDIT)
    raw = RECORD.read_bytes()
    data = json.loads(raw)
    expected = data['final_snapshot']['server.py']
    initial_hash_matches = digest(SERVER.encode()) == data['initial_sha256']['server.py']
    final_hash_matches = digest(expected.encode()) == data['score']['final_sha256']['server.py']
    unchanged = expected == SERVER
    turns = []
    for idx, row in enumerate(data['model_trace'], 1):
        output = row['raw_output']
        turns.append({'turn': idx, 'prompt_tokens': row['prompt_tokens'],
            'generated_tokens': row['generated_tokens'],
            'complete_call': output.count('<tool_call>') == output.count('</tool_call>') == 1,
            'parsed_op': row.get('parsed_action', {}).get('op'),
            'action_error': row.get('action_error', {}).get('error'),
            'tool_open': output.count('<tool_call>'),
            'tool_close': output.count('</tool_call>')})
    accepted_edits = [item for item in data['tool_log'] if item['op'] == 'edit_file' and 'result' in item]
    with tempfile.TemporaryDirectory(prefix='r271-mcp-v2-audit-') as folder:
        root = Path(folder)
        project = root / 'project'
        project.mkdir()
        (project / 'server.py').write_text(expected)
        manifest = root / 'hidden.json'
        manifest.write_text(json.dumps({'records': ['alpha', '雪', 'gamma', 'delta', 'omega'], 'page_size': 2}))
        rescored = check_mcp(project, 'hidden', manifest)
    score = data['score']
    independent_match = (rescored['exit_code'] == score['exit_code']
        and rescored['mcp_pass'] == score['hidden_pass']
        and rescored['checks'] == score['artifact']['protocol_checks']
        and digest(rescored['stdout'].encode()) == score['hidden_stdout_sha256']
        and digest(rescored['stderr'].encode()) == score['hidden_stderr_sha256'])
    audit = {'source_file_sha256': digest(raw), 'initial_hash_matches': initial_hash_matches,
        'final_hash_matches': final_hash_matches, 'final_unchanged': unchanged,
        'accepted_edits': len(accepted_edits), 'independent_rescore_match': independent_match,
        'original_replay': data['replay'], 'rescored_checks': rescored['checks'],
        'turns': turns, 'termination': data['termination'], 'decisions': data['decisions'],
        'generated_tokens': data['generated_tokens']}
    assert initial_hash_matches and final_hash_matches and unchanged
    assert not accepted_edits and independent_match
    assert data['replay']['score_match'] and data['replay']['snapshot_match']
    assert sum(turn['generated_tokens'] for turn in turns) == data['generated_tokens'] == 5120
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'accepted_edits': 0, 'independent_rescore_match': independent_match,
        'final_unchanged': unchanged, 'decisions': data['decisions'],
        'generated_tokens': data['generated_tokens']}))


if __name__ == '__main__':
    main()
