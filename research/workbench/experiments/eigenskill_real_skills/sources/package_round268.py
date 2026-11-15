"""Package R268 with relative directories and content hashes."""
import hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
files=sorted(set(list((ROOT/'outputs').glob('round268*'))+list((ROOT/'data').glob('round268*'))+list((ROOT/'sources').glob('*round268*.py'))+[ROOT/'sources/round172_isolated_python.py',ROOT/'ROUND268_COMPATIBLE_INTERFACE_REPORT_2026-11-09.md']))
inventory={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
target=ROOT/'R268_兼容接口校准与原始证据.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for p in files:z.write(p,p.relative_to(ROOT))
    z.writestr('CONTENTS_SHA256.json',json.dumps(inventory,indent=2,ensure_ascii=False))
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in inventory.items())
print(json.dumps(dict(path=str(target),files=len(files),bytes=target.stat().st_size),ensure_ascii=False))
