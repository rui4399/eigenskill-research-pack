"""Replay protocol checks without changing or repairing model submissions."""
import ast
import hashlib
import json
from pathlib import Path
from transformers import AutoTokenizer, AutoConfig
from round171_real_projects import ROOT, CASES, test_source

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    output = ROOT/'outputs'/'round172_qwen25_source_repair.jsonl'
    rows = [json.loads(line) for line in output.read_text().splitlines()]
    meta = json.loads(output.with_suffix('.meta.json').read_text())
    tok = AutoTokenizer.from_pretrained(meta['model'], local_files_only=True)
    config = AutoConfig.from_pretrained(meta['model'], local_files_only=True)
    assert meta['template_sha256'] == hashlib.sha256(tok.chat_template.encode()).hexdigest()
    assert meta['runner_sha256'] == sha(Path(__file__).with_name('round172_model_repair.py'))
    assert len(rows) == len(CASES) and {r['task'] for r in rows} == set(CASES)
    checks = []
    for row in rows:
        case = CASES[row['task']]
        user = ('Repair solution.py. Return only the complete Python source, no Markdown or explanation. '
                'Preserve the public function signature. No filesystem, process or network operations are needed.\n'
                +case['task']+'\nsolution.py:\n'+case['buggy']+'\nPublic regression tests:\n'+test_source(case))
        prompt = tok.apply_chat_template([{'role':'user','content':user}], tokenize=False,
                                        add_generation_prompt=True, enable_thinking=False)
        assert prompt == row['prompt']
        assert len(tok(prompt,add_special_tokens=False).input_ids) == row['prompt_tokens']
        assert row['context_budget'] <= config.max_position_embeddings
        assert row['prompt_tokens'] + row['max_new_tokens'] <= row['context_budget']
        assert tok.decode(row['output_ids'],skip_special_tokens=True) == row['source']
        assert row['tests_sha256'] == hashlib.sha256(test_source(case).encode()).hexdigest()
        try:
            ast.parse(row['source'])
            parsed = True
        except SyntaxError as exc:
            parsed = False
            assert str(exc) == row['parse_error']
        assert not parsed and row['execution'] is None and row['success'] is False
        checks.append(dict(task=row['task'],prompt_tokens=row['prompt_tokens'],
                           output_tokens=len(row['output_ids']),
                           budget_reached=len(row['output_ids']) >= row['max_new_tokens'],
                           strict_parse_passed=parsed, success=row['success']))
    report = dict(records=len(rows),strict_successes=0,protocol_checks_passed=True,
                  checks=checks,model_generations_in_audit=0,
                  source_hashes={name:sha(Path(__file__).with_name(name)) for name in
                                 ['round172_model_repair.py','round172_isolated_python.py',
                                  'round172_audit_source_repair.py']},
                  raw_output_sha256=sha(output),
                  limitation='All submissions fail strict parsing; no model submission executed. Public development tests only.')
    target=ROOT/'outputs'/'round172_source_repair_audit.json'
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__ == '__main__':
    main()
