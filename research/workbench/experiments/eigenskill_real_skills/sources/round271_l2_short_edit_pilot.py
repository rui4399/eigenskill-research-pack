"""R271 L2 ordinary-task short-edit pilot.

Unlike the action-reachability control, this script does not reveal the repair
content. It uses two historical debugging fixtures and compares two short
editing interfaces under one fixed workflow prompt. It is still an
engineering/development pilot: the historical fixture's public test is reused
by its final acceptance harness, and it is not a Skill-utility experiment.
"""
import json
import tempfile
from pathlib import Path

from round271_model_loop import run_instance
from round271_observed_edit_calibration_v1 import CASES, OPS, make_project
from round271_observed_edit_protocol import (Backend, LineBackend, TOOLS,
                                             TOOLS_LINE, parse_action,
                                             parse_line_action)
from round271_qwen_smoke import ROOT
from round271_workflow_engine import Workflow, digest

OUTPUT = ROOT / 'outputs' / 'round271_l2_short_edit_pilot_v1.json'


def system_prompt(protocol):
    tool = 'edit_replace(path, old, new)' if protocol == 'replace' else 'edit_line(path, line_number, new)'
    return (
        'Use only the available functions and call exactly one function per turn. '
        'Follow this fixed workflow: (1) read TASK.md; (2) read solution.py; '
        '(3) run public tests and inspect the failure; (4) use the available '
        f'{tool} to make the smallest justified repair; (5) read solution.py '
        '(6) rerun public tests; (7) submit. Never read tests.py. '
        'If a tool returns an error, read solution.py before retrying an edit. '
        'Do not claim completion before the post-edit public test.'
    )


def replay(project, hidden, result, protocol):
    parser = parse_action if protocol == 'replace' else parse_line_action
    workflow = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                        allowed_ops=OPS, allow_observed_edits=True)
    try:
        for turn in result['model_trace']:
            try:
                action = parser(turn['raw_output'])
                workflow.call(action['op'], **action['args'])
            except (ValueError, KeyError, AssertionError, TypeError):
                pass
        score = (workflow.log[-1]['result'] if workflow.closed
                 else workflow.timeout_submit())
        snapshot = {
            name: ((workflow.work / name).read_text(encoding='utf-8')
                   if (workflow.work / name).exists() else None)
            for name in sorted(workflow.readable | workflow.writable)
        }
        keys = ('hidden_pass', 'hidden_function_pass', 'exit_code',
                'final_sha256', 'hidden_stdout_sha256', 'hidden_stderr_sha256')
        return {
            'score_match': all(score[key] == result['score'][key] for key in keys),
            'snapshot_match': snapshot == result['final_snapshot'],
            'accepted_edits': sum(row['op'] == 'edit_file' and 'result' in row
                                  for row in workflow.log),
        }
    finally:
        workflow.close()


def run_one(case, protocol, backend_cls, tools):
    with tempfile.TemporaryDirectory(prefix='r271-l2-short-edit-') as folder:
        project, hidden = make_project(Path(folder), case)
        workflow = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                            allowed_ops=OPS, allow_observed_edits=True)
        try:
            result = run_instance(
                workflow,
                backend_cls(),
                [
                    {'role': 'system', 'content': system_prompt(protocol)},
                    {'role': 'user', 'content': 'Work on TASK.md and repair solution.py.'},
                ],
                32768,
            )
        finally:
            workflow.close()
        result.update(
            case=case,
            protocol=f'executor-observed-{protocol}-l2-pilot-v1',
            condition='Format',
            purpose='ordinary-task L2 action and workflow pilot; not Skill utility',
            model='Qwen3.5-0.8B',
            precision='BF16',
            initial_sha256={
                name: digest((project / name).read_bytes())
                for name in ('TASK.md', 'solution.py', 'public_tests.py')
            },
            system_sha256=digest(system_prompt(protocol).encode()),
            tools_sha256=digest(json.dumps(tools, sort_keys=True).encode()),
        )
        result['replay'] = replay(project, hidden, result, protocol)
        assert result['replay']['score_match']
        assert result['replay']['snapshot_match']
        return result


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    rows = []
    for protocol, backend_cls, tools in (
        ('replace', Backend, TOOLS),
        ('line', LineBackend, TOOLS_LINE),
    ):
        for case in CASES:
            print(json.dumps({'starting': case, 'protocol': protocol}), flush=True)
            result = run_one(case, protocol, backend_cls, tools)
            rows.append(result)
            print(json.dumps({
                'case': case,
                'protocol': protocol,
                'termination': result['termination'],
                'accepted_edits': result['replay']['accepted_edits'],
                'hidden_pass': result['score']['hidden_pass'],
                'vwc': result['vwc'],
            }), flush=True)
    report = {
        'evidence_level': 'development engineering pilot on two historical fixtures; no Skill inference',
        'purpose': 'ordinary-task L2 action/workflow reachability under short edit interfaces',
        'model': 'Qwen3.5-0.8B',
        'precision': 'BF16',
        'cases': list(CASES),
        'protocols': ['replace', 'line'],
        'runs': len(rows),
        'results': rows,
    }
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({
        'runs': len(rows),
        'accepted_edits': sum(r['replay']['accepted_edits'] for r in rows),
        'hidden_pass': sum(r['score']['hidden_pass'] for r in rows),
        'vwc': sum(r['vwc'] for r in rows),
    }, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
