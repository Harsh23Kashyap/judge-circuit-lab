"""Apply accessibility fixes to the published copies of the original study."""
from pathlib import Path
from html.parser import HTMLParser
import hashlib,json,re,sys
root=Path(sys.argv[1]);assert (root/'index.html').is_file()
class FocusRegions(HTMLParser):
 def __init__(self,source):
  super().__init__(convert_charrefs=False);self.source=source;self.lines=[0];self.edits=[]
  for m in re.finditer('\n',source):self.lines.append(m.end())
 def handle_starttag(self,tag,attrs):
  attrs=dict(attrs)
  if tag!='div' or 'tabindex' in attrs:return
  if 'chart-frame' not in attrs.get('class','').split() and attrs.get('id')!='path-region':return
  text=self.get_starttag_text();extra=' tabindex="0"'
  if 'role' not in attrs:extra+=' role="region"'
  if not any(k.startswith('aria-label') for k in attrs):extra+=' aria-label="Recorded result comparison"'
  line,col=self.getpos();start=self.lines[line-1]+col
  self.edits.append((start+len(text)-1,extra))
 def edited(self):
  self.feed(self.source);text=self.source
  for start,extra in reversed(self.edits):text=text[:start]+extra+text[start:]
  return text
label_halo = """<style>
.circuit-labels .edge-label {
  paint-order: stroke fill;
  stroke: var(--paper);
  stroke-width: 3px;
  stroke-linejoin: round;
}
.circuit-replay-status {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
  border: 0;
}
</style>"""
keyboard_pan = """<script id="study-horizontal-scroll">
document.addEventListener('keydown', (event) => {
  const region = event.target;
  if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey
      || (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight')) return;
  if (!(region instanceof HTMLElement)
      || !region.matches(':is(.chart-frame,.chart-scroll,#path-region)[tabindex="0"]')
      || region.scrollWidth <= region.clientWidth + 1) return;

  const previous = region.scrollLeft;
  const step = Math.max(40, Math.floor(region.clientWidth / 4));
  region.scrollBy({left: event.key === 'ArrowRight' ? step : -step, behavior: 'instant'});
  if (region.scrollLeft !== previous) event.preventDefault();
});
</script>"""

def replace_once(source, old, new):
 assert source.count(old)==1, f'Expected one replay anchor: {old[:80]!r}'
 return source.replace(old,new,1)

def patch_path_accessibility(html, app):
 html=replace_once(
     html,
     '<output id="step-status"></output>',
     '<output id="step-status" aria-live="off"></output>'
     '<span id="path-announcement" class="circuit-replay-status" role="status" aria-atomic="true"></span>',
 )
 before,description=html.split('id="path-explanation"',1)
 attributes,remaining=description.split('>',1)
 html=before+'id="path-explanation"'+replace_once(attributes,'aria-live="polite"','')+'>'+remaining

 js=app.read_text()
 js=replace_once(js, '''  function button(label, pressed, action) {
    const node = document.createElement("button");
    node.type = "button";''', '''  function replaceButtons(container, ...buttons) {
    const active = document.activeElement;
    const key = container.contains(active) ? active.dataset.focusKey : undefined;
    const top = container.scrollTop;
    container.replaceChildren(...buttons);
    const replacement = buttons.find((button) => button.dataset.focusKey === key);
    if (replacement) {
      container.scrollTop = top;
      replacement.focus({ preventScroll: true });
    }
  }
  function button(label, pressed, action, key = label) {
    const node = document.createElement("button");
    node.type = "button";
    node.dataset.focusKey = key;''')
 for name in ('task-controls','method-controls','budget-controls','case-list'):
  js=replace_once(js,f'    byId("{name}").replaceChildren(',f'    replaceButtons(byId("{name}"),')
 js=replace_once(js, '''            renderCaseList();
            renderPath();
          },
        );''', '''            renderCaseList();
            renderPath();
          },
          item.row.id,
        );''')
 js=replace_once(js, '  function renderPath() {', """  function announcePath(prefix = "") {
    const status = byId("path-announcement");
    if (!status) return;
    const message = prefix + byId("step-status").textContent + ". " +
      byId("path-explanation").textContent;
    if (status.textContent !== message) status.textContent = message;
  }
  function renderPath(announce = true) {""")
 js=replace_once(js, '''    byId("play").textContent = playing
      ? "Pause"
      : finished
        ? "Replay path"
        : "Play path";''', '''    byId("play").textContent = !motion
      ? "Advance one step"
      : playing
        ? "Pause"
        : finished
          ? "Replay path"
          : "Play path";''')
 js=replace_once(js, '    drawPath(row, out, seen, finished);', '''    if (announce) announcePath();
    drawPath(row, out, seen, finished);''')
 js=replace_once(js, '''    if (state.step >= total) {
      stop();
      renderPath();
      return;
    }
    state.step += 1;
    renderPath();
    if (state.step === total) {
      stop();
      renderPath();
    } else timer = setTimeout(playTick, motion ? 1050 : 450);''', '''    state.step += 1;
    const finished = state.step === total;
    if (finished) stop();
    renderPath(false);
    if (finished) announcePath("Playback finished. ");
    else timer = setTimeout(playTick, 1050);''')
 js=replace_once(js, '''        stop();
        renderPath();
        return;
      }
      if (state.step === currentOutput().path.length + 1) state.step = 0;
      playing = true;
      playTick();''', '''        stop();
        renderPath(false);
        announcePath("Playback paused. ");
        return;
      }
      if (state.step === currentOutput().path.length + 1) state.step = 0;
      if (!motion) {
        state.step += 1;
        renderPath();
        return;
      }
      playing = true;
      playTick();''')
 js=replace_once(js, '      if (byId("play")) renderPath();', '      if (byId("play")) renderPath(false);')
 app.write_text(js)
 return html

count=0
diagrams=0
replays=0
for p in root.rglob('*.html'):
 parser=FocusRegions(p.read_text());new=parser.edited()
 if '<g class="circuit-labels"' in new and label_halo not in new:
  assert '</head>' in new
  new=new.replace('</head>',label_halo+'\n</head>',1)
  diagrams+=1
 if 'id="path-explanation"' in new and 'id="path-announcement"' not in new:
  new=patch_path_accessibility(new,p.with_name('app.js'))
  replays+=1
 if parser.edits:
  assert '</body>' in new
  before,after=new.rsplit('</body>',1)
  new=before+keyboard_pan+'\n</body>'+after
 if new!=parser.source:p.write_text(new)
 count+=len(parser.edits)
for p in sorted(root.rglob('*manifest*.json'),key=lambda p:len(p.parts),reverse=True):
 try:outer=json.loads(p.read_text());data=outer.get('files',outer)
 except Exception:continue
 if not isinstance(data,dict) or not data:continue
 if not all(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) and (p.parent/k).is_file() for k,v in data.items()):continue
 for name in data:data[name]=hashlib.sha256((p.parent/name).read_bytes()).hexdigest()
 p.write_text(json.dumps(outer,indent=2)+'\n')
assert count>0,'No matching original figures'
assert diagrams>0,'No matching circuit diagrams'
assert replays==diagrams,'Missing original replay presentation'
print(f'Keyboard focus and horizontal panning added to {count} wide figures and replay accessibility improved on {replays} circuit pages.')
