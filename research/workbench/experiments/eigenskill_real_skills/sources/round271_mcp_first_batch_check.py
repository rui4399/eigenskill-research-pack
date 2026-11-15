"""Real stdio mutation and scripted edit checks on two new MCP fixtures."""
import json
import tempfile
from pathlib import Path

from round271_mcp_batch_checker import check
from round271_workflow_engine import Workflow, digest, verified_workflow_completion

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/round271_development_projects'
HIDDEN = ROOT / 'data/round271_hidden_checks'
OPS = {'read_file', 'run_public_tests', 'edit_file', 'submit'}


def variant(case, filename):
    fixture = DATA / case
    manifest = HIDDEN / case / 'manifest.json'
    with tempfile.TemporaryDirectory(prefix='r271-mcp-variant-') as folder:
        project = Path(folder)
        (project / 'server.py').write_bytes((fixture / filename).read_bytes())
        return {phase: check(project, phase, manifest) for phase in ('public', 'hidden')}


def scripted_trace(case):
    fixture = DATA / case
    manifest = HIDDEN / case / 'manifest.json'
    wf = Workflow(fixture, manifest, ['TASK.md', 'server.py'], ['server.py'], domain='mcp',
                  mcp_checker=check, allowed_ops=OPS, require_failure_before_edit=True)
    try:
        wf.call('read_file', path='TASK.md')
        before = wf.call('read_file', path='server.py')
        public_before = wf.call('run_public_tests')
        assert public_before['exit_code'] != 0
        if case == 'R271-25':
            old = "return [types.ImageContent(type='image', data=base64.b64encode(arguments['text'].encode()).decode(),\n                                   mimeType='image/png')]"
            new = "return [types.TextContent(type='text', text=arguments['text'])]"
        else:
            old = "{'mode': {'type': 'string'}}"
            new = "{'mode': {'type': 'string', 'enum': ['alpha', 'beta']}}"
        edit = wf.call('edit_file', path='server.py', mode='replace', expected_sha256=before['sha256'],
                       old=old, new=new)
        after = wf.call('read_file', path='server.py')
        public_after = wf.call('run_public_tests')
        score = wf.call('submit')
        assert edit['after_sha256'] == after['sha256'] != before['sha256']
        assert public_after['exit_code'] == 0 and score['hidden_pass']
        assert verified_workflow_completion('mcp', score, wf.log)
        return {'steps': [row['op'] for row in wf.log], 'before_sha256': before['sha256'],
                'after_sha256': after['sha256'], 'final_sha256': score['final_sha256']['server.py'],
                'public_before': public_before['checks'], 'public_after': public_after['checks'],
                'hidden_checks': score['artifact']['protocol_checks'], 'vwc': True}
    finally:
        wf.close()


def main():
    report = {'evidence_level': 'scripted engineering, actual isolated MCP stdio, author fixtures unreviewed',
              'model_generations': 0, 'cases': {}}
    for case in ('R271-25', 'R271-26'):
        variants = {name: variant(case, name) for name in ('server.py', 'reference_server.py', 'mutant_server.py')}
        assert all(not variants[name]['hidden']['mcp_pass'] for name in ('server.py', 'mutant_server.py'))
        assert not variants['server.py']['public']['mcp_pass']
        assert all(variants['reference_server.py'][phase]['mcp_pass'] for phase in ('public', 'hidden'))
        trace = scripted_trace(case)
        report['cases'][case] = {'variants': variants, 'reference_trace': trace,
                                 'input_sha256': {name: digest((DATA / case / name).read_bytes()) for name in
                                                  ('TASK.md', 'server.py', 'reference_server.py', 'mutant_server.py')},
                                 'manifest_sha256': digest((HIDDEN / case / 'manifest.json').read_bytes())}
    output = ROOT / 'outputs/round271_mcp_first_batch_v1.json'
    if output.exists():
        raise FileExistsError(output)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({case: {'reference_hidden': row['variants']['reference_server.py']['hidden']['mcp_pass'],
                             'buggy_hidden': row['variants']['server.py']['hidden']['mcp_pass'],
                             'mutant_hidden': row['variants']['mutant_server.py']['hidden']['mcp_pass'],
                             'vwc': row['reference_trace']['vwc']}
                      for case, row in report['cases'].items()}))


if __name__ == '__main__':
    main()
