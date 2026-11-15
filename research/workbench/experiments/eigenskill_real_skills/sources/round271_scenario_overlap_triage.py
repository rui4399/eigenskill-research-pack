"""Read-only lexical triage of author scenario briefs against old task text."""
import csv
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[1]
BRIEFS = ROOT / 'data/round271_scenario_candidate_briefs_v1.json'
OUTPUT = ROOT / 'data/round271_scenario_overlap_triage_v1.csv'


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    scenarios = json.loads(BRIEFS.read_text(encoding='utf-8'))['scenarios']
    historical = sorted(p for p in (ROOT / 'data').rglob('TASK.md')
                        if 'round271_' not in str(p))
    old_text = [p.read_text(encoding='utf-8', errors='replace') for p in historical]
    new_text = [' '.join([s['semantic_family_candidate'], s['initial_task_or_defect'],
                          s['observable_workflow_target'], s['hidden_acceptance_outline']]) for s in scenarios]
    documents = new_text + old_text
    word = TfidfVectorizer(stop_words='english', ngram_range=(1, 2), sublinear_tf=True)
    chars = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True)
    w = cosine_similarity(word.fit_transform(documents[:len(new_text)]),
                          word.transform(old_text))
    c = cosine_similarity(chars.fit_transform(documents[:len(new_text)]),
                          chars.transform(old_text))
    scores = 0.6 * w + 0.4 * c
    rows = []
    for i, scenario in enumerate(scenarios):
        order = sorted(range(len(historical)), key=lambda j: (-scores[i, j], str(historical[j])))[:5]
        for rank, j in enumerate(order, 1):
            rows.append({'scenario_id': scenario['scenario_id'], 'candidate_family': scenario['semantic_family_candidate'],
                         'rank': rank, 'historical_task': str(historical[j].relative_to(ROOT)).replace('\\', '/'),
                         'lexical_score': f'{scores[i, j]:.4f}', 'reviewer_decision': '', 'reviewer_note': ''})
    with OUTPUT.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({'scenario_briefs': len(scenarios), 'historical_tasks': len(historical),
                      'candidate_pairs': len(rows), 'output': str(OUTPUT),
                      'warning': 'Lexical triage only; no independence certification or reviewer labels.'}))


if __name__ == '__main__':
    main()
