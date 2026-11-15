"""Read-only prefix diagnostic; does not infer effects or rerun grading."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', required=True)
    args = parser.parse_args()
    model_dir = Path('/home/rui/models') / args.model
    config_path = model_dir / 'generation_config.json'
    config_origin = 'generation_config.json'
    if config_path.exists():
        config = json.loads(config_path.read_bytes())
    else:
        from transformers import AutoConfig, GenerationConfig
        config_path = model_dir / 'config.json'
        config = GenerationConfig.from_model_config(AutoConfig.from_pretrained(model_dir, local_files_only=True)).to_dict()
        config_origin = 'GenerationConfig.from_model_config(AutoConfig); no generation_config.json'
    eos = config.get('eos_token_id')
    assert eos is not None, 'Need explicit saved generation EOS configuration'
    eos = {eos} if isinstance(eos, int) else set(eos)
    source = ROOT / f'outputs/round251_{args.model}_acceptance_behavior.jsonl'
    raw = source.read_bytes()
    raw = raw[:raw.rfind(b'\n') + 1]
    rows = [json.loads(line) for line in raw.splitlines()]
    assert len({(r['task'], r['condition']) for r in rows}) == len(rows)
    details = []
    for row in rows:
        ids = row['output_ids']
        cap = row['max_new_tokens']
        assert 0 < len(ids) <= cap
        assert row['budget_reached'] == (len(ids) == cap)
        terminal_eos = ids[-1] in eos
        assert not any(token in eos for token in ids[:-1]), 'Unexpected earlier EOS'
        route = ('cap_with_eos' if terminal_eos else 'cap_without_eos') if len(ids) == cap else ('early_eos' if terminal_eos else 'early_other_stop_needs_review')
        details.append(dict(task=row['task'], condition=row['condition'], tokens=len(ids),
                            route=route, saved_error=row['error'],
                            ends_in_code_fence=row['raw_output'].rstrip().endswith('```')))
    target = ROOT / f'outputs/round251_{args.model}_output_budget_{len(rows)}.json'
    assert not target.exists(), 'Refuse overwrite'
    result = dict(model=args.model, captured_records=len(rows), captured_bytes=len(raw),
                  captured_sha256=hashlib.sha256(raw).hexdigest(),
                  generation_config_sha256=hashlib.sha256(config_path.read_bytes()).hexdigest(),
                  eos_config_origin=config_origin,
                  configured_eos_ids=sorted(eos), route_counts=dict(Counter(r['route'] for r in details)),
                  details=details, model_generations=0, grader_executions=0,
                  limitations=['Saved generation config; not direct inspection of a live model object.',
                    'Cap without EOS indicates budget exhaustion, not proof the submitted program is incomplete.',
                    'No counterfactual longer-budget generation or condition effect estimates.',
                    'Incomplete public development prefix; never independent replication.'])
    target.write_text(json.dumps(result, indent=2) + '\n')
    check = json.loads(target.read_bytes())
    assert sum(check['route_counts'].values()) == len(check['details']) == len(rows)
    print(json.dumps({k:v for k,v in result.items() if k != 'details'}))

if __name__ == '__main__':
    main()
