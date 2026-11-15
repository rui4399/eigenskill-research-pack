"""Replay actual tool events and grades; validate full prompt token counts."""
import argparse, json
from pathlib import Path
from transformers import AutoTokenizer
from round168_tool_episodes import Episode, TASKS
from round170_run_tool_calibration import PROTOCOL, parse_action

def main():
    p=argparse.ArgumentParser(); p.add_argument('paths',nargs='+'); a=p.parse_args(); reports=[]
    for filename in a.paths:
        path=Path(filename); meta=json.loads(path.with_suffix('.meta.json').read_text())
        tok=AutoTokenizer.from_pretrained(meta['model'],local_files_only=True)
        rows=[json.loads(line) for line in path.read_text().splitlines()]
        assert len(rows)==4 and {r['domain'] for r in rows}==set(TASKS)
        summary=[]
        for row in rows:
            ep=Episode(row['domain']); messages=[{'role':'user','content':PROTOCOL+TASKS[row['domain']]}]
            valid=errors=exhausted=0
            for t in row['turns']:
                prompt=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,enable_thinking=False)
                assert prompt==t['prompt']
                assert len(tok(prompt,add_special_tokens=False).input_ids)==t['prompt_tokens']
                assert t['prompt_tokens']+256<=t['context_budget']
                assert tok.decode(t['output_ids'],skip_special_tokens=True)==t['output']
                exhausted+=t['exhausted']
                messages.append({'role':'assistant','content':t['output']})
                try:
                    action=parse_action(t['output']); valid+=1
                    if action['tool']=='finish' and action['args']=={}:
                        assert t['response']=={'finished':True}; break
                    response=ep.call(action['tool'],action['args'])
                except (ValueError,TypeError) as exc:
                    response={'error':'invalid_action','detail':str(exc)}
                assert response==t['response']
                errors+=('error' in response or 'error' in response.get('result',{}))
                messages.append({'role':'user','content':'Tool response: '+json.dumps(response)+'\nReturn the next JSON action only.'})
            assert ep.events==row['events'] and ep.artifact==row['artifact'] and ep.grade()==row['grade']
            summary.append(dict(domain=row['domain'],success=row['grade']['success'],stop=row['stop'],
                                turns=len(row['turns']),valid_actions=valid,errors=errors,exhausted=exhausted))
        reports.append(dict(model=meta['model'],audit_passed=True,episodes=summary))
    output=Path(__file__).resolve().parents[1]/'outputs/round170_tool_calibration_audit.json'
    output.write_text(json.dumps(reports,indent=2)+'\n'); print(json.dumps(reports))
if __name__=='__main__': main()
