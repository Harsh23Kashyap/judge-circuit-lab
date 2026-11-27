"""Recount the public results without importing the study's metric implementation."""
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def ba(rows, outputs):
    by_class = [[out['prediction'] == row['label'] for row, out in zip(rows, outputs)
                 if row['label'] == value] for value in (0, 1)]
    return sum(sum(items) / len(items) for items in by_class) / 2 if all(by_class) else None


def close(left, right, name):
    require((left is None and right is None) or (left is not None and right is not None and abs(left - right) < 1e-10), name)


def validate():
    data = json.loads((ROOT / 'derived/paired-rows.json').read_text())
    ids = json.loads((ROOT / 'derived/frozen-ids.json').read_text())['ids']
    frozen = (ROOT / 'protocol-freeze.sha256').read_text()
    for name in ['derived/paired-rows.json', 'derived/frozen-ids.json']:
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() + '  ' + name in frozen,
                'The data no longer match the pre-fit freeze')
    require(len(ids) == len({item['id'] for item in ids}) == 1000, 'Exactly 1000 unique base IDs required')
    require(Counter(item['split'] for item in ids) == {'train': 600, 'development': 200, 'test': 200}, 'Split counts')
    id_splits = {item['id']: item['split'] for item in ids}
    seen = set()
    for row in data['rows']:
        require(row['id'] not in seen, 'Duplicate paired item')
        seen.add(row['id'])
        require(row['split'] == id_splits[row['group']], 'Variant crossed split')
        require(row['generator'] != 'gpt_5_4', 'Excluded generator entered the slice')
        require(row['label'] == int(row['programmatic_score'] == 1), 'Gold threshold changed')
        require(len(row['answers']) == 7 and row['answers'] == [int(score == 1) for score in row['raw_judge_scores']], 'Judge threshold changed')
    saved = json.loads((ROOT / 'results/test-predictions.json').read_text())
    summary = json.loads((ROOT / 'results/summary.json').read_text())
    selection = json.loads((ROOT / 'results/development-selection.json').read_text())
    test = [row for row in data['rows'] if row['split'] == 'test']
    require([row['id'] for row in test] == [row['id'] for row in saved['rows']], 'Test item ordering changed')
    require(selection['selection_used_test_outcomes'] is False, 'Selection boundary declaration')
    require(summary['selection_sha256'] == hashlib.sha256((ROOT / 'results/development-selection.json').read_bytes()).hexdigest(), 'Selection hash')
    require(summary['predictions_sha256'] == hashlib.sha256((ROOT / 'results/test-predictions.json').read_bytes()).hexdigest(), 'Predictions hash')
    checked = 0
    for record in summary['curves']:
        key = record['method'] + (f'@{record["budget"]}' if record['budget'] is not None else '')
        outputs = saved['predictions'][key]
        require(len(outputs) == len(test), 'Prediction count')
        for row, out in zip(test, outputs):
            require(out['prediction'] in [-1, 0, 1] and 0 <= out['posterior'] <= 1, 'Invalid verdict')
            require(len(set(out['path'])) == len(out['path']) and all(0 <= index < 7 for index in out['path']), 'Repeated/invalid query')
            close(out['cost'], len(out['path']), 'Cost must count revealed verdicts')
            if out['state'] is not None:
                expected = sum((row['answers'][judge] if judge in out['path'] else 2) * 3 ** judge for judge in range(7))
                require(out['state'] == expected, 'Final state includes unobserved or wrong judge bits')
        retained = [(row, out) for row, out in zip(test, outputs) if out['prediction'] >= 0]
        metrics = record['metrics']
        close(metrics['coverage'], len(retained) / len(test), 'Coverage')
        close(metrics['mean_cost'], sum(out['cost'] for out in outputs) / len(test), 'Mean cost')
        close(metrics['accuracy'], sum(out['prediction'] == row['label'] for row, out in zip(test, outputs)) / len(test), 'Accuracy')
        close(metrics['retained_accuracy'], sum(out['prediction'] == row['label'] for row, out in retained) / len(retained) if retained else None, 'Retained accuracy')
        task_scores = []
        for task in summary['criteria']:
            pairs = [(row, out) for row, out in retained if row['task'] == task]
            value = ba([pair[0] for pair in pairs], [pair[1] for pair in pairs])
            close(metrics['criterion_balanced_accuracy'][task], value, 'Criterion balanced accuracy')
            task_scores.append(value)
        close(metrics['macro_balanced_accuracy'], sum(task_scores) / len(task_scores) if all(value is not None for value in task_scores) else None, 'Macro BA')
        eligible = []
        for group in metrics['by_difficulty']:
            pairs = [(row, out) for row, out in zip(test, outputs) if row['task'] == group['task'] and row['difficulty'] == group['difficulty']]
            counts = [sum(row['label'] == value for row, _ in pairs) for value in (0, 1)]
            require(group['classes'] == counts and group['eligible'] == (len(pairs) >= 30 and min(counts) >= 5), 'Slice eligibility')
            pairs = [(row, out) for row, out in pairs if out['prediction'] >= 0]
            score = ba([x[0] for x in pairs], [x[1] for x in pairs])
            close(group['balanced_accuracy'], score, 'Slice BA')
            if group['eligible'] and score is not None:
                eligible.append(score)
        close(metrics['worst_eligible_difficulty_ba'], min(eligible) if eligible else None, 'Worst eligible slice')
        if record['budget'] is not None:
            require(record['development_mean_cost'] <= record['budget'] + 1e-12, 'Development operating point over budget')
        checked += len(outputs)
    nominal = next(r for r in summary['curves'] if r['method'] == 'nominal' and r['budget'] == 2)['metrics']
    conservative = next(r for r in summary['curves'] if r['method'] == 'conservative' and r['budget'] == 2)['metrics']
    close(summary['primary_delta']['macro_ba'], conservative['macro_balanced_accuracy'] - nominal['macro_balanced_accuracy'], 'Primary macro difference')
    worst = [nominal['worst_eligible_difficulty_ba'], conservative['worst_eligible_difficulty_ba']]
    delta = worst[1] - worst[0] if all(x is not None for x in worst) else None
    close(summary['primary_delta']['worst_difficulty_ba'], delta, 'Primary worst-slice difference')
    expected = [delta is not None and delta >= .01 - 1e-12, summary['primary_delta']['macro_ba'] >= -.01 - 1e-12,
                conservative['mean_cost'] <= 2.1 + 1e-12]
    require(list(summary['success_conditions'].values()) == expected, 'Success claim')
    require(summary['extension_met_all_success_conditions'] == all(expected), 'Combined success claim')
    report = {'status': 'passed', 'paired_items': len(data['rows']), 'test_items': len(test),
              'saved_predictions_recounted': checked, 'operating_points_and_references': len(summary['curves']),
              'independent_metric_implementation': True, 'source_projection_reparsed': False,
              'scope': 'Saved-data invariants, group split, cost/state/path and headline metric recount; independent DP toy tests run separately.'}
    (ROOT / 'results/validation.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    validate()
