"""Configure archived R271 runners without changing their frozen source/logs."""
import argparse
import importlib
from pathlib import Path
import sys

EXPERIMENTS = {
    'four-arm': 'r271_staged_workflow_probe',
    'diagnosis': 'r271_diagnosis_ablation',
    'controlled': 'r271_controlled_diagnosis_eval',
    'value-feedback': 'r271_value_feedback_calibration',
    'reference-model': 'r271_qwen25_reference_calibration',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment', choices=EXPERIMENTS, required=True)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    model = args.model.expanduser().resolve()
    output = args.output.expanduser().resolve()
    if not model.is_dir():
        parser.error('model must be an existing local model directory')
    if output.exists():
        parser.error('output already exists; archived logs must not be overwritten')
    repo = Path(__file__).resolve().parents[1]
    sources = repo / 'research/workbench/experiments/eigenskill_real_skills/sources'
    archive = sources.parent / 'outputs'
    if output.is_relative_to(archive):
        parser.error('choose an output outside the archived outputs directory')
    sys.path.insert(0, str(sources))
    model_source = importlib.import_module('round271_qwen_smoke')
    runner = importlib.import_module(EXPERIMENTS[args.experiment])
    model_source.MODEL = str(model)
    if hasattr(runner, 'MODEL'):
        runner.MODEL = str(model)
    runner.LOG_PATH = output
    pilot = importlib.import_module('r271_staged_workflow_probe')
    frozen_record = pilot.record

    def record(kind, **data):
        if kind == 'protocol':
            data['archived_protocol_labels'] = {
                key: data[key] for key in ('model', 'model_path', 'dataset_role') if key in data
            }
            data['model'] = model.name + ' (configured rerun)'
            data['model_path'] = str(model)
            data['dataset_role'] = 'configured_development_rerun'
        frozen_record(kind, **data)

    pilot.record = record
    output.parent.mkdir(parents=True, exist_ok=True)
    print('Configured rerun:', args.experiment, 'model:', model, 'output:', output, flush=True)
    print('Historical protocol labels remain in frozen sources; this is a new configured rerun.', flush=True)
    runner.main()


if __name__ == '__main__':
    main()
