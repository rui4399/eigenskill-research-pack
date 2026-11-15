"""Synthetic labels exercise metric plumbing; they are never research labels."""
import argparse
import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from round271_rule_quality_pilot import PACKS, REVIEW, ROOT, RULE_FIELDS, score


def rewrite(path, modify):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        rows = list(reader)
    for row in rows:
        modify(row)
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


class RuleQualityPilotTest(unittest.TestCase):
    def test_missing_reviews_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = argparse.Namespace(packs=PACKS, review_root=REVIEW,
                                      output=Path(tmp) / 'score.json')
            with self.assertRaisesRegex(ValueError, 'incomplete reviewer'):
                score(args)
            self.assertFalse(args.output.exists())

    def test_synthetic_completed_reviews_compute_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            review = folder / 'review'
            shutil.copytree(REVIEW, review)
            document = json.loads((ROOT / 'data/round271_semantic_rule_candidates_v2.json').read_text())
            by_id = {row['unit_id']: row for row in document['units']}
            for reviewer in ('A', 'B'):
                pair_path = review / f'reviewer_{reviewer}' / 'pilot_rule_task_labels.csv'
                def pair_label(row):
                    same = row['scenario_domain_candidate'] == row['rule_domain']
                    row['applicable_yes_no'] = 'yes' if same else 'no'
                    row['required_yes_no'] = 'yes' if same else 'no'
                    row['evidence_note'] = 'SYNTHETIC TEST ONLY'
                rewrite(pair_path, pair_label)
                rule_path = review / f'reviewer_{reviewer}' / 'rule_semantics.csv'
                def rule_label(row):
                    for field in RULE_FIELDS:
                        row[field] = 'yes'
                    row['evidence_note'] = 'SYNTHETIC TEST ONLY'
                rewrite(rule_path, rule_label)
            def pair_arb(row):
                rule = by_id[row['rule_id']]
                # Cross-domain pairs are marked no using the known scenario ID mapping.
                from round271_rule_quality_pilot import DOMAINS
                same = DOMAINS[row['scenario_id']] == rule['domain']
                value = 'yes' if same else 'no'
                row.update(reviewer_a_label=f'{value}:{value}', reviewer_b_label=f'{value}:{value}',
                           arbitrated_applicable=value, arbitrated_required=value,
                           arbitrated_dependency_ids=';'.join(edge['unit_id'] for edge in rule['dependencies']) if same else '',
                           disagreement_note='SYNTHETIC TEST ONLY')
            rewrite(review / 'pilot_rule_task_arbitration_blank.csv', pair_arb)
            def rule_arb(row):
                for field in RULE_FIELDS:
                    row[field] = 'yes'
                row['evidence_note'] = 'SYNTHETIC TEST ONLY'
            rewrite(review / 'rule_semantics_arbitration_blank.csv', rule_arb)
            output = folder / 'score.json'
            score(argparse.Namespace(packs=PACKS, review_root=review, output=output))
            result = json.loads(output.read_text())
            self.assertEqual(len(result['details']), 72)
            self.assertEqual(len(result['summary']), 9)
            self.assertTrue(all(0 <= row['rule_precision'] <= 1 for row in result['summary']
                                if row['rule_precision'] is not None))
            self.assertTrue(all(row['required'] == 32 for row in result['summary']))


if __name__ == '__main__':
    unittest.main()
