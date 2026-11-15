"""Replay a captured R251 prefix without changing generation or historical scores."""
import argparse
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT
from round179_project_repair import grade

def digest(data):
    return hashlib.sha256(data).hexdigest()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', required=True)
    parser.add_argument('--require-complete', action='store_true')
    args = parser.parse_args()
    raw_path = ROOT / f'outputs/round251_{args.model}_acceptance_behavior.jsonl'
    meta = json.loads(raw_path.with_suffix('.manifest.json').read_text())
    manifest_path = ROOT / 'data/round250_development_acceptance_v2.json'
    assert digest(manifest_path.read_bytes()) == meta['input_manifest_sha256']
    assert digest((Path(__file__).parent/'round179_project_repair.py').read_bytes()) == meta['grader_sha256']
    manifest = json.loads(manifest_path.read_text())
    cases = {c['task']: c for c in manifest['supplementary_contracts']}
    expected = {(t['task'], c) for t in manifest['tasks'] for c in manifest['references']}
    data = raw_path.read_bytes()
    captured = data[:data.rfind(b'\n')+1]
    rows = [json.loads(line) for line in captured.splitlines()]
    keys = [(r['task'], r['condition']) for r in rows]
    assert len(keys) == len(set(keys)) and set(keys) <= expected
    complete = set(keys) == expected
    if args.require_complete:
        assert complete, 'Incomplete batch; final replay refused'
    results = []
    for row in rows:
        assert row['input_manifest_sha256'] == meta['input_manifest_sha256']
        execution, error = None, None
        try:
            execution = grade(cases[row['task']], row['raw_output'])
        except (ValueError, SyntaxError) as exc:
            error = str(exc)
        success = bool(execution and execution['exit_code'] == 0)
        same_route = (execution is None) == (row['execution'] is None)
        matched = success == row['success'] and same_route and ((error is None) == (row['error'] is None))
        results.append(dict(task=row['task'], condition=row['condition'], matched=matched,
                            success=success, execution=execution, error=error))
    report = dict(model=args.model, complete=complete, captured_records=len(rows),
                  captured_bytes=len(captured), captured_sha256=digest(captured),
                  actual_execution_calls=sum(r['execution'] is not None for r in results),
                  mismatches=sum(not r['matched'] for r in results), rows=results,
                  scope='Captured public development prefix; replay, not new model inference')
    target = ROOT / f'outputs/round251_{args.model}_grader_replay_{len(rows)}.json'
    assert not target.exists(), 'Refuse overwrite'
    target.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k != 'rows'}), flush=True)
    assert report['mismatches'] == 0

if __name__ == '__main__':
    main()
