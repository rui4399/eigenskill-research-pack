import hashlib,json
from pathlib import Path
from transformers import AutoTokenizer
from round175_test_generation import ROOT,CASES,grade
from round175_model_tests import extract

def main():
    rows=[json.loads(x) for x in (ROOT/'outputs/round175_qwen25_test_generation.jsonl').read_text().splitlines()]
    tok=AutoTokenizer.from_pretrained(rows[0]['model'],local_files_only=True)
    assert len(rows)==8 and len({(r['task'],r['condition']) for r in rows})==8
    accepted=[]
    for row in rows:
        n=len(tok(row['prompt'],add_special_tokens=False).input_ids)
        assert n==row['prompt_tokens'] and n+row['max_new_tokens']<=row['context_budget']
        assert tok.decode(row['output_ids'],skip_special_tokens=True)==row['raw_output']
        assert CASES[row['task']]['task'] in row['prompt']
        reference={'none':'','structure':'Organize tests clearly. Return a complete check(fn) function.'}
        for condition,skill in [('property','property-based-testing'),('alternative','verification-before-completion')]:
            reference[condition]=(ROOT/'data/cross_family_skill_snapshots'/skill/'SKILL.md').read_text()
        ref=reference[row['condition']]
        assert ref in row['prompt'] and hashlib.sha256(ref.encode()).hexdigest()==row['reference_sha256']
        user=row['prompt'].split('<|im_start|>user\n',1)[1].split('<|im_end|>',1)[0]
        assert tok.apply_chat_template([{'role':'user','content':user}],tokenize=False,add_generation_prompt=True)==row['prompt']
        if row['result'] is not None:
            result=grade(CASES[row['task']],extract(row['raw_output']))
            assert result==row['result']
            accepted.append(dict(task=row['task'],condition=row['condition'],good_implementations_accepted=result['good_implementations_accepted'],mutants_killed=result['mutants_killed'],mutants_total=result['mutants_total']))
    summary=dict(records=8,successes=sum(r['success'] for r in rows),protocol_rejections=sum(r['protocol_error'] is not None for r in rows),budget_exhaustions=sum(r['budget_reached'] for r in rows),prompt_token_range=[min(r['prompt_tokens'] for r in rows),max(r['prompt_tokens'] for r in rows)],accepted=accepted,audit_passed=True)
    (ROOT/'outputs/round175_model_audit.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))

if __name__=='__main__':main()
