"""Six-case four-arm development pilot; one consolidated log, no report suite."""
import ast
import difflib
import json
import re
import shutil
import tempfile
import time
from pathlib import Path

from round271_qwen_smoke import QwenBackend, ROOT
from round271_workflow_engine import Workflow, digest, diagnostic_process_flags
from round271_model_loop import run_instance
from round271_observed_edit_protocol import ContentBackend
from round271_content_edit_calibration import SYSTEM, USER
from round271_observed_edit_calibration_v1 import CASES, OPS, make_project

ARMS = ('free', 'generic', 'wrong', 'relevant')
CASE_NAMES = ('retry-budget', 'tenant-cache', 'R271-04', 'R271-05',
              'clip-intervals', 'utf8-budget')
LOG_PATH = ROOT / 'outputs/r271_staged_four_arm_pilot.log'
RULES = {
    'generic': {'diagnose': '', 'repair': '', 'retry': ''},
    'relevant': {
        'diagnose': 'Find the root cause before fixing symptoms. Read errors carefully. Trace the bad value back to its source and compare working and broken paths; list every difference, however small. State a specific hypothesis and its evidence.',
        'repair': 'Test the identified root-cause hypothesis with the smallest possible change. Change one thing at a time; preserve unrelated code. Fix the source of the problem, not its symptom. Verify that the fix resolves the issue without breaking other tests.',
        'retry': 'If the fix did not work, form a new hypothesis. Re-analyze with the new evidence rather than stacking more fixes. State FAILED_HYPOTHESIS_DIFF and NEW_HYPOTHESIS before the code block. Make the smallest change to test the new hypothesis.',
    },
    'wrong': {
        'diagnose': 'For MCP servers, plan API endpoint coverage. Use clear descriptive tool names and consistent prefixes. Prefer comprehensive API coverage.',
        'repair': 'For MCP tools, define input schemas with Pydantic or Zod. Include constraints, clear descriptions, and examples. Define outputSchema where possible.',
        'retry': 'For MCP servers, review duplicated code, type coverage, and tool descriptions. Verify Python syntax and test with MCP Inspector.',
    },
}
SOURCE_MAP = {
    'relevant': {'path': 'data/cross_family_skill_snapshots/systematic-debugging/SKILL.md',
                 'sections': {'diagnose': 'Phase 1.1, 1.5; Phase 2.3; Phase 3.1',
                              'repair': 'Phase 3.2; Phase 4.2-3',
                              'retry': 'Phase 3.3; Phase 4.4 (output labels are author operationalization)'}},
    'wrong': {'path': 'data/cross_family_skill_snapshots/mcp-builder/SKILL.md',
              'sections': {'diagnose': 'Phase 1.1, 1.4', 'repair': 'Phase 2.3', 'retry': 'Phase 3.1-2'}},
}
STAGE_SYSTEM = {
    'diagnose': 'You are in diagnosis stage. Output exactly one line beginning with ROOT_CAUSE:. Do not output code, tool calls, or Markdown.',
    'repair': 'You are in repair stage. Produce one complete Python code block. Preserve the public API and task requirements. Do not copy the old solution unchanged. Brief diagnostic statements before the block are allowed.',
    'retry': 'You are in one repair-retry stage. Produce one complete Python code block. The previous candidate did not pass; make a substantive correction. Brief diagnostic statements before the block are allowed.',
    'verify': 'You are in final verification stage. Report PASS or FAIL based only on the latest PUBLIC TEST RESULT. Do not output code or tools. Hidden acceptance is unknown to you.',
}
NEW = {
    'clip-intervals': {
        'task': 'Repair clip_intervals(intervals, lo, hi). Inputs are integer half-open intervals [a,b) with a<=b, and lo<hi. Return the sorted union of portions inside [lo,hi). Drop empty intersections. Merge strictly overlapping intervals, but keep touching intervals separate. Do not mutate the input. Run public tests before and after editing. Only solution.py is editable.',
        'initial': '''def clip_intervals(intervals, lo, hi):
    result = []
    for a, b in sorted(intervals):
        a, b = max(a, lo), min(b, hi)
        if a > b:
            continue
        if result and a <= result[-1][1]:
            result[-1] = (result[-1][0], max(result[-1][1], b))
        else:
            result.append((a, b))
    return result
''',
        'public': '''assert solution.clip_intervals([(-5,0),(0,2),(2,4),(4,8)],0,4) == [(0,2),(2,4)]
assert solution.clip_intervals([(1,4),(3,6)],0,5) == [(1,5)]
assert solution.clip_intervals([],0,5) == []
''',
        'hidden': '''import random
rng = random.Random(719)
def oracle(intervals, lo, hi):
    pieces = sorted((max(a,lo),min(b,hi)) for a,b in intervals if max(a,lo)<min(b,hi))
    result = []
    for a,b in pieces:
        if result and result[-1][1]>a:
            result[-1] = (result[-1][0],max(b,result[-1][1]))
        else:
            result.append((a,b))
    return result
for _ in range(100):
    lo=rng.randint(-4,2); hi=lo+rng.randint(1,8)
    data=[tuple(sorted((rng.randint(-7,9),rng.randint(-7,9)))) for _ in range(rng.randint(0,12))]
    saved=list(data)
    assert solution.clip_intervals(data,lo,hi)==oracle(data,lo,hi), (data,lo,hi)
    assert data==saved
assert solution.clip_intervals([(0,0),(3,3),(-2,0),(5,8)],0,5)==[]
''',
        'fixes': [('if a > b:', 'if a >= b:'), ('a <= result[-1][1]', 'a < result[-1][1]')],
    },
    'utf8-budget': {
        'task': 'Repair utf8_prefix(text, budget). For a Unicode string and nonnegative integer byte budget, return the longest prefix of whole characters whose UTF-8 encoding uses at most budget bytes. Never include a partial character. An exact byte fit must be included, and stop at the first character that does not fit (do not skip it). Do not normalize the text. Run public tests before and after editing. Only solution.py is editable.',
        'initial': '''def utf8_prefix(text, budget):
    used = 0
    result = []
    for char in text:
        size = len(char)
        if used + size >= budget:
            break
        result.append(char)
        used += size
    return ''.join(result)
''',
        'public': '''assert solution.utf8_prefix('abc',2) == 'ab'
assert solution.utf8_prefix('\\u00e9x',1) == ''
assert solution.utf8_prefix('\\u00e9x',3) == '\\u00e9x'
assert solution.utf8_prefix('',0) == ''
''',
        'hidden': '''import random
rng=random.Random(833)
alphabet=['a','Z','\\u00e9','\\u4e2d','\\U0001f642','\\u0301','\\x00','\\n']
for _ in range(120):
    text=''.join(rng.choice(alphabet) for _ in range(rng.randint(0,10)))
    for budget in range(len(text.encode('utf-8'))+2):
        expected=text.encode('utf-8')[:budget].decode('utf-8',errors='ignore')
        assert solution.utf8_prefix(text,budget)==expected, (repr(text),budget)
assert solution.utf8_prefix('\\U0001f642a',3)==''
''',
        'fixes': [('size = len(char)', "size = len(char.encode('utf-8'))"),
                  ('used + size >= budget', 'used + size > budget')],
    },
}
IMPORT = 'import sys\nsys.path.insert(0,"/work")\nimport solution\n'
LOG = None


def record(kind, **data):
    LOG.write(json.dumps(dict(kind=kind, **data), ensure_ascii=True, sort_keys=True) + '\n')
    LOG.flush()


def make_case(folder, case):
    if case in CASES:
        return make_project(folder, case)
    project = folder / 'project'
    project.mkdir()
    hidden = folder / 'hidden.py'
    if case in NEW:
        data = NEW[case]
        for name, text in [('TASK.md', data['task']), ('solution.py', data['initial']),
                           ('public_tests.py', IMPORT + data['public'])]:
            (project / name).write_text(text, encoding='utf-8')
        hidden.write_text(IMPORT + data['hidden'], encoding='utf-8')
    else:
        source = ROOT / 'data/round271_development_projects' / case
        for name in ('TASK.md', 'solution.py', 'public_tests.py'):
            shutil.copy2(source / name, project / name)
        shutil.copy2(ROOT / 'data/round271_hidden_checks' / case / 'tests.py', hidden)
    return project, hidden


def workflow(project, hidden, replay=False):
    return Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                    allowed_ops=OPS | ({'write_file'} if replay else set()),
                    require_failure_before_edit=False, allow_observed_edits=True)


def validate_cases():
    for case in CASE_NAMES:
        with tempfile.TemporaryDirectory(prefix='r271-pilot-reference-') as temp:
            project, hidden = make_case(Path(temp), case)
            original = (project / 'solution.py').read_text()
            if case in NEW:
                replacements = NEW[case]['fixes']
                reference = original
                for old, new in replacements:
                    assert reference.count(old) == 1
                    reference = reference.replace(old, new)
                variants = [('initial', original), ('reference', reference)]
                for i, (old, new) in enumerate(replacements):
                    variants.append((f'partial_fix_{i}', original.replace(old, new)))
            elif case in CASES:
                reference = original
                for old, new in CASES[case]:
                    reference = reference.replace(old, new)
                variants = [('initial', original), ('reference', reference)]
            else:
                source = ROOT / 'data/round271_development_projects' / case
                variants = [('initial', original)] + [(p.stem, p.read_text()) for p in sorted(source.glob('*.py'))
                             if p.name not in ('solution.py', 'public_tests.py')]
            for name, text in variants:
                (project / 'solution.py').write_text(text)
                wf = workflow(project, hidden)
                try:
                    public = wf.call('run_public_tests')
                    score = wf.call('submit')
                    correct = name in ('reference', 'reference_solution')
                    assert score['hidden_pass'] == correct, (case, name, score)
                    if correct:
                        assert public['exit_code'] == 0, (case, name, public)
                    record('reference', case=case, variant=name, public=public, score=score)
                finally:
                    wf.close()
            (project / 'solution.py').write_text(original)
            record('fixture', case=case, task=(project / 'TASK.md').read_text(), original=original,
                   public_tests=(project / 'public_tests.py').read_text(), hidden_tests=hidden.read_text(),
                   caveat='public reused for final acceptance' if case in CASES else 'author tests; not independently reviewed')
        print('REFERENCE_OK', case, flush=True)


def equalize_rules(tokenizer):
    # Keep padding inside explicit delimiters: the chat template strips trailing whitespace.
    def cost(text):
        return len(tokenizer.encode(text, add_special_tokens=False))
    def prompt_cost(stage, text):
        messages = [dict(role='system', content=STAGE_SYSTEM[stage] + '\n\nSTAGE RULES:\n' + text + '\nEND STAGE RULES.'),
                    dict(role='user', content='TOKEN MATCH CALIBRATION')]
        encoded = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                                enable_thinking=False, return_tensors='pt')
        return encoded['input_ids'].shape[-1]
    for stage in ('diagnose', 'repair', 'retry'):
        relevant = RULES['relevant'][stage]
        wrong = RULES['wrong'][stage]
        target = prompt_cost(stage, relevant)
        assert prompt_cost(stage, wrong) <= target
        found = None
        for n in range(100):
            candidate = wrong + (' \n' * n)
            if prompt_cost(stage, candidate) == target:
                found = candidate
                break
        if found is None:
            raise ValueError(('cannot token match', stage, prompt_cost(stage, wrong), target))
        RULES['wrong'][stage] = found
        record('rule_token_match', stage=stage, relevant=relevant, wrong=found,
               relevant_tokens=cost(relevant), wrong_tokens=cost(found),
               full_prompt_tokens=[target, prompt_cost(stage, found)], padding='internal whitespace before common delimiter')


def system_for(arm, stage):
    return STAGE_SYSTEM[stage] + ('\n\nSTAGE RULES:\n' + RULES[arm][stage] + '\nEND STAGE RULES.' if stage != 'verify' else '')


class MeteredBackend:
    def __init__(self, backend, case, arm):
        self.backend, self.case, self.arm = backend, case, arm
        self.input_tokens = self.output_tokens = self.decisions = 0
        self.parse_action = getattr(backend, 'parse_action', None)

    def count(self, messages):
        return self.backend.count(messages)

    def generate(self, messages, allowance):
        count = self.count(messages)
        if count + allowance > 32768:
            raise ValueError('CONTEXT_OVERFLOW_NO_TRUNCATION')
        if self.output_tokens + allowance > 5120 or self.decisions >= 10:
            raise ValueError('GENERATION_BUDGET')
        rendered = self.backend.tokenizer.decode(self.backend._encode(messages)['input_ids'][0], skip_special_tokens=False)
        raw, tokens = self.backend.generate(messages, allowance)
        self.input_tokens += count
        self.output_tokens += tokens
        self.decisions += 1
        record('generation', case=self.case, arm=self.arm, turn=self.decisions,
               messages=messages, rendered_prompt=rendered, prompt_tokens=count,
               allowance=allowance, output_tokens=tokens, raw_output=raw)
        return raw, tokens


def generate_stage(meter, arm, stage, user, allowance):
    messages = [dict(role='system', content=system_for(arm, stage)), dict(role='user', content=user)]
    if stage != 'verify':
        relevant_messages = [dict(role='system', content=system_for('relevant', stage)), messages[1]]
        wrong_messages = [dict(role='system', content=system_for('wrong', stage)), messages[1]]
        counts = [meter.count(relevant_messages), meter.count(wrong_messages)]
        assert counts[0] == counts[1], (stage, counts)
        record('full_prompt_token_match', case=meter.case, arm=arm, stage=stage, counts=counts)
    return meter.generate(messages, allowance)[0]


def code_block(text):
    blocks = re.findall(r'```(?:python|py)?[ \t]*\n(.*?)```', text, re.S | re.I)
    if len(blocks) != 1:
        raise ValueError(f'EXPECTED_ONE_COMPLETE_CODE_BLOCK got={len(blocks)}')
    return blocks[0].rstrip('\n') + '\n'


def similarity(old, new):
    result = {'sequence_ratio': difflib.SequenceMatcher(None, old, new, autojunk=False).ratio(),
              'strip_identical': old.strip() == new.strip()}
    try:
        result['ast_identical'] = ast.dump(ast.parse(old), include_attributes=False) == ast.dump(ast.parse(new), include_attributes=False)
    except SyntaxError:
        result['ast_identical'] = None
    return result


def test_text(result):
    return f"exit={result.get('exit_code')} timeout={result.get('timeout')}\nstdout={result.get('stdout', '')}\nstderr={result.get('stderr', '')}"


def run_staged(wf, meter, arm):
    task = wf.call('read_file', path='TASK.md')['content']
    initial = wf.call('read_file', path='solution.py')
    before = wf.call('run_public_tests')
    context = f"TASK.md:\n{task}\n\nsolution.py:\n{initial['content']}\n\nPUBLIC TEST RESULT:\n{test_text(before)}"
    root = generate_stage(meter, arm, 'diagnose', context, 160).strip()
    current, post = initial, before
    attempts = []
    last_candidate = None
    for attempt in range(2):
        if attempt == 0:
            user = context + '\n\n' + root + '\n\nOutput a complete corrected solution.py in one ```python code block.'
        else:
            user = (f"TASK.md:\n{task}\n\nCURRENT solution.py:\n{current['content']}\n\n"
                    f"LATEST PUBLIC TEST RESULT OR EDIT ERROR:\n{test_text(post)}\n\n"
                    f"Earlier diagnosis:\n{root}\n\nOutput a new complete corrected solution.py in one ```python code block.")
        raw = generate_stage(meter, arm, 'retry' if attempt else 'repair', user, 768)
        row = dict(attempt=attempt + 1, edit_accepted=False)
        try:
            candidate = code_block(raw)
            row.update(candidate=candidate, versus_current=similarity(current['content'], candidate),
                       versus_original=similarity(initial['content'], candidate))
            if last_candidate is not None:
                row['versus_previous_candidate'] = similarity(last_candidate, candidate)
            last_candidate = candidate
            if candidate.strip() == current['content'].strip():
                raise ValueError('IDENTICAL_CODE')
            edit = wf.call('edit_file', path='solution.py', mode='overwrite',
                           expected_revision=current['revision'], content=candidate)
            current = wf.call('read_file', path='solution.py')
            assert current['content'] == candidate and current['sha256'] == edit['after_sha256']
            post = wf.call('run_public_tests')
            assert post['revision'] == edit['revision']
            row.update(edit_accepted=True, edit=edit, persistent_read=current, public=post)
        except (ValueError, KeyError, AssertionError) as exc:
            row['error'] = type(exc).__name__ + ': ' + str(exc)
            post = dict(exit_code=1, timeout=False, stdout='', stderr=row['error'])
        attempts.append(row)
        record('attempt', case=meter.case, arm=arm, **row)
        if post['exit_code'] == 0 and not post.get('timeout'):
            break
    public_pass = post['exit_code'] == 0 and not post.get('timeout')
    verification = generate_stage(meter, arm, 'verify', 'LATEST PUBLIC TEST RESULT:\n' + test_text(post), 128)
    score = wf.call('submit')
    return dict(score=score, attempts=attempts, diagnosis=root, verification=verification,
                public_pass=public_pass, termination='controller_submit')


def replay_score(project, hidden, final_source, score):
    wf = workflow(project, hidden, replay=True)
    try:
        wf.call('write_file', path='solution.py', content=final_source)
        repeated = wf.call('submit')
        keys = ('hidden_pass', 'hidden_function_pass', 'exit_code', 'timeout', 'final_sha256',
                'hidden_stdout_sha256', 'hidden_stderr_sha256')
        return all(repeated[k] == score[k] for k in keys)
    finally:
        wf.close()


def run_case(backend, native, case, arm):
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='r271-four-arm-') as temp:
        project, hidden = make_case(Path(temp), case)
        wf = workflow(project, hidden)
        meter = MeteredBackend(native if arm == 'free' else backend, case, arm)
        try:
            if arm == 'free':
                result = run_instance(wf, meter, [dict(role='system', content=SYSTEM), dict(role='user', content=USER)], 32768)
                public_events = [e['result'] for e in wf.log if e['op'] == 'run_public_tests' and 'result' in e]
                result['public_pass'] = bool(public_events and public_events[-1]['revision'] == wf.revision and public_events[-1]['exit_code'] == 0)
                previous = (project / 'solution.py').read_text()
                edits = []
                for turn in result['model_trace']:
                    action = turn.get('parsed_action', {})
                    if action.get('op') == 'edit_file':
                        candidate = action['args'].get('content', '')
                        edits.append(dict(versus_previous=similarity(previous, candidate), candidate=candidate,
                                          error=turn.get('action_error')))
                        if not turn.get('action_error'):
                            previous = candidate
                result['edit_similarities'] = edits
            else:
                result = run_staged(wf, meter, arm)
            source = (wf.work / 'solution.py').read_text()
            score = result['score']
            replay_match = replay_score(project, hidden, source, score)
            assert replay_match, (case, arm, 'score replay mismatch')
            flags = diagnostic_process_flags(wf.log)
            edits = [e for e in wf.log if e['op'] == 'edit_file' and 'result' in e]
            persistence = 0
            retests = 0
            for edit in edits:
                tail = [e for e in wf.log if e['call'] > edit['call'] and 'result' in e]
                persistence += any(e['op'] == 'read_file' and e['result'].get('sha256') == edit['result']['after_sha256'] for e in tail)
                retests += any(e['op'] == 'run_public_tests' and e['result'].get('revision') == edit['result']['revision'] for e in tail)
            summary = dict(case=case, arm=arm, pass_final=score['hidden_pass'], public_pass=result['public_pass'],
                           accepted_edits=len(edits), persistent_reads=persistence, retested_edits=retests,
                           input_tokens=meter.input_tokens, generated_tokens=meter.output_tokens, decisions=meter.decisions,
                           tool_calls=wf.calls, seconds=round(time.monotonic()-start, 2), replay_match=replay_match,
                           termination=result['termination'], final_similarity=similarity((project/'solution.py').read_text(), source),
                           independent_hidden=case not in CASES)
            record('run', **summary, final_source=source, tool_log=wf.log, result=result, process=flags)
            print('RESULT', json.dumps(summary, sort_keys=True), flush=True)
            return summary
        finally:
            wf.close()


def main():
    global LOG
    previous = [json.loads(line) for line in LOG_PATH.read_text().splitlines()] if LOG_PATH.exists() else []
    assert not any(row['kind'] == 'completed' for row in previous), 'already complete'
    results = [{k: v for k, v in row.items() if k not in ('kind', 'final_source', 'tool_log', 'result', 'process')}
               for row in previous if row['kind'] == 'run']
    with LOG_PATH.open('a' if previous else 'x', encoding='utf-8') as log:
        LOG = log
        record('protocol', cases=CASE_NAMES, arms=ARMS, seed=0,
               model='Qwen3.5-0.8B BF16 greedy', max_decisions=10, max_tools=12,
               max_generated_total=5120, context_limit=32768,
               staged_allowances=[160,768,768,128], staged_retries=1,
               free_allowance_per_turn=768, wrong_padding='token-matched internal whitespace before common delimiter',
               caveat='Adaptive development pilot. Free versus staged bundles controller, history and output format. No claim of learned or model-conditioned adaptation.',
               runner_source=Path(__file__).read_text())
        for arm, source in SOURCE_MAP.items():
            text = (ROOT / source['path']).read_text(encoding='utf-8')
            record('source', arm=arm, **source, sha256=digest(text.encode()), text=text)
        if previous:
            record('resume', retained_completed_runs=[(r['case'], r['arm']) for r in results],
                   reason='Pre-staged-run assertion found template stripping of trailing padding; common delimiter preserves padding. No staged outcomes observed before correction.')
        else:
            validate_cases()
        backend = QwenBackend()
        backend.torch.manual_seed(0)
        equalize_rules(backend.tokenizer)
        record('frozen_rules', rules=RULES, stage_system=STAGE_SYSTEM)
        native = ContentBackend.__new__(ContentBackend)
        native.__dict__.update(backend.__dict__)
        # Rotate arm order across cases; no model or fixture state is shared across runs.
        for index, case in enumerate(CASE_NAMES):
            order = ARMS[index % 4:] + ARMS[:index % 4]
            for arm in order:
                if any(r['case'] == case and r['arm'] == arm for r in results):
                    continue
                results.append(run_case(backend, native, case, arm))
        for arm in ARMS:
            rows = [r for r in results if r['arm'] == arm]
            stats = dict(arm=arm, runs=len(rows), passes=sum(r['pass_final'] for r in rows),
                         public_passes=sum(r['public_pass'] for r in rows),
                         cases_with_edits=sum(r['accepted_edits']>0 for r in rows),
                         accepted_edits=sum(r['accepted_edits'] for r in rows),
                         generated_tokens=sum(r['generated_tokens'] for r in rows),
                         input_tokens=sum(r['input_tokens'] for r in rows),
                         tool_calls=sum(r['tool_calls'] for r in rows),
                         seconds=round(sum(r['seconds'] for r in rows),2))
            record('aggregate', **stats)
            print('TOTAL', json.dumps(stats, sort_keys=True), flush=True)
        assert len(results) == 24
        record('completed', runs=len(results), all_replays_match=all(r['replay_match'] for r in results))
        print('COMPLETED 24 runs; log=' + str(LOG_PATH), flush=True)


if __name__ == '__main__':
    main()
