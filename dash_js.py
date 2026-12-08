JS = r"""
<script id="payload" type="application/json">__DATA__</script>
<script>
(function(){
const P=JSON.parse(document.getElementById('payload').textContent);
const S=P.series, M=P.meta, DATES=P.dates, N=DATES.length;
const NS='http://www.w3.org/2000/svg';
const el=(t,a)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);return e;};
const CC=['#0B5FA5','#C2410C','#6D28D9','#047857','#BE185D','#4D7C0F','#0E7490','#92400E',
          '#1E40AF','#9D174D','#B45309','#155E75','#7E22CE','#166534'];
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
  msg.textContent='SNAPSHOT · data to '+DATES[N-1]+
    (days===0?' · today':' · '+days+' day'+(days===1?'':'s')+' old')+
    ' · rebuilt every 3 hours';
  msg.title='This page is rebuilt from fresh data every 3 hours; this copy was pulled at '+
    P.refreshed+'. Reload the page to see the latest.';
  // The banner already carries the data date, so the stamp beside it repeated
  // itself. Leave the stamp with the one fact the banner does not state.
  const st=document.getElementById('stamp');
  if(st)st.textContent='pulled '+P.refreshed;
})();

const MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function lbl(iso,span){const[y,m,d]=iso.split('-');
  return span<=45 ? (+d)+' '+MON[+m-1] : MON[+m-1]+'-'+y.slice(2);}
function vals(k,raw){const a=S[k];if(!a)return null;const inv=!raw&&M[k]&&M[k].invert;
  return a.map(v=>v==null?null:(inv?1/v:v));}
// decimals chosen from the axis SPAN, not the value: a series living between
// 0.02 and 0.09 was rendering every gridline as "0".
function decs(span){ if(!isFinite(span)||span<=0)return 2;
  const d=Math.ceil(-Math.log10(span/4))+1; return Math.max(0,Math.min(4,d)); }
function fmt(v,u,d){ if(v==null||!isFinite(v))return '–';
  if(u==='$bn'){ return Math.abs(v)>=1000?(v/1000).toFixed(2)+'T':v.toFixed(0)+'bn'; }
  if(d!=null) return v.toFixed(d);
  const a=Math.abs(v);
  if(a>=10000)return v.toLocaleString(undefined,{maximumFractionDigits:0});
  if(a>=1000)return v.toFixed(0);
  if(a>=100)return v.toFixed(1);
  if(a>=1)return v.toFixed(2);
  if(a>=0.01)return v.toFixed(3);
  return v.toFixed(4);}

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

const charts=[]; let DEFAULT_SPAN=365;   // CALENDAR days; 0 = all history
// First row on or after (DATES[end] - days). Rows are weekdays, so counting
// rows made "1Y" show 17 months and "1M" six weeks (fixed 2026-12-08).
function startIdx(days,end){end=end==null?N-1:end; if(!days)return 0;
  const t=new Date(DATES[end]+'T00:00:00Z'); t.setUTCDate(t.getUTCDate()-days);
  const iso=t.toISOString().slice(0,10), i=DATES.findIndex(d=>d>=iso); return i<0?0:i;}
function resetView(st){st.view={a:startIdx(DEFAULT_SPAN),b:N-1};st.yman=null;}

// The SVG node and its handlers are created ONCE. draw() replaces only the
// contents. Rebuilding the node mid-drag destroyed the element holding pointer
// capture, which is what made panning jump erratically.
function makeChart(host,spec){
  const c=document.createElement('div'); c.className='card';
  const h=document.createElement('div'); h.className='chead';
  h.innerHTML='<h3>'+spec.title+'</h3>'+(spec.note?'<p>'+spec.note+'</p>':'');
  c.appendChild(h);
  const body=document.createElement('div'); body.className='cbody';
  const W=560,H=spec.h||210;
  const svg=el('svg',{viewBox:'0 0 '+W+' '+H});
  svg.style.touchAction='pan-y';
  body.appendChild(svg); c.appendChild(body);
  const lg=document.createElement('div'); lg.className='legend'; c.appendChild(lg);
  const sc=document.createElement('div'); sc.className='srcline';
  sc.innerHTML=sourceLine(spec); c.appendChild(sc);
  host.appendChild(c);
  const st={spec,svg,lg,card:c,W,H,off:{},view:null,yman:null,geom:null};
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
    st.geom.sets.filter(s=>s.on).forEach(s=>{const v=s.v[i];
      html+='<div class="r"><span><i style="background:'+s.c+'"></i>'+s.label+'</span><b>'+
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
  let {a,b}=st.view; a=Math.max(0,Math.min(a,N-2)); b=Math.min(N-1,Math.max(b,a+1));
  st.view={a,b};
  const span=b-a+1, dates=DATES.slice(a,b+1);
  while(svg.firstChild)svg.removeChild(svg.firstChild);
  st.lg.innerHTML='';
  const L=58,T=12,B=22;

  let sets=spec.keys.filter(k=>S[k]).map((k,i)=>{
    let v=vals(k,spec.raw).slice(a,b+1);
    if(spec.rebase){const base=v.find(x=>x!=null);if(base)v=v.map(x=>x==null?null:(x/base-1)*100);}
    return {k,v,c:CC[i%CC.length],on:!st.off[k],
            label:(M[k]&&M[k].label)||k,unit:(M[k]&&M[k].unit)||''};
  });
  if(!sets.length){st.geom=null;
    const t=el('text',{x:W/2,y:H/2,'text-anchor':'middle',class:'ax'});
    t.textContent='no data'; svg.appendChild(t); return;}

  const A2=spec.axis2||[];
  const RR=A2.length?52:14;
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
  if(st.yman){lo=st.yman.lo;hi=st.yman.hi;}
  let lo2=0,hi2=1; if(sec.length)[lo2,hi2]=range(sec);

  const X=i=>L+i*(W-L-RR)/Math.max(1,span-1);
  const Y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
  const Y2=v=>T+(hi2-v)/(hi2-lo2)*(H-T-B);
  const d1=decs(hi-lo), d2=decs(hi2-lo2);

  for(let g=0;g<=4;g++){
    const val=lo+(hi-lo)*g/4,y=Y(val);
    svg.appendChild(el('line',{x1:L,y1:y,x2:W-RR,y2:y,class:'gl'}));
    const t=el('text',{x:L-6,y:y+3,'text-anchor':'end',class:'ax'});
    t.textContent=spec.rebase?(val>0?'+':'')+val.toFixed(0)+'%'
                             :fmt(val,spec.unit||(prim[0]&&prim[0].unit),d1);
    svg.appendChild(t);
    if(sec.length){
      const v2=lo2+(hi2-lo2)*g/4;
      const t2=el('text',{x:W-RR+6,y:y+3,'text-anchor':'start',class:'ax'});
      t2.setAttribute('fill','#8B95A3');
      t2.textContent=Math.abs(v2)>=1000?(v2/1000).toFixed(1)+'k':v2.toFixed(d2);
      svg.appendChild(t2);
    }
  }
  if(lo<0&&hi>0)svg.appendChild(el('line',{x1:L,y1:Y(0),x2:W-RR,y2:Y(0),class:'zero'}));
  const step=Math.max(1,Math.ceil(span/6));
  for(let i=0;i<span;i+=step){
    svg.appendChild(el('line',{x1:X(i),y1:T,x2:X(i),y2:H-B,class:'glm'}));
    const t=el('text',{x:X(i),y:H-7,'text-anchor':'middle',class:'ax'});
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
    area(()=>0,i=>base?base.v[i]:null,'#0B5FA5');
    area(i=>base?base.v[i]:null,
         i=>{const x=base&&base.v[i],y=top&&top.v[i];return(x!=null&&y!=null)?x+y:null;},'#C2410C');
  }

  sets.filter(s=>s.on).forEach(s=>{
    if(spec.stack&&spec.stack.includes(s.k))return;
    const YY=A2.includes(s.k)?Y2:Y;
    let d='',pen=false;
    s.v.forEach((x,i)=>{if(x==null||!isFinite(x)){pen=false;return;}
      d+=(pen?'L':'M')+X(i).toFixed(1)+' '+YY(x).toFixed(1)+' ';pen=true;});
    if(d)svg.appendChild(el('path',{d:d,class:'ln',stroke:s.c,
      'stroke-dasharray':(spec.dash||[]).includes(s.k)?'4 3':'',
      'stroke-width':A2.includes(s.k)?1.3:1.7}));
  });

  const cross=el('line',{x1:0,y1:T,x2:0,y2:H-B,class:'cross',opacity:0});
  svg.appendChild(cross);
  st.geom={L,RR,B,span,dates,X,lo,hi,sets,cross};

  sets.forEach(s=>{
    const v=s.v.filter(x=>x!=null&&isFinite(x)), last=v.length?v[v.length-1]:null;
    const btn=document.createElement('button');
    btn.className='lg'; btn.type='button'; btn.setAttribute('aria-pressed',s.on?'true':'false');
    btn.innerHTML='<i style="background:'+s.c+'"></i>'+s.label+
      (A2.includes(s.k)?' <span style="font-size:9px;color:#8B95A3">(right)</span>':'')+
      ' <b>'+(spec.rebase?(last==null?'–':(last>0?'+':'')+last.toFixed(1)+'%'):fmt(last,s.unit))+'</b>';
    btn.addEventListener('click',()=>{st.off[s.k]=!st.off[s.k];draw(st);});
    st.lg.appendChild(btn);
  });
}
"""
