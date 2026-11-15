"""Versioned instruction consistency repair; never alter frozen running inputs."""
import copy
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def digest(text): return hashlib.sha256(text.encode()).hexdigest()
def main():
    source=ROOT/'data/round226_development_manifest.json'
    original=json.loads(source.read_text(encoding='utf-8'))
    revised=copy.deepcopy(original)
    changes=[]
    suffixes=[' Edit solution.py, then run python -I tests.py.', ' Edit solution.py and run python -I tests.py.']
    for old,new in zip(original['tasks'],revised['tasks']):
        text=old['presentation']
        assert digest(text)==old['presentation_sha256']
        before,rest=text.split('Task:\n',1)
        requirement,code=rest.split('\n\nsolution.py:\n',1)
        cleaned=requirement
        for suffix in suffixes:
            cleaned=cleaned.replace(suffix,'')
        if cleaned!=requirement:
            updated=before+'Task:\n'+cleaned+'\n\nsolution.py:\n'+code
            new.update(presentation=updated,presentation_sha256=digest(updated),
                previous_presentation_sha256=old['presentation_sha256'])
            assert updated.split('\n\nsolution.py:\n',1)[1]==code
            changes.append(dict(task=old['task'],old_requirement=requirement,new_requirement=cleaned,
                previous_presentation_sha256=old['presentation_sha256'],presentation_sha256=digest(updated),
                code_and_public_assertions_unchanged=True))
    assert len(changes)==4
    assert revised['references']==original['references']
    revised.update(source_manifest_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        scope='66 authored public development tasks; four execution-instruction conflicts removed; independent review pending',
        instruction_revision=230)
    for path,payload in [(ROOT/'data/round230_development_manifest.json',revised),
        (ROOT/'outputs/round230_instruction_consistency.json',dict(tasks_checked=66,changes=changes,
        source_manifest_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        unchanged_presentations=62,model_generations=0,
        scope='Exact instruction consistency audit; not a causal attribution of historical failures'))]:
        assert not path.exists()
        path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(tasks_checked=66,changed=4,unchanged=62,model_generations=0)))
if __name__=='__main__':main()
