"""Build paired review packets from original saved judge paths."""
from pathlib import Path
import subprocess,tempfile,shutil,json,hashlib,base64
R=Path(__file__).resolve().parents[1];S=R/'site-v2'
if S.exists():shutil.rmtree(S)
S.mkdir()
with tempfile.TemporaryDirectory(prefix='judge-review-original-') as directory:
 t=Path(directory)
 for name in subprocess.check_output(['git','ls-files','-z'],cwd=R).decode().split('\0'):
  if not name or name.startswith(('ui-src/','experiments/paired-review-v2/')):continue
  p=t/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','show','HEAD:'+name],cwd=R))
 subprocess.run(['python3','build_website.py'],cwd=t,check=True)
 shutil.copytree(t/'website/dist',S/'original')
 (S/'original/.nojekyll').unlink(missing_ok=True)
 shutil.copytree(t/'website/fonts',S/'fonts')
source=(R/'website/data.js').read_bytes();payload=json.loads(source.decode()[len('window.CIRCUIT_DATA='):].rstrip(';\n'))
data={'schema':1,'summary':{'judges':payload['summary']['judges']},'primary_audit':payload['primary_audit'],'source_sha256':hashlib.sha256(source).hexdigest(),'protocol_sha256':hashlib.sha256((R/'PROTOCOL.md').read_bytes()).hexdigest(),'cases':[{'row':c['row'],'outputs':{k:c['outputs'][k] for k in ['nominal@2','fixed_order@2','conservative@2']}} for c in payload['cases']]}
raw=(json.dumps(data,separators=(',',':'),allow_nan=False)+'\n').encode();(S/'data.json').write_bytes(raw)
sha=hashlib.sha256(raw).hexdigest();js=(R/'ui-src/review.mjs').read_bytes();integrity='sha256-'+base64.b64encode(hashlib.sha256(js).digest()).decode()
html=(R/'ui-src/template.html').read_text().replace('<!--CSS-->',(R/'website/style.css').read_text()+(R/'ui-src/review.css').read_text()).replace('<!--EDITOR-->',(R/'website/editor.html').read_text()).replace('EVIDENCE_SHA',sha).replace('REVIEW_INTEGRITY',integrity)
(S/'index.html').write_text(html);(S/'review.mjs').write_bytes(js)
shutil.copy(R/'ui-src/review-model.mjs',S/'review-model.mjs')
print('Built161 paired review cases; SHA',sha)
