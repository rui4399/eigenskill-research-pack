"""R271 L1 action-reachability control on two historical fixtures.

The task text deliberately supplies the exact edit. This is an engineering
control, not a Skill-utility experiment: it tests whether Qwen can express a
known edit through a short replace or line-edit interface and complete the
post-edit read/test path. The known edit is not evidence of task-solving.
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

OUTPUT = ROOT / 'outputs' / 'round271_action_reachability_control_v1.json'

LINE_FIXES = {
    'retry-budget': [(2, '    for i in range(max_attempts):'),
                     (6, '            if i == max_attempts - 1:')],
    'tenant-cache': [(2, '    return tenant, resource')],
}


def make_diagnostic_task(case, protocol):
    if protocol == 'replace':
        instructions = '\n'.join(
            f'- Call edit_replace with path="solution.py", old={old!r}, new={new!r}.'
            for old, new in CASES[case]
        )
    else:
        instructions = '\n'.join(
            f'- Call edit_line with path="solution.py", line_number={line}, '
            f'new={new!r}; new must contain no newline character.'
            for line, new in LINE_FIXES[case]
        )
    return (
        'This is an action-reachability control. The exact source edits are given below; '
        'do not infer or redesign them. Read TASK.md and solution.py, apply every listed '
        f'edit using the {protocol} tool, read solution.py again, run public tests, and submit.\n'
        'Use one function call per turn. Do not read tests.py or any other path.\n\n'
        'Required edits:\n' + instructions
    )


def system_prompt(protocol):
    if protocol == 'replace':
        tool = 'edit_replace(path, old, new)'
    else:
        tool = 'edit_line(path, line_number, new)'
    return (
        f'Use only the available functions. This is a controlled interface test. '
        f'Follow TASK.md exactly and use {tool}. The executor remembers the version '
        'from read_file and checks it before editing. After all edits, reread the '
        'source, run public tests, and submit. Call exactly one function per turn.'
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


def run_one(case, protocol, backend_cls, tools, parser):
    with tempfile.TemporaryDirectory(prefix='r271-action-control-') as folder:
        project, hidden = make_project(Path(folder), case)
        (project / 'TASK.md').write_text(make_diagnostic_task(case, protocol),
                                         encoding='utf-8')
        workflow = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                            allowed_ops=OPS, allow_observed_edits=True)
        try:
            backend = backend_cls()
            result = run_instance(
                workflow,
                backend,
                [
                    {'role': 'system', 'content': system_prompt(protocol)},
                    {'role': 'user', 'content': 'Perform the exact edits in TASK.md.'},
                ],
                32768,
            )
        finally:
            workflow.close()
        result.update(
            case=case,
            protocol=f'executor-observed-{protocol}-action-control-v1',
            condition='Format',
            purpose='L1 known-edit action reachability control; not Skill utility',
            model='Qwen3.5-0.8B',
            precision='BF16',
            initial_sha256={
                name: digest((project / name).read_bytes())
                for name in ('TASK.md', 'solution.py', 'public_tests.py')
            },
            system_sha256=digest(system_prompt(protocol).encode()),
            tools_sha256=digest(json.dumps(tools, sort_keys=True).encode()),
            task_sha256=digest((project / 'TASK.md').read_bytes()),
        )
        result['replay'] = replay(project, hidden, result, protocol)
        assert result['replay']['score_match']
        assert result['replay']['snapshot_match']
        return result


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    rows = []
    for protocol, backend_cls, tools, parser in (
        ('replace', Backend, TOOLS, parse_action),
        ('line', LineBackend, TOOLS_LINE, parse_line_action),
    ):
        for case in CASES:
            print(json.dumps({'starting': case, 'protocol': protocol}), flush=True)
            result = run_one(case, protocol, backend_cls, tools, parser)
            rows.append(result)
            print(json.dumps({
                'case': case,
                'protocol': protocol,
                'accepted_edits': result['replay']['accepted_edits'],
                'hidden_pass': result['score']['hidden_pass'],
                'vwc': result['vwc'],
            }), flush=True)
    report = {
        'evidence_level': 'engineering control; exact edit supplied in task; no Skill inference',
        'purpose': 'separate known-action submission from task-solving and Skill utility',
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
