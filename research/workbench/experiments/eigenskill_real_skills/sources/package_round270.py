"""Package R270 outputs, review work package, and dependencies with content hashes."""
import hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
files=list((ROOT/'outputs').glob('round270*'))+list((ROOT/'data').glob('round270*'))+list((ROOT/'data/round269_independent_review').rglob('*'))+list((ROOT/'sources').glob('*round270*.py'))
files += [ROOT/'sources/round269_protocol_calibration.py',ROOT/'sources/round269_tasks.py',ROOT/'sources/round172_isolated_python.py',ROOT/'ROUND270_SKILL_UTILITY_FEASIBILITY_REPORT_2026-11-09.md',ROOT/'EIGENSKILL_SCALE_RESEARCH_GATE_2026-11-09.md']
files += [ROOT/'data/round269_protocol_calibration_v4.json',ROOT/'outputs/round269_Qwen3.5-0.8B_protocol_calibration.jsonl',ROOT/'outputs/round269_Qwen3.5-0.8B_protocol_calibration.manifest.json',ROOT/'outputs/round269_Qwen3.5-0.8B_preflight.json']
files=sorted(set(p for p in files if p.is_file()))
inventory={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
target=ROOT/'R270_Skill效用开发试验与盲审包.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for p in files:z.write(p,p.relative_to(ROOT))
    z.writestr('CONTENTS_SHA256.json',json.dumps(inventory,indent=2,ensure_ascii=False))
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in inventory.items())
print(json.dumps(dict(path=str(target),files=len(files),bytes=target.stat().st_size),ensure_ascii=False))
