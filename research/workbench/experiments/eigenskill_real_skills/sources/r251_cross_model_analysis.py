"""Frozen R251 cross-model exploratory analysis; no generation or regrading."""
import argparse
import hashlib
import itertools
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from round171_real_projects import ROOT


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def double_center(values):
    """Center the last two axes; preserve any bootstrap axis."""
    return (values - values.mean(axis=-1, keepdims=True)
            - values.mean(axis=-2, keepdims=True)
            + values.mean(axis=(-2, -1), keepdims=True))


def bootstrap_interactions(task_gains, groups, draws):
    """Resample identical task families for every model and Skill."""
    totals = np.stack([task_gains[..., g].sum(axis=-1) for g in groups], axis=-1)
    denominator = np.array([len(g) for g in groups])[draws].sum(axis=1)
    # Advanced indexing yields model x Skill x replicate x sampled-family.
    sampled = totals[..., draws].sum(axis=-1) / denominator
    matrices = np.moveaxis(sampled, -1, 0)
    return double_center(matrices)


def load_model(name, manifest, manifest_sha):
    raw_path = ROOT / f'outputs/round251_{name}_acceptance_behavior.jsonl'
    audit_path = ROOT / f'outputs/round252_{name}_integrity_snapshot.json'
    replay_path = ROOT / f'outputs/round251_{name}_grader_replay_780.json'
    analysis_path = ROOT / f'outputs/round251_{name}_paired_analysis.json'
    missing = [p.name for p in (raw_path, audit_path, replay_path, analysis_path) if not p.is_file()]
    if missing:
        raise ValueError(f'{name}: complete audit/replay/analysis evidence missing: {missing}')
    audit = json.loads(audit_path.read_text())
    replay = json.loads(replay_path.read_text())
    analysis = json.loads(analysis_path.read_text())
    raw = raw_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert audit['complete'] and replay['complete'], 'Incomplete model evidence'
    assert audit['input_manifest_sha256'] == manifest_sha
    assert replay['captured_records'] == 780 and replay['mismatches'] == 0
    assert replay['captured_bytes'] == len(raw)
    assert audit['captured_sha256'] == replay['captured_sha256'] == analysis['raw_sha256'] == digest
    assert replay['model'] == analysis['model'] == name
    assert analysis['grader_replay_sha256'] == sha(replay_path)
    rows = [json.loads(line) for line in raw.splitlines()]
    cells = {(r['task'], r['condition']): r for r in rows}
    expected = {(t['task'], c) for t in manifest['tasks'] for c in manifest['references']}
    assert len(rows) == len(cells) == 780 and set(cells) == expected
    for r in rows:
        assert r['model'] == name and r['input_manifest_sha256'] == manifest_sha
        assert r['dtype'] == 'bfloat16' and r['quantized'] is False
        assert r['acceptance_version'] == 'development-v2-r250'
        assert r['max_new_tokens'] == 768
    return cells, dict(raw_sha256=digest, audit_sha256=sha(audit_path),
                      replay_sha256=sha(replay_path), analysis_sha256=sha(analysis_path))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--models', nargs='+', required=True)
    p.add_argument('--output', required=True, help='New JSON basename under outputs')
    p.add_argument('--validate-one', action='store_true', help='Evidence gate only; no cross-model output')
    args = p.parse_args()
    assert len(args.models) == len(set(args.models))
    assert Path(args.output).name == args.output and args.output.endswith('.json')
    assert args.validate_one or len(args.models) >= 2
    mp = ROOT / 'data/round250_development_acceptance_v2.json'
    manifest = json.loads(mp.read_text())
    tasks = [t['task'] for t in manifest['tasks']]
    conditions = list(manifest['references'])
    skills = [c for c in conditions if 'structure-control:' + c in conditions]
    assert len(tasks) == 78 and len(conditions) == 10 and len(skills) == 4
    fp = ROOT / 'data/round243_candidate_scenario_families.json'
    family = json.loads(fp.read_text())
    assert family['source_sha256'] == manifest['parent_manifest_sha256']
    assignment = {r['task']: r['candidate_family'] for r in family['assignments']}
    assert set(assignment) == set(tasks)
    groups = defaultdict(list)
    for i, t in enumerate(tasks):
        groups[assignment[t]].append(i)
    assert len(groups) == 50
    models, provenance = {}, {}
    for name in args.models:
        models[name], provenance[name] = load_model(name, manifest, sha(mp))
    first = models[args.models[0]]
    for name, cells in models.items():
        for key, row in cells.items():
            assert row['user'] == first[key]['user'], (name, key, 'Different semantic input')
    if args.validate_one:
        print(json.dumps(dict(validated_models=args.models, cells_per_model=780,
                              cross_model_results=False)))
        return
    target = ROOT / 'outputs' / args.output
    assert not target.exists(), 'Refuse overwrite'
    gs = list(groups.values())
    rng = np.random.default_rng(251)
    draws = rng.integers(0, len(gs), size=(10000, len(gs)))
    den = np.array([len(g) for g in gs])[draws].sum(axis=1)

    def interval(values):
        totals = np.array([values[g].sum() for g in gs])
        return (100 * np.quantile(totals[draws].sum(axis=1) / den, [.025, .975])).tolist()

    outcomes = {name: {c: np.array([int(cells[t, c]['success']) for t in tasks])
                       for c in conditions} for name, cells in models.items()}
    gains = {name: {c: o[c] - o['format-control'] for c in skills}
             for name, o in outcomes.items()}
    delta = np.array([[gains[name][c].mean() for c in skills] for name in args.models])
    interaction = double_center(delta)
    assert np.allclose(interaction.sum(axis=0), 0) and np.allclose(interaction.sum(axis=1), 0)
    task_gains = np.array([[gains[name][c] for c in skills] for name in args.models])
    interaction_samples = bootstrap_interactions(task_gains, gs, draws)
    assert interaction_samples.shape == (10000, len(args.models), len(skills))
    assert np.allclose(interaction_samples.sum(axis=1), 0)
    assert np.allclose(interaction_samples.sum(axis=2), 0)
    interaction_ci = np.moveaxis(np.quantile(interaction_samples, [.025, .975], axis=0), 0, -1)
    contrasts = []
    for a, b in itertools.combinations(args.models, 2):
        for c in skills:
            values = gains[a][c] - gains[b][c]
            contrasts.append(dict(model_a=a, model_b=b, skill=c,
                gain_difference_pp=float(100 * values.mean()),
                candidate_family_bootstrap_95_pp=interval(values),
                nonzero_task_differences=int(np.count_nonzero(values))))
    details = [dict(task=t, candidate_family=assignment[t], model=name,
                    format_success=int(outcomes[name]['format-control'][i]),
                    skill_success={c: int(outcomes[name][c][i]) for c in skills},
                    paired_gain={c: int(gains[name][c][i]) for c in skills})
               for i, t in enumerate(tasks) for name in args.models]
    result = dict(models=args.models, skills=skills, tasks=78, candidate_families=50,
        independent_review=False, manifest_sha256=sha(mp), family_sha256=sha(fp),
        analysis_script_sha256=sha(Path(__file__)), provenance=provenance,
        absolute={name: {c: dict(successes=int(o[c].sum()), total=78) for c in conditions}
                  for name, o in outcomes.items()},
        gain_vs_format_pp=(delta * 100).tolist(), interaction_residual_pp=(interaction * 100).tolist(),
        interaction_residual_candidate_family_bootstrap_95_pp=(interaction_ci * 100).tolist(),
        interaction_rank_upper_bound=min(len(args.models)-1, len(skills)-1),
        model_pair_gain_contrasts=contrasts, paired_task_details=details,
        bootstrap=dict(seed=251, replicates=10000, unit='author-candidate family',
                       estimand='task-weighted paired gain difference; shared resamples'),
        limitations=['Post-generation exploratory analysis; no confirmatory p values or multiplicity control.',
          'Author-candidate groups only; no independently certified scenario independence.',
          'No relevance subgroups before independent relation review.',
          'Double centering defines a descriptive residual, not a neural mechanism.',
          'Residual intervals are pointwise exploratory intervals, not simultaneous or selection-adjusted.',
          'Low rank is structurally bounded by matrix dimensions, not discovered ability dimensionality.',
          'One checkpoint per training lineage does not identify a causal model-family effect.',
          'Public acceptance tests have known coverage gaps; pass is not full-domain correctness.',
          'No changes to outputs, grading, prompts, task selection or frozen scores.'])
    target.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(output=str(target), models=len(args.models), contrasts=len(contrasts))))


if __name__ == '__main__':
    main()
