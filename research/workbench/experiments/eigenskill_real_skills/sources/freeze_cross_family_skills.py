"""Freeze experimental reference documents, not assistant instructions."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
home = Path('/mnt/c/Users/18042')
plugin = home / '.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills'
sources = {
    'systematic-debugging': plugin / 'systematic-debugging/SKILL.md',
    'verification-before-completion': plugin / 'verification-before-completion/SKILL.md',
    'property-based-testing': home / '.codex/skills/property-based-testing/SKILL.md',
    'mcp-builder': home / '.codex/skills/mcp-builder/SKILL.md',
}
out = root / 'data/cross_family_skill_snapshots'
out.mkdir(parents=True, exist_ok=True)
manifest = []
for name, source in sources.items():
    content = source.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    destination = out / name / 'SKILL.md'
    destination.parent.mkdir(exist_ok=True)
    if destination.exists() and destination.read_bytes() != content:
        raise ValueError(f'Frozen source changed: {name}')
    destination.write_bytes(content)
    manifest.append(dict(name=name, source=str(source), snapshot=str(destination.relative_to(root)),
        sha256=digest, bytes=len(content), scope='SKILL.md only; linked files not bundled'))
(out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(manifest, ensure_ascii=False))
