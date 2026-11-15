"""Read-only saved failure-route triage; not grader replay or condition effects."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def classify(row):
    execution=row['execution']
    if execution is None:
        return 'submission_rejected' if row['error'] is not None else 'missing_execution_and_error'
    if row['error'] is not None:
        return 'inconsistent_execution_and_error'
    if execution['exit_code']==0:
        return 'execution_passed'
    stderr=execution.get('stderr','')
    if execution.get('timeout'):
        return 'wall_timeout'
    if any(marker in stderr for marker in ('unshare:', 'mount:', 'chroot:', 'Operation not permitted')):
        return 'infrastructure_or_permission_marker_needs_review'
    if 'AssertionError' in stderr:
        return 'assertion_failure'
    exceptions=re.findall(r'^([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception))(?::|$)',stderr,re.M)
    if exceptions:
        return 'runtime_'+exceptions[-1]
    if execution['exit_code'] is not None and execution['exit_code']<0:
        return 'signal_exit_needs_review'
    return 'other_nonzero_exit_needs_review'

def main():
    path=ROOT/'outputs/round251_Qwen3.5-0.8B_acceptance_behavior.jsonl'
    raw=path.read_bytes();raw=raw[:raw.rfind(b'\n')+1]
    rows=[json.loads(line) for line in raw.splitlines()]
    assert len({(r['task'],r['condition']) for r in rows})==len(rows)
    details=[dict(task=r['task'],condition=r['condition'],route=classify(r),
        saved_error=r['error'],saved_execution=r['execution'],budget_reached=r['budget_reached']) for r in rows]
    counts=Counter(r['route'] for r in details)
    target=ROOT/f'outputs/round266_saved_failure_routes_{len(rows)}.json'
    assert not target.exists()
    report=dict(captured_records=len(rows),captured_bytes=len(raw),captured_sha256=hashlib.sha256(raw).hexdigest(),
        route_counts=dict(counts),details=details,model_generations=0,grader_executions=0,
        limitations=['Saved evidence only; no actual grader rerun.',
            'Prefix is incomplete; no condition effect comparisons.',
            'Traceback categories do not prove correctness of task contracts or grading.',
            'Markers are heuristic; unknown and permission routes require inspection.'])
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    readback=json.loads(target.read_bytes())
    assert sum(readback['route_counts'].values())==len(rows)==len(readback['details'])
    print(json.dumps({k:v for k,v in report.items() if k!='details'}))

if __name__=='__main__':main()
