"""Authored gold and mutant controls for the MCP workflow bridge."""
import json
import tempfile
from pathlib import Path

from round271_mcp_checker import check_mcp
from round271_mcp_isolated import ROOT
from round271_workflow_engine import Workflow, verified_workflow_completion


def main():
    source = Path(__file__).with_name('round174_mcp_transport.py').read_text()
    old = "if __name__=='__main__':\n    asyncio.run(serve(sys.argv[2]) if len(sys.argv)>1 and sys.argv[1]=='--server' else main())"
    assert old in source
    rows = {}
    workflow_rows = {}
    with tempfile.TemporaryDirectory(prefix='r271-mcp-checker-') as folder:
        root = Path(folder)
        manifest = root / 'hidden.json'
        manifest.write_text(json.dumps({'records': ['alpha', '雪', 'gamma', 'delta', 'omega'], 'page_size': 2}))
        for variant in ('gold', 'buggy'):
            project = root / variant
            project.mkdir()
            (project / 'server.py').write_text(source.replace(old, f"if __name__=='__main__':\n    asyncio.run(serve('{variant}'))"))
            rows[variant] = {phase: check_mcp(project, phase, manifest)
                             for phase in ('public', 'hidden')}
            (project / 'TASK.md').write_text('Repair the list_records pagination service.')
            workflow = Workflow(project, manifest, ['TASK.md', 'server.py'], ['server.py'],
                domain='mcp', mcp_checker=check_mcp,
                allowed_ops={'read_file', 'run_public_tests', 'edit_file', 'submit'})
            try:
                public = workflow.call('run_public_tests')
                score = workflow.call('submit')
                workflow_rows[variant] = {'public_exit': public['exit_code'],
                    'hidden_pass': score['hidden_pass'],
                    'vwc': verified_workflow_completion('mcp', score, workflow.log),
                    'artifact': score['artifact']}
            finally:
                workflow.close()
    assert rows['gold']['public']['mcp_pass'] and rows['gold']['hidden']['mcp_pass']
    assert not rows['buggy']['public']['mcp_pass'] and not rows['buggy']['hidden']['mcp_pass']
    assert workflow_rows['gold']['hidden_pass'] and workflow_rows['gold']['vwc']
    assert not workflow_rows['buggy']['hidden_pass']
    output = ROOT / 'outputs/round271_mcp_checker_selfcheck_v2.json'
    if output.exists():
        raise FileExistsError(output)
    output.write_text(json.dumps({'model_generations': 0, 'authored_controls': rows,
        'workflow_bridge': workflow_rows}, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({variant: {phase: row['mcp_pass'] for phase, row in phases.items()}
                      for variant, phases in rows.items()}))


if __name__ == '__main__':
    main()
