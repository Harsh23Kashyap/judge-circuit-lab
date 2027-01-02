"""Apply reviewed copy edits to HTML text without changing scripts or saved data."""
from pathlib import Path
from html.parser import HTMLParser
import argparse, hashlib, json, re

REPLACEMENTS = {
    'What it set out to do.': 'Research question.',
    'Method in plain terms.': 'Method.',
    'What this application can establish': 'What the results show',
    'What this upgrade adds': 'What you can do here',
    'Provenance and an unrun next step': 'Sources and next experiment',
    'Scope, provenance and an unrun next step': 'Scope, sources and next experiment',
    'Scope and an unrun next step': 'Scope and next experiment',
    'This upgrade adds': 'This review tool adds',
    'This upgrade uses': 'This review tool uses',
    'This upgrade does not': 'This review tool does not',
    'reader-defined checks': 'your review checks',
    'reader-defined gates': 'your review requirements',
    'reader-defined tradeoff screening': 'screening tradeoffs against your limits',
    'A working selection & export desk': 'Compare bundles and export a selection',
    'This retrospective screen does not guarantee a budget for a new model.': 'These saved results do not guarantee the same budget will work for a new model.',
    'No visitor code, solver or compiler runs here.': 'The page replays saved checks; it does not run your code, a solver or a compiler.',
    'The JSON export includes the package version, data hash and claim IDs.': 'The JSON export includes the package version, data hash and claim IDs.',
    'The export is a JSON file with the package version, the data hash and the claim ids.': 'The JSON export includes the package version, data hash and claim IDs.',
    'The useful part is seeing exactly where those programs break.': 'Inspect where those programs give the wrong answer.',
    'The result is mixed, and the failure is useful.': 'The held-out results show where the gate failed.',
    'A priced observation. A wider conclusion.': 'What does another observation cost?',
    '0.0008 gained. The target failed.': '0.0008 gained, below the target.',
    'The useful question is what changed between preparation and commit.': 'Inspect what changed between preparation and commit.',
    'The same measured group outcomes can produce a different average when their proportions change.': 'Changing the group proportions changes the average, even when each group’s measured accuracy stays fixed.',
}

CREDITS = {
 'Codex wrote and ran the implementation and helped check the outputs.': '',
 'Codex handled implementation and execution on my Mac.': '',
 'Codex implemented and ran the study.': '',
 'Codex implemented and ran the experiment.': '',
 'Codex implemented and ran this local study and validator.': '',
 'Codex implemented and executed this work.': '',
 'Code and study implementation were produced with Codex assistance.': '',
 'Implementation and reanalysis were prepared with Codex assistance.': '',
 'Work in this repository was prepared with Codex assistance.': '',
 'Work was prepared with Codex assistance.': '',
 'Research was implemented with Codex assistance.': '',
 'Codex assisted with implementation, analysis, validation and presentation.': '',
 'Codex assisted with implementation, checks and presentation.': '',
 'Codex assisted the implementation and writing.': '',
 'Codex assisted with the implementation and interface.': '',
 'Codex assisted implementation and documentation.': '',
 'Codex assisted the work.': '',
 'Created with Codex assistance.': '',
 'Built with Codex assistance.': '',
 'Implemented with Codex assistance.': '',
 'Built with Codex assistance · ': '',
 'Research code and interface were developed with Codex assistance.': '',
 'The website visibly credits Codex assistance.': '',
 'The page visibly credits Codex assistance.': '',
 'Codex assistance is disclosed in the README and site footer.': '',
 'The visible footer credits Codex assistance.': '',
 'A visible footer credits Codex assistance.': '',
 'Retain Codex assistance credit.': '',
 'All public work credits Codex assistance.': '',
 'The footer credits Codex assistance.': '',
 'The footer credits Codex.': '',
 'Codex assistance is credited in the footer.': '',
 'Codex assistance is disclosed.': '',
 'Codex assistance is visibly credited on the website.': '',
 'Harsh Kashyap and Codex produced this independent work': 'This is independent work',
 'Harsh Kashyap and Codex produced this independent experiment.': 'This is an independent experiment.',
 'with Codex assistance for implementation, analysis and design': '',
 'with Codex assistance for implementation, analysis and presentation': '',
 'with Codex assistance for implementation, analysis': '',
 ', developed with Codex assistance': '',
 ', built with Codex assistance': '',
 ', with Codex assistance': '',
 ' with Codex assistance': '',
 ' · Codex-assisted implementation': '',
 ' · built with Codex assistance': '',
}

def replace_copy(text):
    result=text
    for old,new in sorted({**CREDITS, **REPLACEMENTS}.items(), key=lambda item:len(item[0]), reverse=True):
        pattern=re.escape(old).replace(r'\ ',r'\s+')
        result=re.sub(pattern,lambda _:new,result)
    return result

class CopyEditor(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source=source; self.lines=[0]; self.stack=[]; self.edits=[]
        self.lines.extend(m.end() for m in re.finditer('\n',source))
    def handle_starttag(self,tag,attrs):
        if tag not in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'): self.stack.append(tag)
    def handle_endtag(self,tag):
        if tag in self.stack: self.stack=self.stack[:len(self.stack)-1-self.stack[::-1].index(tag)]
    def handle_data(self,text):
        if any(t in self.stack for t in ('script','style','pre','code','blockquote','svg')): return
        new=replace_copy(text)
        new = new.replace('A smaller circuit, made inspectable.', 'How the smaller circuit chooses the next judge.')
        if new != text:
            assert re.findall(r'\d+(?:\.\d+)?',text)==re.findall(r'\d+(?:\.\d+)?',new), 'Numerical copy changed'
            line,col=self.getpos();start=self.lines[line-1]+col
            self.edits.append((start,start+len(text),new))
    def edited(self):
        self.feed(self.source); result=self.source
        for start,end,text in reversed(self.edits): result=result[:start]+text+result[end:]
        return result

class FocusHead(HTMLParser):
    def __init__(self, source):
        super().__init__(); self.lines=[0]+[m.end() for m in re.finditer('\n',source)]; self.head_end=None
    def handle_starttag(self, tag, attrs):
        if self.head_end is None and tag in ('body','main','header','nav','section','div','h1','p','form','button'):
            line,col=self.getpos(); self.head_end=self.lines[line-1]+col
    def handle_endtag(self, tag):
        if tag=='head' and self.head_end is None:
            line,col=self.getpos(); self.head_end=self.lines[line-1]+col

def visible_focus(source):
    if 'id="study-focus-visibility"' in source: return source
    parser=FocusHead(source); parser.feed(source)
    # Redirect-only index files have no interactive surface.
    if parser.head_end is None: return source
    style='<style id="study-focus-visibility">\n@layer study-focus-visibility {\n  :where(a,button,input,select,textarea,summary,[tabindex]):focus-visible {\n    outline: 2px solid #ffffff !important;\n    outline-offset: 2px !important;\n    box-shadow: 0 0 0 4px #24342d !important;\n  }\n}\n</style>\n'
    return source[:parser.head_end]+style+source[parser.head_end:]

def refine_review(page):
    if 'id="ui-content"' not in page:
        return page
    style = '.masthead, .masthead nav { min-inline-size: 0; flex-wrap: wrap; } .masthead > * { min-inline-size: 0; } .masthead a, h1, h2, .review-section p, .review-section label { overflow-wrap: anywhere; } .review-section select { box-sizing: border-box; min-inline-size: 0; max-inline-size: 100%; } #review-disposition { appearance: none; text-overflow: ellipsis; overflow: hidden; padding-inline-end: 26px; background-image: linear-gradient(45deg, transparent 50%, currentColor 50%), linear-gradient(135deg, currentColor 50%, transparent 50%); background-position: right 12px center, right 7px center; background-size: 5px 5px; background-repeat: no-repeat; }' + ' .review-controls label {min-inline-size:0;} select { appearance: none; text-overflow: ellipsis; overflow: hidden; min-inline-size: 0; max-inline-size: 100%; padding-inline-end: 26px; background-image: linear-gradient(45deg, transparent 50%, currentColor 50%), linear-gradient(135deg, currentColor 50%, transparent 50%); background-position: right 12px center, right 7px center; background-size: 5px 5px; background-repeat: no-repeat; }'
    reflow = '<style id="study-review-reflow">@media (max-width: 480px) {' + style + '}</style>'
    page = page.replace('</head>', reflow + '</head>', 1)
    return page.replace('<div class="scoreboard" aria-label=', '<div class="scoreboard" role="group" aria-label=')

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def readable_circuit_path(html):
    figure = re.search(r'(<svg\s+id="hero-circuit".*?</svg>)', html, re.S)
    if not figure or 'class="phone-circuit-path"' in html:
        return html

    steps = """
          <ol class="phone-circuit-path" aria-label="Illustrated path">
            <li>Query judge 1. Observe <strong>1</strong>.</li>
            <li>Follow that branch to judge 4. Observe <strong>0</strong>.</li>
            <li>Stop with predicted label <strong>1</strong>.</li>
          </ol>"""
    style = """
<style>
.phone-circuit-path { display: none; }
@media (max-width: 600px) {
  #hero-circuit .circuit-labels { display: none; }
  .phone-circuit-path {
    display: grid;
    gap: .3rem;
    margin: .6rem 0;
    padding-inline-start: 1.5rem;
    font-size: 1rem;
  }
}
</style>
"""
    html = html[:figure.end()] + steps + html[figure.end():]
    return html.replace('</head>', style + '</head>', 1)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('site');args=parser.parse_args();root=Path(args.site)
    assert (root/'index.html').is_file()
    changes=[]
    for path in sorted(root.rglob('*.html')):
        old=path.read_text();new=readable_circuit_path(CopyEditor(old).edited())
        if path.name == "index.html": new=refine_review(visible_focus(new))
        if new!=old:
            changes.append({'path':str(path.relative_to(root)),'before':digest(path),'after':hashlib.sha256(new.encode()).hexdigest()})
            path.write_text(new)
    # Only file inventories are refreshed; scientific records are never edited.
    for path in sorted(root.rglob('*manifest*.json'),key=lambda p:(-len(p.parts),p.name=='presentation-manifest.json',p.name)):
        try: data=json.loads(path.read_text())
        except (ValueError,UnicodeDecodeError): continue
        files=data.get('files',data) if isinstance(data,dict) else None
        if not isinstance(files,dict) or not files: continue
        if not all(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) and (path.parent/k).is_file() for k,v in files.items()): continue
        if any(k.endswith('.html') for k in files):
            for name in files: files[name]=digest(path.parent/name)
            path.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({'html_changes':changes,'scope':'Reviewed interface copy, contrast and keyboard focus; research records and calculations preserved.'}))
if __name__=='__main__': main()
