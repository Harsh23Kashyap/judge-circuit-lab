"""Describe every primary disagreement from already-frozen saved predictions."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
book = json.loads((ROOT / 'results/test-predictions.json').read_text())
nominal = book['predictions']['nominal@2']
conservative = book['predictions']['conservative@2']
fixed = book['predictions']['fixed_order@2']
report = {'items': len(book['rows']), 'budget': 2, 'changed_paths': 0,
          'changed_predictions': 0, 'fixes': 0, 'regressions': 0,
          'nominal_fixed_identical_prediction_and_path': True, 'path_counts': {}}
for row, a, b, c in zip(book['rows'], nominal, conservative, fixed):
    report['changed_paths'] += a['path'] != b['path']
    report['changed_predictions'] += a['prediction'] != b['prediction']
    report['fixes'] += a['prediction'] != row['label'] and b['prediction'] == row['label']
    report['regressions'] += a['prediction'] == row['label'] and b['prediction'] != row['label']
    report['nominal_fixed_identical_prediction_and_path'] &= a['prediction'] == c['prediction'] and a['path'] == c['path']
for method in ['nominal', 'conservative']:
    counts = Counter(tuple(item['path']) for item in book['predictions'][method + '@2'])
    report['path_counts'][method] = [{'judges': list(path), 'items': count} for path, count in counts.most_common()]
(ROOT / 'results/primary-audit.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
