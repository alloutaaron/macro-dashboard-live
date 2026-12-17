JS = r"""
<script id="payload" type="application/json">__DATA__</script>
<script>
(function(){
const P=JSON.parse(document.getElementById('payload').textContent);
const S=P.series, M=P.meta, DATES=P.dates, N=DATES.length;
const NS='http://www.w3.org/2000/svg';
const el=(t,a)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);return e;};
// Ten colours, checked 2026-12-09 for colour-blind separation between neighbours
// in this order and for white text on the value tags (every one >= 4.7:1).
const CC=['#1E5BA1','#B64E10','#007F62','#733F94','#966800','#007BAD','#A13567','#5D7627',
          '#474698','#7F4413'];
const CALBACK=P.cal_back||7;
document.getElementById('stamp').textContent='data to '+DATES[N-1]+' · pulled '+P.refreshed;

// ------------------------------------------------------------- snapshot notice
// This page can only pull new data when it is served by serve.py on this machine.
// Anywhere else — a published artifact, or the file opened directly — the Refresh
// button's POST is blocked by the host's CSP and fails SILENTLY: a sandboxed frame
// also suppresses alert(), so the old code's error dialog was never seen and the
// button looked like it had simply done nothing. So decide up front and say so.
const LIVE=(location.protocol==='http:'||location.protocol==='https:')&&
           /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname);
(function(){
  const rb=document.getElementById('refresh'), msg=document.getElementById('snapmsg');
  if(LIVE||!msg)return;
  rb.style.display='none';
  // Age the snapshot against the reader's clock, in whole days, from the true
  // last data point — not from the publish time, which can be later.
  const last=new Date(DATES[N-1]+'T00:00:00Z');
  const days=Math.max(0,Math.floor((Date.now()-last.getTime())/864e5));
  msg.className='snap'+(days>3?' old':'');
  const MO=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const p=DATES[N-1].split('-');
  msg.textContent='Data to '+(+p[2])+' '+MO[+p[1]-1]+' '+p[0]+(days>3?' · '+days+' days old':'');
  msg.title='This page is rebuilt from fresh data every 3 hours; this copy was pulled at '+
    P.refreshed+'. Reload the page to see the latest.';
  // The banner already carries the data date, so the stamp beside it repeated
  // itself. Leave the stamp with the one fact the banner does not state.
  const st=document.getElementById('stamp');
  let up=P.refreshed;
  try{ up=new Date(P.refreshed_utc).toLocaleString('en-GB',{timeZone:'Asia/Singapore',
         day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',hour12:false})+' SGT'; }catch(e){}
  if(st)st.textContent='updated '+up;
})();

const MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function lbl(iso,span){const[y,m,d]=iso.split('-');
  return span<=45 ? (+d)+' '+MON[+m-1] : MON[+m-1]+'-'+y.slice(2);}
// The period a monthly or weekly release describes. Monthly points sit on the
// first business day of their month; a claims week (ending Saturday) is rolled
// to the Monday after it, so step back two days to name the week.
function per(iso,freq){const t=new Date(iso+'T00:00:00Z');
  if(freq==='W'){t.setUTCDate(t.getUTCDate()-2); return 'w/e '+t.getUTCDate()+' '+MON[t.getUTCMonth()];}
  // a weekly release dated on the day it describes (Freddie Mac's Thursday survey)
  if(freq==='WD') return t.getUTCDate()+' '+MON[t.getUTCMonth()];
  return MON[t.getUTCMonth()]+'-'+String(t.getUTCFullYear()).slice(2);}
function vals(k,raw){const a=S[k];if(!a)return null;const inv=!raw&&M[k]&&M[k].invert;
  return a.map(v=>v==null?null:(inv?1/v:v));}
// decimals chosen from the axis SPAN, not the value: a series living between
// 0.02 and 0.09 was rendering every gridline as "0".
function decs(span){ if(!isFinite(span)||span<=0)return 2;
  const d=Math.ceil(-Math.log10(span/4))+1; return Math.max(0,Math.min(4,d)); }
function fmt(v,u,d){ if(v==null||!isFinite(v))return '–';
  if(u==='$bn'){ return Math.abs(v)>=1000?(v/1000).toFixed(2)+'T':v.toFixed(0)+'bn'; }
  if(u==='k') return (d!=null?v.toFixed(d):v.toFixed(0))+'k';
  if(u==='pp'&&d==null) return v.toFixed(2);
  if(u==='mn') return (d!=null?v.toFixed(d):v.toFixed(2))+'mn';
  // spreads of 100bp and more are quoted in whole basis points ("241", not "241.0")
  if(u==='bp'&&d==null) return v.toFixed(Math.abs(v)>=100?0:1);
  if(d!=null) return v.toFixed(d);
  const a=Math.abs(v);
  if(a>=10000)return v.toLocaleString(undefined,{maximumFractionDigits:0});
  if(a>=1000)return v.toFixed(0);
  if(a>=100)return v.toFixed(1);
  if(a>=1)return v.toFixed(2);
  if(a>=0.01)return v.toFixed(3);
  return v.toFixed(4);}

// Round gridlines: the smallest step of 1, 2, 2.5 or 5 times a power of ten that
// gives at most six lines. The old even quarters of the range printed 3.45 · 3.61 · 3.77 (fixed 2026-12-09).
function niceTicks(lo,hi,n){n=n||6; const span=hi-lo;   // at most n lines, at least 3
  if(!(span>0)||!isFinite(span))return {ticks:[lo],step:1,dec:2};
  const p=Math.pow(10,Math.floor(Math.log10(span/n))), M=[1,2,2.5,5,10];
  let i=M.findIndex(m=>m*p>=span/n); if(i<0)i=M.length-1;
  const make=st=>{const t=[];for(let k=Math.ceil(lo/st-1e-9);k*st<=hi+st*1e-9;k++)t.push(k===0?0:k*st);return t;};
  let ticks=make(M[i]*p);
  // a finer step only if it does not crowd a short plot (2 lines beat 5 overlapping)
  while(ticks.length<3&&i>0){const t2=make(M[i-1]*p); if(t2.length>n+1)break; i--; ticks=t2;}
  const step=M[i]*p;
  const dec=Math.max(0,Math.min(4,-Math.floor(Math.log10(step)+1e-9)+(M[i]===2.5?1:0)));
  return {ticks,step,dec};}

// Change over the range on screen, as a quote strip shows it: yields in basis
// points, positive prices in percent, anything that can cross zero in its own units.
function chg(v,u){ if(v.length<2)return ''; const a=v[0], z=v[v.length-1], d=z-a; let t;
  if(u==='%') t=Math.abs(Math.round(d*100))+'bp';
  else if(u==='bp') t=Math.abs(Math.round(d))+'bp';
  else if(a>0&&Math.min.apply(null,v)>0) t=Math.abs((z/a-1)*100).toFixed(1)+'%';
  else t=fmt(Math.abs(d),u);
  const flat=/^0(\.0+)?(bp|%)?$/.test(t);
  return ' <em class="'+(flat?'':d>0?'up':'dn')+'">'+(flat?'':d>0?'+':'\u2212')+t+'</em>';}

// One colour per instrument across the page where it can be: Brent is the same
// colour on every chart that draws it. Within one chart, never two alike.
const KEYCOL={};
function chartCols(keys){const used={}, out={};
  keys.forEach(k=>{const c=KEYCOL[k]; if(c&&!used[c]){out[k]=c;used[c]=1;}});
  keys.forEach(k=>{if(out[k])return; const c=CC.find(x=>!used[x])||CC[0];
    out[k]=c; used[c]=1; if(!KEYCOL[k])KEYCOL[k]=c;});
  return out;}

// Attribution under every chart. Built from the meta the panel carries, so it
// cannot drift from where the data actually came from. A chart drawing several
// series names each distinct publisher once, in the order they appear.
function sourceLine(spec){
  if(spec.src) return 'Source: '+spec.src;          // charts not backed by M
  const seen=[], out=[];
  (spec.keys||[]).forEach(k=>{
    const m=M[k]; if(!m||!m.source) return;
    if(seen.indexOf(m.source)>=0) return;
    seen.push(m.source);
    out.push(m.source_url ? '<a href="'+m.source_url+'" target="_blank" rel="noopener">'+m.source+'</a>'
                          : m.source);
  });
  if(!out.length) return '';
  // A derived line is only as good as its legs, so say so rather than calling
  // the whole chart "computed here".
  return 'Source: '+out.join(' · ');
}

// Period of the last value of a monthly or weekly line, for its legend entry:
// the month a release describes, never a change over a daily range.
function lastPer(s,dates){let j=s.v.length-1; while(j>=0&&s.v[j]==null)j--; return j<0?'':per(dates[j],s.freq);}

const charts=[]; let DEFAULT_SPAN=365;   // CALENDAR days; 0 = all history
// First row on or after (DATES[end] - days). Rows are weekdays, so counting
// rows made "1Y" show 17 months and "1M" six weeks (fixed 2026-12-08).
function startIdx(days,end){end=end==null?N-1:end; if(!days)return 0;
  const t=new Date(DATES[end]+'T00:00:00Z'); t.setUTCDate(t.getUTCDate()-days);
  const iso=t.toISOString().slice(0,10), i=DATES.findIndex(d=>d>=iso); return i<0?0:i;}
// Monthly charts keep at least spec.minDays in view: a 1M view of a monthly
// series is one point and draws nothing.
function resetView(st){const md=(st.spec&&st.spec.minDays)||0;
  st.view={a:startIdx(DEFAULT_SPAN&&md?Math.max(DEFAULT_SPAN,md):DEFAULT_SPAN),b:N-1};st.yman=null;}

// The SVG node and its handlers are created ONCE. draw() replaces only the
// contents. Rebuilding the node mid-drag destroyed the element holding pointer
// capture, which is what made panning jump erratically.
function makeChart(host,spec){
  const c=document.createElement('div'); c.className='card';
  const h=document.createElement('div'); h.className='chead';
  h.innerHTML='<h3>'+spec.title+'</h3>'+(spec.note?'<p>'+spec.note+'</p>':'');
  c.appendChild(h);
  // the names and latest values sit above the plot, where the eye starts
  const lg=document.createElement('div'); lg.className='legend'; c.appendChild(lg);
  const body=document.createElement('div'); body.className='cbody';
  const W=560,H=spec.h||210;
  const svg=el('svg',{viewBox:'0 0 '+W+' '+H});
  svg.style.touchAction='pan-y';
  body.appendChild(svg); c.appendChild(body);
  const sc=document.createElement('div'); sc.className='srcline';
  sc.innerHTML=sourceLine(spec); c.appendChild(sc);
  host.appendChild(c);
  const st={spec,svg,lg,card:c,W,H,off:{},view:null,yman:null,geom:null,
            cols:Object.assign(chartCols(spec.keys.filter(k=>S[k])),spec.cols||{})};
  resetView(st); attach(st); draw(st); charts.push(st); return st;
}

function attach(st){
  const svg=st.svg, tip=document.getElementById('tip');
  let pan=null, ydrag=null, xdrag=null;
  const px2idx=ev=>{const g=st.geom; if(!g)return 0;
    const bb=svg.getBoundingClientRect();
    const x=(ev.clientX-bb.left)/bb.width*st.W;
    return Math.max(0,Math.min(g.span-1,Math.round((x-g.L)/((st.W-g.L-g.RR)/Math.max(1,g.span-1)))));};

  svg.addEventListener('pointerdown',ev=>{
    const g=st.geom; if(!g)return;
    const bb=svg.getBoundingClientRect();
    const x=(ev.clientX-bb.left)/bb.width*st.W;
    const y=(ev.clientY-bb.top)/bb.height*st.H;
    if(x<g.L){ ydrag={y:ev.clientY,lo:g.lo,hi:g.hi}; }
    else if(y>st.H-g.B){ xdrag={x:ev.clientX,a:st.view.a,b:st.view.b}; }
    else { pan={x:ev.clientX,a:st.view.a,b:st.view.b,w:bb.width};
           svg.style.cursor='grabbing'; tip.style.display='none'; }
    svg.setPointerCapture(ev.pointerId);
  });

  svg.addEventListener('pointermove',ev=>{
    const g=st.geom; if(!g)return;
    if(pan){
      // one screen pixel of drag moves exactly one pixel of data
      const plotPx=pan.w*(st.W-g.L-g.RR)/st.W;
      const perPx=g.span/Math.max(1,plotPx);
      let shift=Math.round((pan.x-ev.clientX)*perPx);
      let a=pan.a+shift, b=pan.b+shift;
      if(a<0){b-=a;a=0;}
      if(b>N-1){a-=(b-(N-1));b=N-1;a=Math.max(0,a);}
      if(a!==st.view.a||b!==st.view.b){st.view={a,b};draw(st);}
      return;
    }
    if(ydrag){
      const f=Math.exp((ev.clientY-ydrag.y)/300);
      const mid=(ydrag.lo+ydrag.hi)/2, half=(ydrag.hi-ydrag.lo)/2*f;
      st.yman={lo:mid-half,hi:mid+half}; draw(st); return;
    }
    if(xdrag){
      // dragging the date axis stretches time, as on a trading terminal
      const f=Math.exp((xdrag.x-ev.clientX)/320);
      const span0=xdrag.b-xdrag.a+1;
      let ns=Math.max(6,Math.min(N,Math.round(span0*f)));
      let b=xdrag.b, a=b-ns+1;
      if(a<0){a=0;}
      st.view={a,b}; draw(st); return;
    }
    // crosshair
    const i=px2idx(ev), dates=st.geom.dates;
    if(!st.geom.sets.length)return;
    st.geom.cross.setAttribute('x1',st.geom.X(i));
    st.geom.cross.setAttribute('x2',st.geom.X(i));
    st.geom.cross.setAttribute('opacity',1);
    let html='<div class="d">'+dates[i]+'</div>';
    st.geom.sets.filter(s=>s.on).forEach(s=>{let v=s.v[i], pd='';
      // a monthly line has a value on one row a month: show the latest release
      // at or before the cursor, and the period it describes
      if(s.sp){let j=i; while(j>=0&&s.v[j]==null)j--; v=j>=0?s.v[j]:null; if(j>=0)pd=' <small>'+per(dates[j],s.freq)+'</small>';}
      html+='<div class="r"><span><i style="background:'+s.c+'"></i>'+s.label+pd+'</span><b>'+
        (st.spec.rebase?(v==null?'–':(v>0?'+':'')+v.toFixed(1)+'%'):fmt(v,s.unit))+'</b></div>';});
    tip.innerHTML=html; tip.style.display='block';
    tip.style.left=Math.min(window.innerWidth-tip.offsetWidth-12,ev.clientX+14)+'px';
    tip.style.top=Math.max(8,Math.min(window.innerHeight-tip.offsetHeight-8,ev.clientY-12))+'px';
  });

  const end=()=>{pan=null;ydrag=null;xdrag=null;svg.style.cursor='';};
  svg.addEventListener('pointerup',end);
  svg.addEventListener('pointercancel',end);
  svg.addEventListener('pointerleave',()=>{
    tip.style.display='none';
    if(st.geom&&st.geom.cross)st.geom.cross.setAttribute('opacity',0);});

  // Zoom needs a modifier. Plain wheel must keep scrolling the page — otherwise
  // reading down a long dashboard silently rescales every chart you pass over.
  svg.addEventListener('wheel',ev=>{
    if(!(ev.shiftKey||ev.ctrlKey||ev.metaKey))return;
    ev.preventDefault();
    const g=st.geom; if(!g)return;
    const i=px2idx(ev), anchor=st.view.a+i;
    const f=ev.deltaY>0?1.08:1/1.08;
    let ns=Math.max(6,Math.min(N,Math.round(g.span*f)));
    const frac=g.span>1?i/(g.span-1):0.5;
    let a=Math.round(anchor-frac*(ns-1)), b=a+ns-1;
    if(a<0){a=0;b=ns-1;}
    if(b>N-1){b=N-1;a=Math.max(0,b-ns+1);}
    st.view={a,b}; draw(st);
  },{passive:false});

  svg.addEventListener('dblclick',()=>{resetView(st);draw(st);});
}

function draw(st){
  const spec=st.spec, svg=st.svg, W=st.W, H=st.H;
  let {a,b}=st.view;
  // Never draw empty years before a chart's data begins (ICE spreads start Dec
  // 2023, XMAG Oct 2024). spec.from starts every line at one key's first point,
  // so a rebased chart compares like with like (Anthropic listed 19 Nov 2026).
  const first=k=>S[k]?S[k].findIndex(x=>x!=null):-1;
  const f0=spec.from?first(spec.from):Math.min.apply(null,spec.keys.map(first).filter(i=>i>=0));
  if(isFinite(f0)&&f0>a)a=f0;
  a=Math.max(0,Math.min(a,N-2)); b=Math.min(N-1,Math.max(b,a+1));
  st.view={a,b};
  const span=b-a+1, dates=DATES.slice(a,b+1);
  while(svg.firstChild)svg.removeChild(svg.firstChild);
  st.lg.innerHTML='';
  // Text scales with the card: a quarter-width card shrinks the 560-unit drawing
  // to ~300px, which left 9.5-unit labels at 5px; a full-width one blew them up.
  // Aim for ~11.5px on screen.
  const pw=(svg.getBoundingClientRect&&svg.getBoundingClientRect().width)||W;
  const fs=Math.min(17,Math.max(8.5,11.5*W/pw))/11;
  svg.style.fontSize=(11*fs).toFixed(1)+'px';
  const L=Math.round(58*fs),T=12,B=Math.round(22*fs);

  let sets=spec.keys.filter(k=>S[k]).map((k,i)=>{
    let v=vals(k,spec.raw).slice(a,b+1);
    if(spec.rebase){const base=v.find(x=>x!=null);if(base)v=v.map(x=>x==null?null:(x/base-1)*100);}
    const m=M[k]||{};
    return {k,v,c:st.cols[k]||CC[i%CC.length],on:!st.off[k],
            label:m.label||k,unit:m.unit||'',sp:!!m.sparse,freq:m.freq||'M',
            // longest gap a line may bridge: a missing release breaks it
            gap:(m.freq||'').charAt(0)==='W'?12:47};
  });
  if(!sets.length){st.geom=null;
    const t=el('text',{x:W/2,y:H/2,'text-anchor':'middle',class:'ax'});
    t.textContent='no data'; svg.appendChild(t); return;}

  const A2=spec.axis2||[];
  const RR=Math.round(56*fs);   // the right gutter carries the latest-value tags (and any right axis)
  const prim=sets.filter(s=>s.on&&!A2.includes(s.k));
  const sec =sets.filter(s=>s.on&& A2.includes(s.k));
  const range=arr=>{let lo=Infinity,hi=-Infinity;
    arr.forEach(s=>s.v.forEach(x=>{if(x!=null&&isFinite(x)){if(x<lo)lo=x;if(x>hi)hi=x;}}));
    if(!isFinite(lo)){lo=0;hi=1;}
    if(hi===lo){const e=Math.abs(lo||1)*.05||.5;hi=lo+e;lo=lo-e;}
    // Padding never pushes data that is all zero-or-above below zero: it drew a
    // "-384bn" gridline under reserves, TGA and ON RRP, none of which can be negative.
    const p=(hi-lo)*.09;return[(lo>=0&&lo-p<0)?0:lo-p,hi+p];};

  let lo,hi;
  if(spec.stack){
    const base=sets.find(s=>s.k===spec.stack[0]), top=sets.find(s=>s.k===spec.stack[1]);
    lo=Infinity;hi=-Infinity;
    for(let i=0;i<span;i++){const x=base&&base.v[i],y=top&&top.v[i];
      if(x!=null){lo=Math.min(lo,Math.min(0,x));hi=Math.max(hi,x+(y||0));}}
    prim.filter(s=>!spec.stack.includes(s.k)).forEach(s=>s.v.forEach(x=>{
      if(x!=null){lo=Math.min(lo,x);hi=Math.max(hi,x);}}));
    if(!isFinite(lo)){lo=0;hi=1;}
    // A stack starts at zero; padding below a non-negative stack drew a
    // "-480bn" gridline under the Fed balance sheet.
    const p=(hi-lo)*.09;lo=lo<0?lo-p:0;hi+=p;
  } else { [lo,hi]=range(prim.length?prim:sets.filter(s=>s.on)); }
  if(spec.bars&&!st.yman){const p=(hi-lo)*.04; if(lo>0)lo=0; if(hi<0)hi=0; if(lo<0)lo-=p;}
  if(st.yman){lo=st.yman.lo;hi=st.yman.hi;}
  let lo2=0,hi2=1; if(sec.length)[lo2,hi2]=range(sec);

  const X=i=>L+i*(W-L-RR)/Math.max(1,span-1);
  const Y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
  const Y2=v=>T+(hi2-v)/(hi2-lo2)*(H-T-B);
  const d1=decs(hi-lo), d2=decs(hi2-lo2);

  const tk=niceTicks(lo,hi,Math.max(3,Math.min(6,Math.floor((H-T-B)/(26.4*fs)))));   // fewer lines on a short plot
  tk.ticks.forEach(val=>{const y=Y(val);
    svg.appendChild(el('line',{x1:L,y1:y,x2:W-RR,y2:y,class:'gl'}));
    const t=el('text',{x:L-6,y:y+3.5*fs,'text-anchor':'end',class:'ax'});
    const u=spec.unit||(prim[0]&&prim[0].unit);
    t.textContent=spec.rebase?(val>0?'+':'')+val.toFixed(tk.dec)+'%'
      :u==='$bn'?(val===0?'0':Math.abs(val)>=1000
          ?(val/1000).toFixed(Math.max(0,-Math.floor(Math.log10(tk.step/1000)+1e-9)))+'T':val.toFixed(0)+'bn')
      :fmt(val,u,tk.dec);
    svg.appendChild(t);});
  if(lo<0&&hi>0)svg.appendChild(el('line',{x1:L,y1:Y(0),x2:W-RR,y2:Y(0),class:'zero'}));
  const step=Math.max(1,Math.ceil(span/6));
  for(let i=0;i<span;i+=step){
    svg.appendChild(el('line',{x1:X(i),y1:T,x2:X(i),y2:H-B,class:'glm'}));
    const t=el('text',{x:X(i),y:H-7*fs,'text-anchor':'middle',class:'ax'});
    t.textContent=lbl(dates[i],span); svg.appendChild(t);
  }
  (spec.refs||[]).forEach(r=>{
    if(r.y==null||r.y<lo||r.y>hi)return;
    svg.appendChild(el('line',{x1:L,y1:Y(r.y),x2:W-RR,y2:Y(r.y),stroke:r.color||'#B3261E',
      'stroke-width':1,'stroke-dasharray':'5 3',opacity:.7}));
    const t=el('text',{x:L+4,y:Y(r.y)-3,class:'ax'});
    t.setAttribute('fill',r.color||'#B3261E'); t.textContent=r.label; svg.appendChild(t);
  });

  if(spec.stack){
    const base=sets.find(s=>s.k===spec.stack[0]), top=sets.find(s=>s.k===spec.stack[1]);
    const area=(gLo,gHi,fill)=>{let up='',dn='',any=false;
      for(let i=0;i<span;i++){const v=gHi(i);if(v==null)continue;
        up+=(any?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1)+' ';any=true;}
      for(let i=span-1;i>=0;i--){const v=gLo(i);if(v==null)continue;
        dn+='L'+X(i).toFixed(1)+' '+Y(v).toFixed(1)+' ';}
      if(any)svg.appendChild(el('path',{d:up+dn+'Z',fill:fill,stroke:'none','fill-opacity':'.5'}));};
    area(()=>0,i=>base?base.v[i]:null,base?base.c:CC[0]);
    area(i=>base?base.v[i]:null,
         i=>{const x=base&&base.v[i],y=top&&top.v[i];return(x!=null&&y!=null)?x+y:null;},top?top.c:CC[1]);
  }

  // One line leads (spec.lead, or the first of up to three) and is drawn on top;
  // with four or more peers none is singled out.
  const lead=spec.lead||(spec.keys.length<=3?spec.keys[0]:null);
  sets.filter(s=>s.on).sort((p,q)=>(p.k===lead)-(q.k===lead)).forEach(s=>{
    if(spec.stack&&spec.stack.includes(s.k))return;
    const YY=A2.includes(s.k)?Y2:Y;
    let d='',pen=false,li=-1; const pts=[];
    const day=i=>Date.parse(dates[i]+'T00:00:00Z')/864e5;
    s.v.forEach((x,i)=>{if(x==null||!isFinite(x)){if(!s.sp)pen=false;return;}
      if(s.sp&&li>=0&&day(i)-day(li)>s.gap)pen=false;
      d+=(pen?'L':'M')+X(i).toFixed(1)+' '+YY(x).toFixed(1)+' ';pen=true;li=i;if(s.sp)pts.push(i);});
    // Monthly change as bars from zero (payrolls): a change, so zero is the baseline.
    if(spec.bars&&s.sp){
      const bw=Math.max(1.2,Math.min(9,(W-L-RR)/Math.max(1,span-1)*21*.62)), y0=YY(Math.max(lo,Math.min(hi,0)));
      pts.forEach(i=>{const y=YY(s.v[i]);
        svg.appendChild(el('rect',{x:(X(i)-bw/2).toFixed(1),y:Math.min(y,y0).toFixed(1),width:bw.toFixed(1),
          height:Math.max(.6,Math.abs(y-y0)).toFixed(1),fill:s.c,class:'bar'}));});
      return;
    }
    // a dot on each release, while there are few enough to see
    if(s.sp&&pts.length<=90)pts.forEach(i=>svg.appendChild(el('circle',{cx:X(i).toFixed(1),
      cy:YY(s.v[i]).toFixed(1),r:(1.9*fs).toFixed(1),fill:s.c,class:'pt'})));
    const w=s.k===lead?2.2:1.5;
    if(d)svg.appendChild(el('path',{d:d,class:'ln',stroke:s.c,
      'stroke-dasharray':(spec.dash||[]).includes(s.k)?'4 3':'',
      style:'stroke-width:'+w+'px'+(lead&&s.k!==lead?';opacity:.85':'')}));
  });

  // Where the first of spec.cross crosses the second (50- over 200-day average):
  // green dot when it moves above (a golden cross), red when below (a death
  // cross). Read from the full series so a cross on the first day in view counts.
  const XC={up:'#137A46',dn:'#B3261E'};
  if(spec.cross&&!st.off[spec.cross[0]]&&!st.off[spec.cross[1]]){
    const f=S[spec.cross[0]], s2=S[spec.cross[1]];
    if(f&&s2){let prev=0;
      for(let i=Math.max(0,a-300);i<=b;i++){const x=f[i],y=s2[i]; if(x==null||y==null)continue;
        const sg=Math.sign(x-y); if(!sg)continue;
        if(prev&&sg!==prev&&i>=a)svg.appendChild(el('circle',{cx:X(i-a).toFixed(1),cy:Y(x).toFixed(1),
          r:(4.6*fs).toFixed(1),fill:sg>0?XC.up:XC.dn,stroke:'#fff','stroke-width':1.5}));
        prev=sg;}}}

  // Latest value of each line in a tag at the right edge, in the line's colour,
  // as on a terminal chart; tags are nudged apart so close values stay legible.
  const TH=14*fs, tags=[];
  sets.filter(s=>s.on&&!(spec.stack&&spec.stack.includes(s.k))).forEach(s=>{
    let j=s.v.length-1; while(j>=0&&(s.v[j]==null||!isFinite(s.v[j])))j--;
    if(j<0)return; const y=(A2.includes(s.k)?Y2:Y)(s.v[j]);
    if(y<T-1||y>H-B+1)return;                       // off-scale after a manual y-stretch
    tags.push({y,c:s.c,t:spec.rebase?(s.v[j]>0?'+':'')+s.v[j].toFixed(1)+'%':fmt(s.v[j],s.unit)});});
  tags.sort((p,q)=>p.y-q.y);
  for(let i=1;i<tags.length;i++)tags[i].y=Math.max(tags[i].y,tags[i-1].y+TH);
  for(let i=tags.length-1;i>=0;i--)
    tags[i].y=Math.min(tags[i].y,i===tags.length-1?H-B:tags[i+1].y-TH);
  if(sec.length){const t2=niceTicks(lo2,hi2);
    t2.ticks.forEach(v2=>{const y=Y2(v2); if(tags.some(g=>Math.abs(g.y-y)<TH))return;
      const t=el('text',{x:W-RR+6,y:y+3.5*fs,'text-anchor':'start',class:'ax'});
      t.textContent=Math.abs(v2)>=1000?(v2/1000).toFixed(1)+'k':v2.toFixed(t2.dec);
      svg.appendChild(t);});}
  tags.forEach(g=>{
    svg.appendChild(el('rect',{x:W-RR+2,y:g.y-TH/2,width:RR-4,height:TH,rx:2,fill:g.c}));
    const t=el('text',{x:W-RR+5*fs,y:g.y+3.6*fs,class:'tag'}); t.textContent=g.t; svg.appendChild(t);});

  const cross=el('line',{x1:0,y1:T,x2:0,y2:H-B,class:'cross',opacity:0});
  svg.appendChild(cross);
  st.geom={L,RR,B,span,dates,X,lo,hi,sets,cross};

  sets.forEach(s=>{
    const v=s.v.filter(x=>x!=null&&isFinite(x)), last=v.length?v[v.length-1]:null;
    const btn=document.createElement('button');
    btn.className='lg'; btn.type='button'; btn.setAttribute('aria-pressed',s.on?'true':'false');
    btn.innerHTML='<i style="background:'+s.c+'"></i>'+s.label+
      (A2.includes(s.k)?' <span style="font-size:10px;color:#8B95A3">(right)</span>':'')+
      ' <b>'+(spec.rebase?(last==null?'–':(last>0?'+':'')+last.toFixed(1)+'%'):fmt(last,s.unit))+'</b>'+
      (spec.rebase?'':s.sp?' <em>'+lastPer(s,dates)+'</em>':chg(v,s.unit));
    btn.title='Latest value and its change over the range shown. Click to hide or show the line.';
    btn.addEventListener('click',()=>{st.off[s.k]=!st.off[s.k];draw(st);});
    st.lg.appendChild(btn);
  });
  if(spec.cross){const k=document.createElement('span'); k.className='lg';
    k.innerHTML='<i style="background:'+XC.up+';border-radius:50%;width:9px;height:9px"></i>Golden cross '+
      '<i style="background:'+XC.dn+';border-radius:50%;width:9px;height:9px;margin-left:8px"></i>Death cross';
    k.title='Where the 50-day average crosses above (golden) or below (death) the 200-day.';
    st.lg.appendChild(k);}
  // spec.corr=[a,b]: correlation of the two lines' levels over the range on
  // screen (days where both have a value), recomputed whenever the range changes.
  if(spec.corr){const A=sets.find(s=>s.k===spec.corr[0]), Bs=sets.find(s=>s.k===spec.corr[1]);
    let n=0,sx=0,sy=0,sxx=0,syy=0,sxy=0;
    if(A&&Bs)A.v.forEach((x,i)=>{const y=Bs.v[i]; if(x==null||y==null||!isFinite(x)||!isFinite(y))return;
      n++;sx+=x;sy+=y;sxx+=x*x;syy+=y*y;sxy+=x*y;});
    const den=Math.sqrt((n*sxx-sx*sx)*(n*syy-sy*sy)), r=n>=20&&den>0?(n*sxy-sx*sy)/den:null;
    const k=document.createElement('span'); k.className='lg';
    k.innerHTML='Correlation over this range <b>'+(r==null?'–':(r>0?'+':'')+r.toFixed(2))+'</b>';
    k.title='How closely the two lines have moved together over the dates shown: +1 in lockstep, 0 unrelated, '+
      '\u22121 opposite. Changes with the range buttons. Two trending lines can score high by coincidence, '+
      'so read it with the picture, not instead of it.';
    st.lg.appendChild(k);}
}
"""
