"""Run the built dashboard's JavaScript and report what each chart actually drew.

    ./run.sh check_charts.py           every section, and any chart that drew nothing
    ./run.sh check_charts.py --json    machine-readable summary

Every other check in this project reads the DATA. This one runs the PAGE. It
executes dashboard.html's script against a small fake DOM in JavaScriptCore —
which ships with macOS, so there is nothing to install — then counts the lines
and bars each card produced.

Why it exists: the Asia FX card listed ten currency pairs and drew two. Eight of
the ten keys were FRED ids left behind when FX moved to Yahoo, and a key that
resolves to nothing is filtered out silently. check_panel.py could not see it
(the keys arrive through a loop, not a literal `keys:[...]`), the build was
clean, and the page looked fine at a glance. Aaron found it by eye. A chart that
draws nothing is the one defect a static check keeps missing, so this one runs
the code and looks at the output.

WHAT THIS IS NOT: it is not a browser and it does not render. It proves that a
card produced N line elements from real data; it says nothing about whether the
result is legible — axis decimals, mixed magnitudes, a forced zero baseline.
Those still need eyes. Treat a clean run as "nothing is empty", not "the page is
good".
"""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE / "dashboard.html"
AS_JSON = "--json" in sys.argv

# Runs under Node.js (GitHub's Linux machines) or, where Node is absent, under
# macOS's own JavaScript (osascript). Only the file read differs.
SHIM = r"""var readFile;
if(typeof require!=='undefined'){var fs=require('fs');
  readFile=function(p){return fs.readFileSync(p,'utf8');};}
else{ObjC.import('Foundation');
  readFile=function(p){return $.NSString.stringWithContentsOfFileEncodingError(p,$.NSUTF8StringEncoding,null).js;};}
var BASE='__BASE__';

// ---- a DOM small enough to write and large enough to run this page

// ---- a tag-soup parser: enough to turn innerHTML into real nodes so that
// querySelector('svg') and getElementById on generated markup both work.
var VOID={br:1,img:1,input:1,hr:1,meta:1,link:1,use:1,stop:1};
function parseHTML(html,into){
  var re=/<\/?([A-Za-z][A-Za-z0-9:-]*)((?:[^">]|"[^"]*")*)\/?>|([^<]+)/g, m, stack=[into];
  while((m=re.exec(html))!==null){
    if(m[3]!==undefined){
      var txt=m[3];
      if(txt.trim()){ var t=stack[stack.length-1]; t._text=(t._text||'')+txt; }
      continue;
    }
    var tag=m[1], raw=m[0], attrs=m[2]||'';
    if(raw.charAt(1)==='/'){ if(stack.length>1)stack.pop(); continue; }
    var e=mkEl(tag);
    var ar=/([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*"([^"]*)"/g, a;
    while((a=ar.exec(attrs))!==null){
      e.attrs[a[1]]=a[2];
      if(a[1]==='class')e.className=a[2];
      if(a[1].indexOf('data-')===0)e.dataset[a[1].slice(5).replace(/-(\w)/g,function(s,c){return c.toUpperCase();})]=a[2];
    }
    stack[stack.length-1].appendChild(e);
    if(!VOID[tag.toLowerCase()] && raw.charAt(raw.length-2)!=='/') stack.push(e);
  }
  return into;
}

var ALL=[];
function mkEl(tag){
  var e={tagName:(tag||'div').toUpperCase(),children:[],attrs:{},style:{},dataset:{},
    _text:'',_html:'',classList:null,parentNode:null};
  e.classList={add:function(c){e.className=((e.className||'')+' '+c).trim();},
    contains:function(c){return (' '+(e.className||'')+' ').indexOf(' '+c+' ')>=0;}};
  e.setAttribute=function(k,v){e.attrs[k]=String(v); if(k==='class')e.className=String(v);};
  e.getAttribute=function(k){return k in e.attrs?e.attrs[k]:null;};
  e.appendChild=function(c){c.parentNode=e; e.children.push(c); return c;};
  e.insertBefore=function(c,r){c.parentNode=e; e.children.unshift(c); return c;};
  e.removeChild=function(c){var i=e.children.indexOf(c); if(i>=0)e.children.splice(i,1); return c;};
  e.addEventListener=function(){};
  e.removeEventListener=function(){};
  e.getBoundingClientRect=function(){return {left:0,top:0,width:640,height:240,right:640,bottom:240};};
  e.querySelectorAll=function(sel){return matchAll(e,sel);};
  e.querySelector=function(sel){var m=matchAll(e,sel); return m.length?m[0]:null;};
  e.closest=function(){return null;};
  e.focus=function(){}; e.blur=function(){};
  e.offsetTop=0; e.offsetLeft=0; e.scrollTop=0; e.offsetWidth=640; e.clientWidth=640;
  Object.defineProperty(e,'textContent',{get:function(){return e._text;},
    set:function(v){e._text=String(v); e.children=[];}});
  Object.defineProperty(e,'innerHTML',{get:function(){return e._html;},
    set:function(v){e._html=String(v); e.children=[]; e._text=''; parseHTML(e._html,e);}});
  Object.defineProperty(e,'firstChild',{get:function(){return e.children[0]||null;}});
  Object.defineProperty(e,'lastChild',{get:function(){return e.children[e.children.length-1]||null;}});
  Object.defineProperty(e,'childNodes',{get:function(){return e.children;}});
  ALL.push(e);
  return e;
}
function descendants(root,out){
  out=out||[];
  for(var i=0;i<root.children.length;i++){out.push(root.children[i]); descendants(root.children[i],out);} 
  return out;
}
function matchAll(root,sel){
  // supports '.cls', 'tag', '#id', and comma lists — enough for this page
  var parts=sel.split(',').map(function(s){return s.trim();});
  var pool=descendants(root);
  var hit=[];
  pool.forEach(function(el){
    for(var i=0;i<parts.length;i++){
      var p=parts[i];
      var last=p.split(/\s+/).pop();       // ignore ancestry, over-match is fine here
      if(last.charAt(0)==='.'){ if(el.classList.contains(last.slice(1))){hit.push(el);return;} }
      else if(last.charAt(0)==='#'){ if(el.attrs.id===last.slice(1)){hit.push(el);return;} }
      else if(last.indexOf('[')>=0){ var m=last.match(/^(\w*)\[([\w-]+)/); 
        if(m&&(m[2] in el.attrs)&&(!m[1]||el.tagName===m[1].toUpperCase())){hit.push(el);return;} }
      else if(el.tagName===last.toUpperCase()){hit.push(el);return;}
    }
  });
  return hit;
}
var byId={};
// Parse the page's REAL markup, so .topbar, the range buttons and every section
// container exist exactly as they do in the browser.
var root=mkEl('div');
parseHTML(readFile(BASE+'body.html'),root);
descendants(root).forEach(function(e){ if(e.attrs.id) byId[e.attrs.id]=e; });
var payloadEl=mkEl('script'); payloadEl.attrs.id='payload';
payloadEl._text=readFile(BASE+'payload.json'); byId['payload']=payloadEl;

var document={
  getElementById:function(id){
    if(byId[id])return byId[id];
    var all=descendants(root);
    for(var i=0;i<all.length;i++) if(all[i].attrs.id===id) return all[i];
    return null;},
  createElement:mkEl,
  createElementNS:function(ns,tag){return mkEl(tag);},
  querySelectorAll:function(sel){return matchAll(root,sel);},
  querySelector:function(sel){var m=matchAll(root,sel);return m.length?m[0]:null;},
  addEventListener:function(){},
  documentElement:mkEl('html'),
  body:root
};
// The page does `window.renderFxBars = f` and later calls `renderFxBars()` bare.
// That is correct in a browser, where window IS the global object — so the shim
// has to make it the global object too, or the call fails for the wrong reason.
var G=(function(){return this;})();
G.window=G;
G.document=document;
G.addEventListener=function(){};
G.innerWidth=1320; G.devicePixelRatio=2;
G.getComputedStyle=function(){return {getPropertyValue:function(){return '#000';}};};
G.location={protocol:'https:',hostname:'claude.ai',pathname:'/x',href:'https://claude.ai/x',
  replace:function(){}};
G.navigator={userAgent:'shim'};
G.requestAnimationFrame=function(f){f(0);};
G.setTimeout=function(f){try{f();}catch(e){}};
G.fetch=function(){return Promise.reject(new Error('blocked'));};
G.alert=function(){throw new Error('alert() was called — suppressed in an artifact');};
G.ResizeObserver=function(){this.observe=function(){};this.disconnect=function(){};};
G.matchMedia=function(){return {matches:false,addEventListener:function(){}};};

var src=readFile(BASE+'page.js');
var errs=[];
try{
  new Function(src).call(G);
  console.log('PAGE SCRIPT RAN with no thrown error');
}catch(e){ console.log('THREW: '+e.message); errs.push(e); }

// ---- assertions
function say(label,val){console.log('  '+label+': '+val);}
console.log('');
console.log('SNAPSHOT BANNER');
say('snapmsg text', JSON.stringify(byId['snapmsg']._text));
say('snapmsg class', byId['snapmsg'].className);
say('stamp text', JSON.stringify(byId['stamp']._text));

console.log('');
console.log('ASIA FX % BARS (the bug: only 2 of 10 rendered)');
var fxhtml='';
descendants(byId['sec-fx']).forEach(function(e){ if(e._html&&e._html.indexOf('class="hb"')>=0)fxhtml=e._html;});
if(!fxhtml){ // it is set via getElementById('fxbars'), created inside innerHTML — check that path
  console.log('  (fxbars lives inside an innerHTML string, so it is not a real node in this shim)');
}
say('rows found in an .hb list', (fxhtml.match(/class="hb"/g)||[]).length);
var names=(fxhtml.match(/class="nm">([A-Z]{3})</g)||[]).map(function(s){return s.slice(11,14);});
say('currencies drawn', names.join(' ') || '(none captured)');

console.log('');
console.log('CALENDAR');
say('calnote', JSON.stringify(byId['calnote']._text).slice(0,300));
say('country buttons html', byId['cctry']._html.slice(0,200));
var evl=byId['evlist'];
say('evlist child nodes', evl.children.length);
var rows=evl.children.filter(function(c){return c.classList.contains('ev');});
var seps=evl.children.filter(function(c){return c.classList.contains('daysep');});
say('event rows', rows.length);
say('day separators', seps.length);
if(seps.length)say('first separator', JSON.stringify(seps[0]._text));
var withActual=rows.filter(function(r){return r.classList.contains('done');});
var awaited=rows.filter(function(r){return r.classList.contains('wait');});
say('rows marked printed (done)', withActual.length);
say('rows marked awaited', awaited.length);
var tagged=rows.filter(function(r){return r._html.indexOf('class="ctag"')>=0;});
say('rows carrying a country badge', tagged.length);
if(rows.length){
  console.log('  first 6 rows:');
  rows.slice(0,6).forEach(function(r){
    var t=r._html.replace(/<[^>]*>/g,'|').replace(/\|+/g,' | ').trim();
    console.log('    '+t.slice(0,150));
  });
}

console.log('');
console.log('EVERY CHART: does it actually draw any data?');
var SECS=['sec-fedpath','sec-fed','sec-bs','sec-infl','sec-jobs','sec-rates','sec-rates-ma','sec-credit','sec-debt','sec-fxrates',
          'sec-asiarates','sec-fx','sec-fxlevels',
          'sec-crude','sec-crude2','sec-products','sec-metals-norm','sec-metals-ind',
          'sec-useq','sec-useq-ma','sec-lead','sec-asiaeq','sec-asiaeq-ind','sec-ai-names','sec-ai'];
var emptyCharts=[];
SECS.forEach(function(sid){
  var host=byId[sid]; if(!host){console.log('  MISSING SECTION '+sid);return;}
  var cards=descendants(host).filter(function(e){return e.classList.contains('card');});
  var lines=0, titles=[];
  cards.forEach(function(c){
    var t=descendants(c).filter(function(e){return e.tagName==='H3';});
    var title=t.length?(t[0]._text||'(untitled)'):'(untitled)';
    var paths=descendants(c).filter(function(e){
      return (e.tagName==='PATH'||e.tagName==='POLYLINE')&&e.classList.contains('ln');});
    var bars=descendants(c).filter(function(e){return e.classList.contains('hb')||
      e.classList.contains('fwb')||e.classList.contains('mt')||e.classList.contains('bar');});
    lines+=paths.length;
    titles.push(title+' ['+paths.length+' lines'+(bars.length?', '+bars.length+' bars':'')+']');
    if(!paths.length&&!bars.length)emptyCharts.push(sid+' / '+title);
  });
  console.log('  '+sid+': '+cards.length+' cards — '+titles.join('; '));
});
console.log('');
if(emptyCharts.length){
  console.log('CHARTS THAT DREW NOTHING ('+emptyCharts.length+'):');
  emptyCharts.forEach(function(x){console.log('  '+x);});
}else{
  console.log('No chart drew zero series.');
}
if(errs.length)console.log('(ran with errors)');
"""


# Mojibake is a readability defect, not a cosmetic one: Aaron read
# "350â€"375bp" off the fed funds table and "Mon 14 Sept Â·" off the calendar.
# The page had no charset declaration at all, so the browser guessed
# Windows-1252 and every multi-byte character came apart. Two things must hold —
# the file must declare utf-8 early enough to be believed (a browser only scans
# the first 1024 bytes), and no already-broken sequence may be baked into it.
# The characters this page actually uses that break under a wrong encoding.
# The broken forms are DERIVED, never typed: writing "â€”" by hand is how a
# first attempt at this check silently matched nothing, because the real
# sequence ends U+201D and the typed one ended U+2014. Encoding the character as
# UTF-8 and decoding those bytes as cp1252 is exactly what the browser did.
_CHARS = {"—": "em dash", "–": "en dash", "·": "middot", "’": "curly apostrophe",
          "“": "open quote", "”": "close quote", "●": "filled bullet",
          "○": "hollow bullet", "é": "e-acute", "→": "arrow", "×": "times sign",
          "\u00a0": "non-breaking space"}


def _mojibake_map():
    out = {}
    for ch, name in _CHARS.items():
        for enc in ("cp1252", "latin-1"):
            try:
                out[ch.encode("utf-8").decode(enc)] = name
                break
            except UnicodeDecodeError:
                continue
    return out


MOJIBAKE = _mojibake_map()


def check_encoding():
    raw = PAGE.read_bytes()
    problems = []
    try:
        txt = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        return ["the file is not valid UTF-8: %s" % e]
    if b"charset" not in raw[:1024]:
        problems.append('no charset declared in the first 1024 bytes — a browser '
                        'will guess, and guessed wrong before (\u2014 rendered as '
                        '"\u00e2\u20ac\u201d"). dash_head.py must open with '
                        '<meta charset="utf-8">.')
    found = {v: txt.count(k) for k, v in MOJIBAKE.items() if txt.count(k)}
    if found:
        problems.append("double-encoded text baked into the page: %s" % found)
    return problems


# A phone is 390px wide (iPhone 14/15/16); 320px is the narrowest still in use.
# Inside .wrap's 18px padding, a card border and a 13px row padding, a grid row
# has roughly width - 64px to work with. A row of fixed columns can eat all of
# it and leave the flexible column too narrow to read: the five-column calendar
# row left about 68px for the event name before a phone layout was added.
PHONE_W, NARROW_W, MIN_FLEX = 390, 320, 90


def check_phone_widths(css=None):
    """Fixed-width grid rows that leave the flexible column unreadably narrow."""
    import re
    if css is None:
        css = "\n".join((HERE / f).read_text()
                         for f in ("dash_head.py",) if (HERE / f).exists())
    findings = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*grid-template-columns:([^;}]+)[^{}]*)\}", css):
        sel, body, cols = m.group(1).strip().splitlines()[-1].strip(), m.group(2), m.group(3)
        if "px" not in cols or "fr" not in cols:
            continue
        # is this rule inside a media query, and for what width?
        before = css[:m.start()]
        mq = re.findall(r"@media\(max-width:(\d+)px\)", before)
        depth = before.count("@media") - before.count("}\n}")
        fixed = sum(float(x) for x in re.findall(r"(\d+(?:\.\d+)?)px", cols))
        gap = re.search(r"(?:column-)?gap:\s*(?:\d+px\s+)?(\d+(?:\.\d+)?)px", body)
        ncol = len([c for c in cols.split() if c.strip()])
        gaps = (float(gap.group(1)) if gap else 8) * max(0, ncol - 1)
        for w, label in ((PHONE_W, "390px phone"), (NARROW_W, "320px phone")):
            flex = (w - 64) - fixed - gaps
            if flex < MIN_FLEX:
                findings.append((sel, cols.strip(), label, round(flex),
                                 "inside @media max-width:%s" % mq[-1] if mq and depth > 0 else
                                 "UNCONDITIONAL"))
    # only the unconditional ones are real: a rule inside a narrow media query is
    # the fix, not the defect
    return [f for f in findings if f[4] == "UNCONDITIONAL"]


def main():
    if not PAGE.exists():
        print("dashboard.html missing — run build_dashboard.py first")
        return 1
    html = PAGE.read_text()

    phone = check_phone_widths()
    print("PHONE WIDTHS")
    if phone:
        for sel, cols, label, flex, _ in phone:
            print(f"  WARN {sel}: '{cols}' leaves ~{flex}px for the flexible column "
                  f"on a {label}")
        print("  (add a @media(max-width:700px) rule that restacks the row)")
    else:
        print("  no unconditional fixed-column row starves its flexible column "
              "on a 390px or 320px phone.")
    print("")

    enc = check_encoding()
    print("ENCODING")
    if enc:
        for e in enc:
            print("  FAIL: " + e)
    else:
        print("  utf-8 declared early and no double-encoded text. "
              "Em dashes, middots and bullets will render as themselves.")
    print("")

    payload = re.search(r'<script id="payload" type="application/json">(.*?)</script>',
                        html, re.S)
    if not payload:
        print("no payload block in dashboard.html")
        return 1
    code = re.findall(r'<script(?![^>]*application/json)[^>]*>(.*?)</script>', html, re.S)
    if not code:
        print("no code block in dashboard.html")
        return 1
    body = html.split("<script")[0]
    body = re.sub(r"<style.*?</style>", "", body, flags=re.S)
    body = re.sub(r"<link[^>]*>", "", body)

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "payload.json").write_text(payload.group(1))
        (d / "page.js").write_text("\n".join(code))
        (d / "body.html").write_text(body)
        (d / "shim.js").write_text(SHIM.replace("__BASE__", str(d) + "/"))
        node = shutil.which("node")
        cmd = [node, str(d / "shim.js")] if node else \
              ["osascript", "-l", "JavaScript", str(d / "shim.js")]
        r = subprocess.run(cmd, capture_output=True, text=True)

    out = (r.stdout or "") + (r.stderr or "")
    if AS_JSON:
        charts = re.findall(r"^  (sec-[\w-]+): (\d+) cards — (.*)$", out, re.M)
        empty = re.findall(r"^  (sec-[\w-]+ / .*)$", out, re.M)
        print(json.dumps({"ran_clean": "PAGE SCRIPT RAN with no thrown error" in out,
                          "sections": {s: {"cards": int(n), "detail": det}
                                       for s, n, det in charts},
                          "empty": empty}, indent=1))
    else:
        print(out.rstrip())

    threw = "THREW:" in out
    empty = "CHARTS THAT DREW NOTHING" in out
    if enc:
        print("\nFAIL: the page's text encoding is wrong — see ENCODING above.")
    if threw:
        print("\nFAIL: the page script threw. Every chart after the throw never ran.")
    if empty:
        print("\nFAIL: at least one chart drew no data. Its keys are probably not in "
              "the panel — check_panel.py lists keys it can see.")
    if not threw and not empty:
        print("\nOK: the script ran to completion and no chart drew zero series. "
              "Legibility is still unverified — nothing here was rendered and looked at.")
    return 1 if (threw or empty or enc) else 0


if __name__ == "__main__":
    sys.exit(main())
