"""Independent final-snapshot rescore and v2/v3 diagnostic audit without inference."""
import hashlib
import json
import tempfile
from pathlib import Path

from round271_mcp_checker import check_mcp
from round271_native_qwen_mcp_v2 import SERVER
from round271_workflow_engine import digest

ROOT = Path(__file__).resolve().parents[1]


def check_run(name):
    path = ROOT / f'outputs/round271_native_qwen_mcp_bugfix_{name}.json'
    raw = path.read_bytes()
    data = json.loads(raw)
    source = data['final_snapshot']['server.py']
    assert digest(source.encode()) == data['score']['final_sha256']['server.py']
    assert data['replay']['score_match'] and data['replay']['snapshot_match']
    accepted = [item for item in data['tool_log'] if item['op'] == 'edit_file' and 'result' in item]
    with tempfile.TemporaryDirectory(prefix=f'r271-{name}-audit-') as folder:
        root = Path(folder)
        project = root / 'project'
        project.mkdir()
        (project / 'server.py').write_text(source)
        manifest = root / 'hidden.json'
        manifest.write_text(json.dumps({'records': ['alpha', '雪', 'gamma', 'delta', 'omega'], 'page_size': 2}))
        rescored = check_mcp(project, 'hidden', manifest)
    score = data['score']
    rescore_match = (rescored['exit_code'] == score['exit_code']
        and rescored['mcp_pass'] == score['hidden_pass']
        and rescored['checks'] == score['artifact']['protocol_checks']
        and digest(rescored['stdout'].encode()) == score['hidden_stdout_sha256']
        and digest(rescored['stderr'].encode()) == score['hidden_stderr_sha256'])
    assert rescore_match
    turns = [{'turn': idx, 'prompt_sha256': row['prompt_sha256'],
        'raw_sha256': hashlib.sha256(row['raw_output'].encode()).hexdigest(),
        'generated_tokens': row['generated_tokens'],
        'tool_open': row['raw_output'].count('<tool_call>'),
        'tool_close': row['raw_output'].count('</tool_call>'),
        'parsed_op': row.get('parsed_action', {}).get('op'),
        'error': row.get('action_error', {}).get('error')}
        for idx, row in enumerate(data['model_trace'], 1)]
    assert sum(row['generated_tokens'] for row in turns) == data['generated_tokens']
    return {'file_sha256': digest(raw), 'termination': data['termination'],
        'decisions': data['decisions'], 'generated_tokens': data['generated_tokens'],
        'accepted_edits': len(accepted), 'final_unchanged': source == SERVER,
        'replay': data['replay'], 'independent_rescore_match': rescore_match,
        'hidden_pass': score['hidden_pass'], 'turns': turns}


def main():
    output = ROOT / 'outputs/round271_mcp_v3_readonly_audit.json'
    if output.exists():
        raise FileExistsError(output)
    runs = {'v2': check_run('v2'), 'v3': check_run('v3')}
    repeated = runs['v2']['turns'][5:9]
    assert len({row['raw_sha256'] for row in repeated}) == 1
    assert len({row['prompt_sha256'] for row in repeated}) == 4
    assert runs['v3']['accepted_edits'] == 0 and runs['v3']['final_unchanged']
    l0 = json.loads((ROOT / 'outputs/round271_mcp_minimal_edit_l0_v3.json').read_text())
    assert all(l0['checks'].values())
    result = {'runs': runs, 'v2_turns_6_to_9_same_output_different_prompts': True,
        'v3_l0_checks': l0['checks'], 'scope': 'read-only audit, no model generation'}
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'v2_repeated_output_distinct_prompts': True,
        'v3_l0_passed': True, 'v3_accepted_edits': runs['v3']['accepted_edits'],
        'v3_rescore_match': runs['v3']['independent_rescore_match']}))


if __name__ == '__main__':
    main()
