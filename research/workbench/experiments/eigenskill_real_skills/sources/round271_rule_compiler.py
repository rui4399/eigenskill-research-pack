"""Traceable rule candidates from SKILL.md; semantic fields require human review."""
import hashlib
import json
import re
from pathlib import Path

ACTION=re.compile(r'^\s*(?:[-*]|\d+[.)])\s+(.+)$')
HEADING=re.compile(r'^\s*#{1,6}\s+(.+)$')

def compile_candidates(path):
    path=Path(path)
    source=path.read_bytes()
    digest=hashlib.sha256(source).hexdigest()
    heading=''
    rules=[]
    for number,line in enumerate(source.decode('utf-8').splitlines(),1):
        match=HEADING.match(line)
        if match:
            heading=match.group(1).strip()
            continue
        match=ACTION.match(line)
        if not match:continue
        body=match.group(1).strip()
        if not body:continue
        rules.append(dict(rule_id=f'{digest[:12]}:{number}',source_sha256=digest,source_line=number,
            source_heading=heading,source_text=body,trigger=None,action=None,precondition=None,
            order_dependencies=[],observable_check=None,exception=None,review_status='author_candidate_unreviewed'))
    return dict(source_path=str(path.resolve()),source_sha256=digest,rule_candidates=rules,
                limitations='Bullet extraction only; no semantic parsing or validated rule dependencies.')

def main():
    import sys
    if len(sys.argv)!=2:raise SystemExit('usage: round271_rule_compiler.py SKILL.md')
    print(json.dumps(compile_candidates(sys.argv[1]),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
