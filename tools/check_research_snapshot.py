"""Offline structural checks of the research archive; never runs model code."""
import ast
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / 'research'
REAL = RESEARCH / 'workbench/experiments/eigenskill_real_skills'


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.anchors = []
        self.dependencies = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag == 'a' and attrs.get('href', '').startswith('#'):
            self.anchors.append(attrs['href'][1:])
        if tag in ('script', 'img', 'iframe', 'source', 'video', 'audio') and attrs.get('src') and not attrs['src'].startswith('data:'):
            self.dependencies.append(attrs['src'])
        if tag == 'link' and attrs.get('href') and not attrs['href'].startswith('data:'):
            self.dependencies.append(attrs['href'])


def check():
    counts = Counter()
    errors = []
    warnings = []
    index = json.loads((RESEARCH/'evidence_index.json').read_text(encoding='utf-8'))
    known_format_issues = {item['path']: item for item in index.get('historical_format_issues', [])}
    for path in sorted(RESEARCH.rglob('*')):
        if not path.is_file():
            continue
        if any(part.endswith('_model') for part in path.relative_to(RESEARCH).parts[:-1]):
            continue
        relative = str(path.relative_to(ROOT))
        if path.stat().st_size >= 100 * 1024 ** 2:
            errors.append(relative + ': exceeds ordinary GitHub file limit')
        if path.suffix.lower() in ('.json', '.jsonl'):
            try:
                text = path.read_text(encoding='utf-8-sig')
                if path.suffix.lower() == '.json':
                    json.loads(text)
                    counts['json_files'] += 1
                else:
                    for line in text.splitlines():
                        if line.strip():
                            json.loads(line)
                            counts['jsonl_rows'] += 1
                    counts['jsonl_files'] += 1
            except (ValueError, UnicodeError) as error:
                issue = path.relative_to(ROOT).as_posix()
                if issue in known_format_issues:
                    warnings.append(issue + ': preserved historical malformed JSON; not a validated result')
                    counts['known_historical_format_issues'] += 1
                else:
                    errors.append(relative + ': ' + str(error))
    source_files = list((REAL/'sources').glob('*.py'))
    source_files += list((RESEARCH/'workbench').glob('*.py'))
    source_files += [ROOT/'tools/check_research_snapshot.py', ROOT/'tools/run_r271_calibration.py']
    for path in source_files:
        try:
            ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))
            counts['python_sources'] += 1
        except (SyntaxError, UnicodeError) as error:
            errors.append(str(path.relative_to(ROOT)) + ': ' + str(error))

    assert len(index['latest_r271']) == 5
    for entry in index['latest_r271']:
        path = REAL / 'outputs' / entry['log']
        rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
        aggregates = [r for r in rows if r.get('kind') == 'aggregate']
        completed = [r for r in rows if r.get('kind') == 'completed']
        assert aggregates == entry['aggregates'], path.name
        assert completed == entry['completion'], path.name
        assert len(completed) == 1 and completed[0]['all_replays_match'] is True, path.name
        assert completed[0]['runs'] == sum(r['runs'] for r in aggregates), path.name
        counts['latest_r271_runs'] += completed[0]['runs']
        counts['completed_logs'] += 1
    assert counts['latest_r271_runs'] == 72

    html = (RESEARCH/'index.html').read_text(encoding='utf-8')
    doc = Document()
    doc.feed(html)
    assert not doc.dependencies, doc.dependencies
    assert len(set(doc.ids)) == len(doc.ids), 'duplicate HTML id'
    assert set(doc.anchors) <= set(doc.ids), 'broken HTML anchor'
    assert not re.search(r'(?:file://|(?:href|src)=["\'][A-Za-z]:[\\/])', html), 'local HTML dependency'
    counts['html_anchors'] = len(doc.anchors)
    if errors:
        print(json.dumps({'status':'failed','counts':counts,'errors':errors}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps({'status':'passed','counts':counts,'warnings':warnings,'scope':'structural checks only; no GPU inference or functional replay'}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(check())
