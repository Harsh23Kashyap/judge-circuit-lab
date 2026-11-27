"""Bundle saved evidence and allowlisted static application files."""
import hashlib
import json
import shutil
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
web = ROOT / 'website'
summary = json.loads((ROOT / 'results/summary.json').read_text())
book = json.loads((ROOT / 'results/test-predictions.json').read_text())
beliefs = json.loads((ROOT / 'results/nominal-state-beliefs.json').read_text())
strata = defaultdict(list)
for index, row in enumerate(book['rows']):
    strata[row['task'], row['generator'], row['difficulty']].append(index)
indices = []
for key in sorted(strata):
    # Display selection depends only on frozen item IDs and metadata, never correctness.
    indices.extend(sorted(strata[key], key=lambda index: hashlib.sha256(book['rows'][index]['id'].encode()).hexdigest())[:5])
changed = [index for index in range(len(book['rows']))
           if book['predictions']['nominal@2'][index]['prediction'] != book['predictions']['conservative@2'][index]['prediction']]
indices = sorted(set(indices + changed))
keys = [key for key in book['predictions'] if key.startswith(('nominal@', 'conservative@', 'fixed_order@',
        'nominal_selective@', 'conservative_selective@', 'fixed_order_selective@'))]
cases = [{'row': book['rows'][index], 'primary_prediction_differs': index in changed,
          'outputs': {key: book['predictions'][key][index] for key in keys}}
         for index in indices]
bundle = {'summary': summary, 'beliefs': beliefs, 'cases': cases,
          'primary_audit': json.loads((ROOT / 'results/primary-audit.json').read_text()),
          'display_selection': '120 metadata-stratified display cases, plus every primary prediction disagreement (both fixes and regressions). Descriptive examples; all test items determine the metrics.'}
(web / 'data.js').write_text('window.CIRCUIT_DATA=' + json.dumps(bundle, separators=(',', ':')).replace('<', '\\u003c') + ';\n')
page = (web / 'template.html').read_text().replace('/* STYLE */', (web / 'style.css').read_text()).replace('<!-- EDITOR -->', (web / 'editor.html').read_text())
(web / 'index.html').write_text(page)
dist = web / 'dist'
if dist.exists():
    shutil.rmtree(dist)
dist.mkdir()
for name in ['index.html', 'app.js', 'data.js']:
    shutil.copy2(web / name, dist / name)
shutil.copy2(ROOT / 'results/summary.json', dist / 'summary.json')
shutil.copytree(web / 'fonts', dist / 'fonts')
(dist / '.nojekyll').touch()
print(f'Built {len(cases)} real saved display cases; {len(book["rows"])} test items remain in the research artifact.')
print(f'Allowlisted static payload: {sum(path.stat().st_size for path in dist.rglob("*") if path.is_file()):,} bytes')
