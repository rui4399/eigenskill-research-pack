"""Complete-input CPU gate for the frozen 30-scene development matrix."""
import hashlib
import json
from pathlib import Path
from transformers import AutoTokenizer, AutoConfig
from round171_real_projects import ROOT
from round183_input_preflight import MODELS, sha
from round188_control_preflight import freeze

def main(manifest_path=None, output_path=None, report_path=None, expected_tasks=30, round_number=196):
    manifest_path = manifest_path or ROOT/'data/round195_development_manifest.json'
    output_path = output_path or ROOT/'outputs/round196_expanded_preflight.json'
    report_path = report_path or ROOT/'ROUND196_EXPANDED_PREFLIGHT_2026-11-09.md'
    manifest = json.loads(manifest_path.read_text())
    tasks, conditions = manifest['tasks'], manifest['references']
    assert len(tasks) == len({t['task'] for t in tasks}) == expected_tasks
    assert len(conditions) == 10
    rows = []
    for model in MODELS:
        path = Path('/home/rui/models')/model
        tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
        config = AutoConfig.from_pretrained(path, local_files_only=True)
        context = min(8192, getattr(config, 'text_config', config).max_position_embeddings)
        kwargs = dict(tokenize=False, add_generation_prompt=True)
        if model.startswith('Qwen3'):
            kwargs['enable_thinking'] = False
        for task in tasks:
            assert sha(task['presentation']) == task['presentation_sha256']
            for condition, ref in conditions.items():
                user = 'Reference (optional supporting material):\n'+ref+'\n\n'+task['presentation']
                prompt = tok.apply_chat_template([dict(role='user', content=user)], **kwargs)
                n = len(tok(prompt, add_special_tokens=False).input_ids)
                # Official templates may strip boundary whitespace only.
                assert user.strip() in prompt and task['presentation'].strip() in prompt
                assert n+768 <= context, (model, task['task'], condition, n, context)
                rows.append(dict(model=model, task=task['task'], condition=condition,
                    prompt_tokens=n, max_new_tokens=768, context_budget=context,
                    reference_tokens=len(tok(ref, add_special_tokens=False).input_ids),
                    user_sha256=sha(user), prompt_sha256=sha(prompt),
                    template_sha256=sha(tok.chat_template), template_kwargs=kwargs,
                    complete_input=True))
        print(json.dumps(dict(model=model, checked=expected_tasks*10)), flush=True)
    assert len(rows) == expected_tasks*10*len(MODELS)
    result = dict(scope='CPU tokenizer/config only; no behavioral results',
        manifest_sha256=hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        tasks=expected_tasks, conditions=10, models=len(MODELS), records=len(rows), rows=rows,
        summary={m:dict(max_prompt=max(r['prompt_tokens'] for r in rows if r['model']==m),
            context_budget=next(r['context_budget'] for r in rows if r['model']==m)) for m in MODELS})
    freeze(output_path, result)
    report = f'# R{round_number}：{expected_tasks}场景 × 十条件 × 五模型完整输入预检\n\n'
    report += f'实际通过{len(rows)}组本地分词器与模型配置检查；未加载权重、未生成回答，不是{len(rows)}条行为实验。全部保留完整用户消息和任务正文，逐条断言提示长度加768输出预算不超过模型上下文上限，保存模板、用户消息、提示和清单哈希。\n\n'
    report += '|模型|最长提示 token|上下文预算|预留输出 token|\n|---|---:|---:|---:|\n'
    for model, entry in result['summary'].items():
        report += f"|{model}|{entry['max_prompt']}|{entry['context_budget']}|768|\n"
    report += f'\n{expected_tasks}个场景仍为作者构造的公开开发任务；{expected_tasks*4}组Skill关系独立审核未完成。结构对照不是严格token长度匹配，保留通用遵循任务语义，不能独立识别纯格式效应。R191继续使用原22场景冻结输入，本轮不修改运行中批次。\n'
    report_path.write_text(report)

if __name__ == '__main__':
    main()
