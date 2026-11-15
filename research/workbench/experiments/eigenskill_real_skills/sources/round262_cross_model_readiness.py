"""Exercise frozen R251 runner's actual preflight for every local model.

CPU only. Does not launch or queue inference, and does not modify live artifacts.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from round171_real_projects import ROOT
from round183_input_preflight import MODELS

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    source=Path(__file__).parent
    frozen=[source/'round251_acceptance_behavior.py',source/'round179_project_repair.py',
            ROOT/'data/round250_development_acceptance_v2.json',
            ROOT/'outputs/round250_complete_input_preflight.json']
    before={str(p.relative_to(ROOT)):sha(p) for p in frozen}
    live_meta=ROOT/'outputs/round251_Qwen3.5-0.8B_acceptance_behavior.manifest.json'
    meta=json.loads(live_meta.read_bytes())
    assert meta['runner_sha256']==sha(frozen[0])
    assert meta['grader_sha256']==sha(frozen[1])
    assert meta['input_manifest_sha256']==sha(frozen[2])
    results=[]
    for model in MODELS:
        completed=subprocess.run([sys.executable,str(frozen[0]),'--model',model,'--preflight-only'],
                                 capture_output=True,text=True,check=True)
        r=json.loads(completed.stdout.strip())
        assert r['model']==model and r['jobs']==780 and r['model_generations']==0
        assert r['manifest_sha256']==meta['input_manifest_sha256']
        results.append(r)
        print(json.dumps(r),flush=True)
    assert before=={str(p.relative_to(ROOT)):sha(p) for p in frozen}
    result=dict(models=results,total_preflight_jobs=3900,model_generations=0,
                frozen_files_sha256=before,live_runner_and_grader_match=True,
                scope='Actual frozen runner CPU preflight only; not GPU memory or behavior validation; no inference queued')
    out=ROOT/'outputs/round262_cross_model_readiness.json'
    assert not out.exists()
    out.write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':main()
