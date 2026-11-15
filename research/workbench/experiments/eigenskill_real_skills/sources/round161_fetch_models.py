"""Download public, pinned official checkpoints without using credentials."""
import hashlib
import json
from pathlib import Path
from huggingface_hub import HfApi, snapshot_download

MODELS = {
    'allenai/OLMo-2-0425-1B-Instruct': '48d788eca847d4d7548f375ad03d3c9312f6139e',
    'HuggingFaceTB/SmolLM2-1.7B-Instruct': '31b70e2e869a7173562077fd711b654946d38674',
}
api = HfApi(token=False)
for repo, revision in MODELS.items():
    destination = Path('/home/rui/models') / repo.split('/')[-1]
    info = api.model_info(repo, revision=revision, files_metadata=True)
    print(json.dumps({'event': 'start', 'repo': repo, 'revision': info.sha}), flush=True)
    snapshot_download(repo, revision=revision, local_dir=destination, token=False,
        allow_patterns=['*.json', '*.safetensors', '*.model', '*.jinja', '*.txt', 'README.md'],
        max_workers=2)
    verified = []
    for sibling in info.siblings:
        path = destination / sibling.rfilename
        lfs = sibling.lfs
        if not path.is_file() or not lfs:
            continue
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
                digest.update(chunk)
        expected = lfs.sha256
        if digest.hexdigest() != expected:
            raise ValueError(f'Hash mismatch: {path}')
        verified.append({'file': sibling.rfilename, 'sha256': expected, 'bytes': path.stat().st_size})
    if not any(v['file'].endswith('.safetensors') for v in verified):
        raise ValueError('No verified safetensors weights')
    record = dict(repo=repo, revision=info.sha, token_used=False, verified_lfs=verified)
    (destination / 'eigenskill_download_manifest.json').write_text(json.dumps(record, indent=2))
    print(json.dumps({'event': 'verified', **record}), flush=True)
