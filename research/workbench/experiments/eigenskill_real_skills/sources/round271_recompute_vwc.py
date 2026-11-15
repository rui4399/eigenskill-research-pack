"""Non-destructive correction of process flags from frozen R271 engineering traces."""
import json
from pathlib import Path
from round271_workflow_engine import diagnostic_process_flags,verified_workflow_completion,digest

ROOT=Path(__file__).resolve().parents[1]
NAMES=('round271_native_qwen_debugging_v8.json','round271_native_qwen_debugging_v9.json','round271_native_qwen_debugging_v10.json')

def main():
    rows=[]
    for name in NAMES:
        path=ROOT/'outputs'/name
        raw=path.read_bytes();data=json.loads(raw)
        corrected=diagnostic_process_flags(data['tool_log'])
        vwc=verified_workflow_completion('debugging',data['score'],data['tool_log'])
        rows.append(dict(source=name,source_sha256=digest(raw),stored_vwc=data['vwc'],corrected_vwc=vwc,
                         stored_process=data['process'],corrected_process=corrected,
                         hidden_pass=data['score']['hidden_pass'],replay_match=data['replay']['score_match'] and data['replay']['snapshot_match']))
    target=ROOT/'outputs/round271_vwc_correction.json'
    if target.exists():raise FileExistsError(target)
    target.write_text(json.dumps(dict(scope='Read-only recomputation; original generation records unchanged.',rows=rows),indent=2)+'\n')
    print(json.dumps([{k:r[k] for k in ('source','stored_vwc','corrected_vwc','hidden_pass')} for r in rows]))

if __name__=='__main__':main()
