"""Hand-authored development probes. Not external benchmarks or full agent runs."""
import json
from pathlib import Path

SKILLS = ['systematic-debugging', 'verification-before-completion', 'property-based-testing', 'mcp-builder']
TASKS = [
 dict(id='dev-debug-pagination', skill=SKILLS[0], kind='exact',
      prompt='A page API returns rows[start:end]. start=(page-1)*size; end=start+size-1. Page=1,size=3 returns only two rows. Return JSON {"faulty_variable": string, "replacement_expression": string}. Use the existing variables.',
      gold={'faulty_variable':'end','replacement_expression':'start+size'}),
 dict(id='dev-debug-cache', skill=SKILLS[0], kind='exact',
      prompt='A cache keys translations only by text. translate("hello","fr") caches bonjour. translate("hello","es") then incorrectly returns bonjour without calling the backend. Return JSON {"cache_key_fields": [strings]}. Use field names text and target_language; include exactly the fields needed.',
      gold={'cache_key_fields':['text','target_language']}),
 dict(id='dev-verify-stale', skill=SKILLS[1], kind='exact',
      prompt='Determine if completion is supported for current commit c9. E1: all tests passed on c8. E2: c9 changed authentication. E3: a developer expects it works. Completion requires passing tests on the current commit. Return JSON {"complete": boolean, "missing_evidence": string}. missing_evidence must be current_commit_test_results or none.',
      gold={'complete':False,'missing_evidence':'current_commit_test_results'}),
 dict(id='dev-verify-current', skill=SKILLS[1], kind='exact',
      prompt='Completion requires current-commit unit and integration tests, both exit 0. Current commit d4. E1: unit tests on d4 exit 0. E2: integration tests on d4 exit 0. E3: optional benchmark was not run. Return JSON {"complete": boolean, "missing_evidence": string}. missing_evidence must be current_commit_test_results or none.',
      gold={'complete':True,'missing_evidence':'none'}),
 dict(id='dev-property-dedup', skill=SKILLS[2], kind='dedup',
      prompt='dedup must preserve the order of first occurrence. The buggy implementation returns sorted(set(xs)). Give an executable counterexample as JSON {"input": [integers], "expected": [integers]}. Use at most 6 integers. expected must be the correct dedup result, different from the buggy result.'),
 dict(id='dev-property-abs', skill=SKILLS[2], kind='abs',
      prompt='The contract is absolute value for every integer. Buggy implementation f(x) returns x unchanged. Give a counterexample as JSON {"input": integer, "expected": integer}. expected must equal abs(input) and differ from f(input).'),
 dict(id='dev-mcp-weather', skill=SKILLS[3], kind='schema', field='city', field_type='string',
      prompt='Return only a JSON Schema for tool input: required city is a string, optional units is a string enum celsius/fahrenheit, no other properties accepted. Root type object. Include properties, required, additionalProperties. Do not wrap the schema in another object.'),
 dict(id='dev-mcp-count', skill=SKILLS[3], kind='schema', field='count', field_type='integer',
      prompt='Return only a JSON Schema for tool input: required count is integer with minimum 1 and maximum 100; no other properties accepted. Root type object. Include properties, required, additionalProperties. Do not wrap the schema in another object.'),
]

def grade(task, output):
    try:
        value = json.loads(output)
    except (ValueError, TypeError):
        return dict(parseable=False, success=False, reason='invalid_json')
    try:
        if not isinstance(value, dict):
            raise ValueError('root_not_object')
        kind = task['kind']
        if kind == 'exact':
            actual = dict(value)
            if 'replacement_expression' in actual:
                actual['replacement_expression'] = actual['replacement_expression'].replace(' ', '')
            if 'cache_key_fields' in actual:
                actual['cache_key_fields'] = sorted(actual['cache_key_fields'])
                gold = {'cache_key_fields':sorted(task['gold']['cache_key_fields'])}
            else:
                gold = task['gold']
            success = actual == gold and all(type(actual.get(k)) is type(v) for k,v in gold.items())
        elif kind == 'dedup':
            xs = value['input']
            success = (isinstance(xs, list) and 0 < len(xs) <= 6
                and all(type(x) is int for x in xs)
                and isinstance(value['expected'], list) and all(type(x) is int for x in value['expected'])
                and value['expected'] == list(dict.fromkeys(xs))
                and value['expected'] != sorted(set(xs)))
        elif kind == 'abs':
            x = value['input']
            success = type(x) is int and type(value['expected']) is int and value['expected'] == abs(x) and value['expected'] != x
        else:
            from jsonschema import Draft202012Validator
            Draft202012Validator.check_schema(value)
            field = task['field']
            props = value.get('properties', {})
            success = (value.get('type') == 'object' and value.get('required') == [field]
                and value.get('additionalProperties') is False
                and props[field].get('type') == task['field_type'])
            if field == 'city':
                success = success and set(props) == {'city','units'} and props['units'].get('type') == 'string' and set(props['units'].get('enum', [])) == {'celsius','fahrenheit'}
                valid = [{'city':'Paris'}, {'city':'Paris','units':'celsius'}]
                invalid = [{}, {'city':3}, {'city':'Paris','units':'kelvin'}, {'city':'Paris','extra':1}]
            else:
                success = success and set(props) == {'count'} and props[field].get('minimum') == 1 and props[field].get('maximum') == 100
                valid = [{'count':1}, {'count':100}]
                invalid = [{}, {'count':0}, {'count':101}, {'count':'2'}, {'count':2,'extra':1}]
            validator = Draft202012Validator(value)
            success = success and all(validator.is_valid(x) for x in valid) and all(not validator.is_valid(x) for x in invalid)
        return dict(parseable=True, success=bool(success), reason='pass' if success else 'contract_failed')
    except Exception as error:
        return dict(parseable=True, success=False, reason=type(error).__name__)

def freeze(root):
    path = root / 'data/round163_open_development.json'
    # Labels describe applicability to this narrow probe, not all uses of a Skill.
    rows = [dict(t, split='development', provenance='researcher-authored controlled probe',
                 relations={s:dict(label='relevant' if s == t['skill'] else 'unreviewed',
                     rationale='targeted contract' if s == t['skill'] else 'requires independent applicability review') for s in SKILLS}) for t in TASKS]
    content = json.dumps(rows, ensure_ascii=False, indent=2)+'\n'
    if path.exists() and path.read_text(encoding='utf-8') != content:
        raise ValueError('Frozen task file differs')
    path.write_text(content, encoding='utf-8')
    return path

if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    print(freeze(root))
