JS2 = r"""
// ---- CFTC positioning mapped onto the daily index (weekly print, held flat)
(function(){
  const C=P.cftc||{}, idx={}; DATES.forEach((d,i)=>idx[d]=i);
  Object.keys(C).forEach(label=>{
    const pts=C[label]; if(!pts||pts.length<5)return;
    const lev=new Array(N).fill(null), am=new Array(N).fill(null);
    pts.forEach(([d,l,a])=>{
      let i=idx[d];
      if(i==null){for(let k=1;k<=6&&i==null;k++){
        const nd=new Date(d); nd.setDate(nd.getDate()+k);
        i=idx[nd.toISOString().slice(0,10)];}}
      if(i!=null){lev[i]=l;am[i]=a;}});
    let x=null,y=null;
    for(let i=0;i<N;i++){ if(lev[i]!=null)x=lev[i];else lev[i]=x;
                          if(am[i]!=null)y=am[i];else am[i]=y; }
    const key=label==='USD index'?'USD':label;
    S['CFTC-'+key+'-LEV']=lev; S['CFTC-'+key+'-AM']=am;
    const CFTCSRC={source:'CFTC Commitments of Traders',
      source_url:'https://publicreporting.cftc.gov/'};
    M['CFTC-'+key+'-LEV']=Object.assign({group:'Positioning',label:key+' net — leveraged funds',
      unit:'contracts',invert:false,src:'cftc'},CFTCSRC);
    M['CFTC-'+key+'-AM']=Object.assign({group:'Positioning',label:key+' net — asset managers',
      unit:'contracts',invert:false,src:'cftc'},CFTCSRC);
  });
})();

const put=(id,spec)=>{const h=document.getElementById(id); if(h)return makeChart(h,spec);};

// ---------------------------------------------------------------- Fed
put('sec-fed',{title:'The policy corridor',
 note:'SOFR and EFFR inside the corridor: ON RRP award rate at the floor, discount-window / SRF rate at the ceiling, IORB between, target range dashed.',
 keys:['SOFR','EFFR','IORB','RRPONTSYAWARD','DPCREDIT','DFEDTARU','DFEDTARL'],
 dash:['DFEDTARU','DFEDTARL'],unit:'%',h:245});

put('sec-fed',{title:'Is liquidity ample?',
 note:'SOFR minus IORB (left, bp) is the cleanest stress read: IORB is what a bank earns risk-free at the Fed, so SOFR paying above it means cash is scarce enough to bid up repo. Bank reserves as a share of nominal GDP (right) is the stock behind it — reserves were about 7% of GDP when repo broke in September 2019.',
 keys:['SOFR-IORB','RESERVES-GDP'],axis2:['RESERVES-GDP'],unit:'bp',h:245,
 refs:[{y:0,label:'IORB — above this, cash is scarce',color:'#8B95A3'}]});

put('sec-fed',{title:'What drains reserves',
 note:'All three in $bn on one scale now. The ON RRP facility and the Treasury General Account absorb cash that would otherwise sit as bank reserves; reserves falling while these rise is the setup for funding stress.',
 keys:['WRBWFRBL','WTREGEN','RRPONTSYD'],unit:'$bn',h:245});

put('sec-bs',{title:'Fed balance sheet — assets',
 keys:['WSHOTSL','WSHOMCB','WALCL'],stack:['WSHOTSL','WSHOMCB'],unit:'$bn',h:220,
 note:'Treasuries and MBS stacked; the line is total assets, so the gap above the stack is everything else the Fed holds.'});
put('sec-bs',{title:'Fed balance sheet — liabilities',
 keys:['WCICL','WRBWFRBL','WTREGEN'],unit:'$bn',h:220,
 note:'How the assets are funded.'});

// ---------------------------------------------------------------- curve
put('sec-rates',{title:'Treasury curve levels',
 keys:['DGS3MO','DGS2','DGS5','DGS10','DGS30'],unit:'%',h:240,
 note:'2y carries the market’s read on policy; 30y carries the term structure.'});
put('sec-rates',{title:'Curve spreads',
 keys:['T10Y2Y','DGS30-DGS5','DGS10-DGS3MO','FWD10Y10Y'],axis2:['FWD10Y10Y'],unit:'%',h:240,
 note:'2s10s, 5s30s and 3m10y on the left; the 10y10y forward (2×20y − 10y) on the right — the far-forward rate, which strips near-term policy out of the long end.'});
put('sec-rates',{title:'What the 10y is made of',
 keys:['DFII10','T10YIE','DGS10'],stack:['DFII10','T10YIE'],unit:'%',h:240,
 note:'Stacked: real 10y (blue) plus breakeven inflation (orange) sum to the nominal, drawn over the top. A move splits into real rates and inflation expectations. The ACM term premium used to sit here and was removed — it publishes about ten days in arrears, so it drew a flat line beside two live ones.'});
put('sec-rates',{title:'Real yields across the curve',
 keys:['DFII5','DFII10','DFII30'],unit:'%',h:240});

// ---------------------------------------------------------------- FX
put('sec-fx',{title:'Dollar and speculative positioning',
 note:'DXY on the left; CFTC net non-commercial positioning in the dollar index on the right, in contracts — leveraged funds and asset managers, long minus short. Weekly Tuesday snapshot released Friday, so it lags price by up to a week. Crowded longs unwinding often turns the dollar before the macro does.',
 keys:['DX-Y.NYB','CFTC-USD-LEV','CFTC-USD-AM'],axis2:['CFTC-USD-LEV','CFTC-USD-AM'],h:255,unit:'idx'});

// Yahoo ids (see the note on the % bar list). MYR and PHP were absent from this
// row altogether even though the panel carries both.
[['JPY=X','USD/JPY'],['KRW=X','USD/KRW'],['TWD=X','USD/TWD'],['SGD=X','USD/SGD'],
 ['CNY=X','USD/CNY onshore'],['CNH=F','USD/CNH offshore'],['INR=X','USD/INR'],
 ['IDR=X','USD/IDR'],['THB=X','USD/THB'],['MYR=X','USD/MYR'],['PHP=X','USD/PHP']]
 .forEach(([k,t])=>put('sec-fxlevels',{title:t,keys:[k],raw:true,h:155}));

// ---------------------------------------------------------------- crude
put('sec-crude',{title:'Brent and WTI front futures',keys:['BZ=F','CL=F'],unit:'$/bbl',h:225,
 note:'The two liquid benchmarks on one axis. This is what news pages mean by “oil price”.'});
put('sec-crude2',{title:'Time spreads',
 keys:['BRENT-WTI','BRENT-M1M2'],unit:'$/bbl',h:230,
 note:'Brent minus WTI (the transatlantic differential) the spread between the first two Brent contracts still trading (named in the legend) — positive is backwardation, the shape that pays to roll. The two spot-minus-front lines were removed: EIA publishes its physical assessments two to four days late, so a lagged spot against a live future produced a basis that was mostly staleness.'});
put('sec-products',{title:'Product prices',
 keys:['RB=F','HO=F'],unit:'$/gal',h:230,
 note:'RBOB gasoline and heating-oil (ULSD) futures, which are the same-day legs the crack spreads below are built from. The EIA cash assessments that used to be drawn here — NY Harbor and US Gulf — publish two to four days in arrears and were removed. Singapore assessments are Platts and not public.'});
put('sec-products',{title:'Crack spreads',keys:['CRACK-GASO','CRACK-DIST'],unit:'$/bbl',h:230,
 note:'Product converted to a barrel (×42 gal) minus Brent — the refining-margin proxy.'});

// ---------------------------------------------------------------- metals
put('sec-metals-norm',{title:'Base metals',keys:['HG=F','ALI=F','DBB'],rebase:true,h:200,
 note:'Rebased — copper trades in $/lb, aluminium in $/t and DBB is a fund price, so levels cannot share an axis. CME zinc was dropped: it is thinly traded and its settles repeat for days, which drew a staircase rather than a price. LME licenses the liquid zinc and nickel prices, so there is no free substitute.'});
put('sec-metals-norm',{title:'Bulks',keys:['TIO=F','HRC=F'],rebase:true,h:200,
 note:'SGX TSI iron ore 62% Fe and US hot-rolled coil. The DCE contract is not on a free feed; SGX is the cash-settled benchmark from your iron ore note.'});
put('sec-metals-norm',{title:'Precious',keys:['GC=F','SI=F','PL=F','PA=F'],rebase:true,h:200});
[['HG=F','Copper'],['ALI=F','Aluminium'],['DBB','Base metals basket'],['TIO=F','Iron ore 62% Fe'],
 ['HRC=F','HRC steel'],['GC=F','Gold'],['SI=F','Silver'],['NG=F','Natural gas']]
 .forEach(([k,t])=>put('sec-metals-ind',{title:t,keys:[k],h:155}));

// ---------------------------------------------------------------- Asia equities
put('sec-asiaeq',{title:'Asia equities, rebased',
 keys:['^KS11','^TWII','^N225','^STI','^HSI','^NSEI','^JKSE','ASHR'],rebase:true,h:250,
 note:'Relative performance over the visible range.'});
put('sec-asiaeq',{title:'Precious metals and risk assets',
 keys:['GC=F','SI=F','BTC-USD','^GSPC','^VIX'],rebase:true,h:250,
 note:'Rebased, for comparing how each responds to the same event.'});
[['^KS11','KOSPI'],['^TWII','TAIEX'],['^N225','Nikkei 225'],['^STI','Straits Times'],
 ['^HSI','Hang Seng'],['^NSEI','Nifty 50'],['^JKSE','Jakarta Composite'],['ASHR','CSI 300 (ETF)']]
 .forEach(([k,t])=>put('sec-asiaeq-ind',{title:t,keys:[k],h:155}));

// ---------------------------------------------------------------- AI
put('sec-ai',{title:'Is AI paying a premium over the ordinary cycle?',
 keys:['SMH','AIQ','THNQ','QQQ','IWM','XLI'],rebase:true,h:250,
 note:'AI and semi baskets against the Nasdaq, small caps and industrials. Separation upward is the premium widening; convergence is it unwinding.'});
put('sec-ai',{title:'Rotation inside the AI trade',
 keys:['SMH','XSD','IGV','WCLD','SKYY','DTCR','SRVR','GRID'],rebase:true,h:270,
 note:'Each leg as a tradeable ETF rather than a single name. SMH is cap-weighted semis, XSD equal-weight — the gap between them is how concentrated the rally is. Then software, cloud, datacentre infrastructure and REITs, and grid. There is no liquid memory-only ETF; XSD is the closest breadth proxy.'});
put('sec-ai',{title:'The power constraint',
 keys:['XLU','VPU','GRID','NLR','URA','XLE','PAVE'],rebase:true,h:270,
 note:'Utilities and grid electrification are the direct read on datacentre load. Nuclear and uranium are the corner where hyperscaler PPAs concentrated, but XLU and GRID are the broader measure; XLE is fossil energy, a different trade.'});
"""

JS2 += r"""
// ---------------------------------------------------------------- FedWatch
// CME's method: each meeting gets a CONDITIONAL probability of a 25bp move,
// derived from the change in implied rate between consecutive contract months.
// The distribution at a later meeting is the convolution of those conditionals,
// which is why December spreads across four target ranges, not two. An earlier
// version reported only the single-meeting binary and so could never match CME.
const FOMC=[{d:'2026-09-16',m:'U26',n:'Sep 16, 2026'},
            {d:'2026-10-28',m:'V26',n:'Oct 28, 2026'},
            {d:'2026-12-09',m:'Z26',n:'Dec 9, 2026'}];
function lastVal(k){const a=S[k];if(!a)return null;
  for(let i=a.length-1;i>=0;i--)if(a[i]!=null)return a[i];return null;}

function fedwatch(){
  const host=document.getElementById('fwcards'); if(!host)return;
  const strip={}; (P.ffstrip||[]).forEach(x=>strip[x.code]=x);
  const up=lastVal('DFEDTARU'), dn=lastVal('DFEDTARL'), effr=lastVal('EFFR');
  if(up==null||dn==null){host.innerHTML='<p class="empty">Target range unavailable.</p>';return;}
  const r0=(effr!=null?effr:(up+dn)/2);
  // conditional probability of a move at each meeting
  let prev=r0, cond=[];
  FOMC.forEach(mt=>{
    const c=strip[mt.m]; if(!c){cond.push(null);return;}
    const dt=new Date(mt.d+'T00:00:00');
    const days=new Date(dt.getFullYear(),dt.getMonth()+1,0).getDate();
    const dom=dt.getDate(), post=days-dom;
    const exp = post>0 ? (c.implied*days - dom*prev)/post : prev;
    cond.push({mt,c,exp,p:(exp-prev)/0.25});
    prev=exp;
  });
  // convolve the conditionals into a distribution over cumulative 25bp steps
  let dist=new Map([[0,1]]);
  let html='';
  cond.forEach((cd,mi)=>{
    if(!cd)return;
    const pm=Math.max(-1,Math.min(1,cd.p));       // one step per meeting
    const mag=Math.abs(pm), dir=pm>=0?1:-1;
    const nd=new Map();
    dist.forEach((prob,steps)=>{
      nd.set(steps,(nd.get(steps)||0)+prob*(1-mag));
      nd.set(steps+dir,(nd.get(steps+dir)||0)+prob*mag);
    });
    dist=nd;
    const rows=[...dist.entries()].filter(([,p])=>p>0.001).sort((a,b)=>a[0]-b[0]);
    const cells=rows.map(([steps,prob])=>{
      const lo=(dn+steps*0.25)*100, hi=(up+steps*0.25)*100;
      const top=prob===Math.max(...rows.map(r=>r[1]));
      return '<td'+(top?' class="hi"':'')+'>'+lo.toFixed(0)+'–'+hi.toFixed(0)+
             '<br><span style="color:var(--dim)">'+(prob*100).toFixed(1)+'%</span></td>';
    }).join('');
    html+='<tr><td class="lft"><b>'+cd.mt.n+'</b><br><span style="color:var(--faint);'+
      'font-family:IBM Plex Mono,monospace;font-size:10px">ZQ'+cd.mt.m+' @ '+cd.c.price.toFixed(4)+
      ' · implied '+cd.exp.toFixed(3)+'%</span></td>'+cells+'</tr>';
  });
  const maxCols=Math.max(...[...dist.keys()].map(()=>1),4);
  host.innerHTML='<div style="padding:0 13px 10px;overflow-x:auto">'+
    '<table class="cme"><thead><tr><th style="text-align:left">Meeting</th>'+
    '<th colspan="'+Math.max(4,maxCols)+'">Target rate (bps) and probability</th></tr></thead>'+
    '<tbody>'+html+'</tbody></table></div>'+
    '<div class="hint">Current target '+(dn*100).toFixed(0)+'–'+(up*100).toFixed(0)+
    'bp, EFFR '+(effr!=null?effr.toFixed(2):'–')+'%. Derived here from the contract price, not taken '+
    'from CME: expect agreement within a point or two, since CME does not publish the EFFR path it '+
    'assumes for the elapsed part of each month. The contract price is the number to cross-check — '+
    'it should match CME exactly.</div>';

  renderPath(5);
}

// Two strips side by side: what the market prices today, against what it priced
// a day / week / month / quarter ago. The interesting object is the CHANGE in
// the curve, which a single snapshot cannot show.
let pathCmp=5;
function renderPath(days){
  pathCmp=days;
  const path=(P.ffstrip||[]); if(!path.length)return;
  let host=document.getElementById('fwpath');
  if(!host){
    host=document.createElement('div'); host.id='fwpath';
    document.getElementById('fwcards').appendChild(host);
  }
  // for each contract, the implied rate as of N business days back
  const asOf=[];
  path.forEach(x=>{
    const h=x.hist||[];
    const i=Math.max(0,h.length-1-days);
    asOf.push(h.length?h[i]:null);
  });
  const cmpDate=asOf.find(x=>x)?asOf.find(x=>x)[0]:'–';
  const todayV=path.map(x=>x.implied);
  const prevV=asOf.map(x=>x?x[1]:null);
  const all=todayV.concat(prevV.filter(v=>v!=null));
  const min=Math.min(...all)-0.10, max=Math.max(...all)+0.10;
  const H=118;
  let bars='';
  path.forEach((x,i)=>{
    const pv=prevV[i];
    const h1=Math.max(3,(x.implied-min)/(max-min)*H);
    const h2=pv==null?0:Math.max(3,(pv-min)/(max-min)*H);
    const dbp=pv==null?null:(x.implied-pv)*100;
    const col=dbp==null?'var(--dim)':(dbp>0.5?'#B3261E':(dbp<-0.5?'#137A46':'var(--faint)'));
    bars+='<div class="fwb">'+
      '<span class="pv">'+x.implied.toFixed(2)+'</span>'+
      '<span class="dlt" style="color:'+col+'">'+
        (dbp==null?'–':(dbp>0?'+':'')+dbp.toFixed(0)+'bp')+'</span>'+
      '<span class="pair">'+
        (pv==null?'':'<span class="bar prev" style="height:'+h2+'px"></span>')+
        '<span class="bar" style="height:'+h1+'px"></span>'+
      '</span>'+
      '<span class="bl">'+x.month.replace(' 20',"'")+'</span></div>';
  });
  const btns=[[1,'1 day'],[5,'1 week'],[21,'1 month'],[63,'3 months']].map(([d,l])=>
    '<button class="t pcmp" data-d="'+d+'"'+(d===days?' aria-pressed="true"':'')+'>'+l+'</button>').join('');
  host.innerHTML='<div class="chead" style="padding-top:4px;display:flex;gap:10px;flex-wrap:wrap;'+
    'align-items:flex-start"><div style="flex:1 1 300px"><h3>Implied policy path — now vs before</h3>'+
    '<p>The fed funds strip: average EFFR implied by each contract month, which is how a rates desk '+
    'reads priced policy and what OIS is quoted against. Solid is today; the pale bar behind is '+
    '<b>'+cmpDate+'</b>. The basis-point figure is the repricing — red means the market moved hawkish '+
    'on that month, green dovish.</p></div>'+
    '<div style="display:flex;gap:4px;flex-wrap:wrap">'+btns+'</div></div>'+
    '<div class="fwbars">'+bars+'</div>'+
    '<div class="srcline">Source: <a href="https://finance.yahoo.com/quote/ZQ%3DF" target="_blank" '+
    'rel="noopener">Yahoo Finance</a> — CME 30-day fed funds futures (ZQ), implied = 100 minus price</div>';
}
document.addEventListener('click',e=>{
  const b=e.target.closest('.pcmp'); if(b)renderPath(+b.dataset.d);
});
fedwatch();

// ---------------------------------------------------------------- Asia rates (ADB)
(function(){
  const adb=P.adb||{}, host=document.getElementById('sec-asiarates'); if(!host)return;
  Object.keys(adb).forEach(code=>{
    const ind=adb[code], econ=ind.economies, names=Object.keys(econ).sort();
    const card=document.createElement('div'); card.className='card';
    card.innerHTML='<div class="chead"><h3>'+ind.name+(ind.unit?' ('+ind.unit+')':'')+'</h3><p>'+
      (code.indexOf('spread')>-1
        ? 'Ten-year minus two-year benchmark government yield. Positive is a normal curve, negative inverted. This is the Asia curve slope FRED does not carry.'
        : 'Standard deviation of daily 10y yield changes over 21 trading days — how unstable each local curve has been.')+
      '</p></div><div class="cbody"><svg viewBox="0 0 560 250"></svg></div><div class="legend"></div>'+
      '<div class="srcline">Source: <a href="https://asianbondsonline.adb.org/" target="_blank" '+
      'rel="noopener">AsianBondsOnline (Asian Development Bank)</a> — previous trading day\'s last bid</div>';
    host.appendChild(card);
    const svg=card.querySelector('svg'), lgd=card.querySelector('.legend'), off={};
    card._render=function(){
      while(svg.firstChild)svg.removeChild(svg.firstChild); lgd.innerHTML='';
      const W=560,H=250,L=58,R=14,T=12,B=22;
      const cutoff=DATES[Math.max(0,N-DEFAULT_SPAN)];
      const series=names.map((n,i)=>({n,pts:econ[n].filter(p=>p[0]>=cutoff),
                                      c:CC[i%CC.length],on:!off[n]}));
      let lo=Infinity,hi=-Infinity; const all=new Set();
      series.forEach(s=>s.pts.forEach(p=>all.add(p[0])));
      series.filter(s=>s.on).forEach(s=>s.pts.forEach(p=>{
        if(p[1]<lo)lo=p[1]; if(p[1]>hi)hi=p[1];}));
      if(!isFinite(lo)){lo=0;hi=1;}
      if(hi===lo){hi=lo+1;lo=lo-1;}
      const pad=(hi-lo)*.09; lo-=pad; hi+=pad;
      const dts=[...all].sort(), pos={}; dts.forEach((d,i)=>pos[d]=i);
      const X=d=>L+pos[d]*(W-L-R)/Math.max(1,dts.length-1);
      const Y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
      const dd=decs(hi-lo);
      for(let g=0;g<=4;g++){const val=lo+(hi-lo)*g/4,y=Y(val);
        svg.appendChild(el('line',{x1:L,y1:y,x2:W-R,y2:y,class:'gl'}));
        const t=el('text',{x:L-6,y:y+3,'text-anchor':'end',class:'ax'});
        t.textContent=val.toFixed(dd); svg.appendChild(t);}
      if(lo<0&&hi>0)svg.appendChild(el('line',{x1:L,y1:Y(0),x2:W-R,y2:Y(0),class:'zero'}));
      const step=Math.max(1,Math.ceil(dts.length/6));
      for(let i=0;i<dts.length;i+=step){
        const t=el('text',{x:X(dts[i]),y:H-7,'text-anchor':'middle',class:'ax'});
        t.textContent=lbl(dts[i],dts.length); svg.appendChild(t);}
      series.filter(s=>s.on).forEach(s=>{let d='',pen=false;
        s.pts.forEach(p=>{d+=(pen?'L':'M')+X(p[0]).toFixed(1)+' '+Y(p[1]).toFixed(1)+' ';pen=true;});
        if(d)svg.appendChild(el('path',{d:d,class:'ln',stroke:s.c}));});
      series.forEach(s=>{
        const last=s.pts.length?s.pts[s.pts.length-1][1]:null;
        const b=document.createElement('button'); b.className='lg'; b.type='button';
        b.setAttribute('aria-pressed',s.on?'true':'false');
        b.innerHTML='<i style="background:'+s.c+'"></i>'+s.n+' <b>'+
          (last==null?'–':last.toFixed(dd))+'</b>';
        b.addEventListener('click',()=>{off[s.n]=!off[s.n];card._render();});
        lgd.appendChild(b);});
    };
    card._render();
  });
})();

// ---------------------------------------------------------------- FX % bars
(function(){
  const host=document.getElementById('sec-fx'); if(!host)return;
  // Yahoo ids, not FRED's DEX*. FX moved to Yahoo on 2026-09-09 and this list was
  // not updated, so eight of the ten pairs resolved to nothing and were filtered
  // out silently — the card drew IDR and PHP alone, the only two already on Yahoo.
  const FX=[['KRW=X','KRW'],['TWD=X','TWD'],['SGD=X','SGD'],['JPY=X','JPY'],
            ['IDR=X','IDR'],['INR=X','INR'],['THB=X','THB'],['MYR=X','MYR'],
            ['PHP=X','PHP'],['CNY=X','CNY']];
  let fxSpan=DEFAULT_SPAN;
  const card=document.createElement('div'); card.className='card';
  card.innerHTML='<div class="chead"><h3>Asia FX against the dollar</h3><p id="fxbn"></p></div>'+
    '<div class="hbars" id="fxbars"></div>'+
    '<div class="chead" style="padding-top:0;display:flex;gap:5px;flex-wrap:wrap;align-items:center">'+
    '<span class="stamp" style="margin-right:3px">WINDOW</span>'+
    ['1:1D','3:3D','5:5D','30:1M','90:3M','180:6M','365:1Y','1825:5Y','0:ALL'].map(x=>{
      const[d,l]=x.split(':');
      return '<button class="t fxr" data-d="'+d+'">'+l+'</button>';}).join('')+'</div>';
  host.insertBefore(card,host.firstChild);
  window.renderFxBars=function(){
    // a 1D window needs two observations, so step back fxSpan bars and add one
    const a=fxSpan?Math.max(0,N-1-fxSpan):0;
    const rows=FX.map(([k,n])=>{
      const v=vals(k); if(!v)return null;
      const seg=v.slice(a).filter(x=>x!=null);
      if(seg.length<2)return null;
      return {n,pct:(seg[seg.length-1]/seg[0]-1)*100};}).filter(Boolean).sort((x,y)=>y.pct-x.pct);
    const max=Math.max(...rows.map(r=>Math.abs(r.pct)),0.5);
    document.getElementById('fxbn').textContent=
      'Percent change against USD, '+DATES[a]+' to '+DATES[N-1]+
      '. Green gained on the dollar, red lost. Sorted strongest to weakest. The window below is '+
      'independent of the page range.';
    document.getElementById('fxbars').innerHTML=rows.map(r=>{
      const w=Math.abs(r.pct)/max*50, pos=r.pct>=0;
      return '<div class="hb"><span class="nm">'+r.n+'</span><span class="tr"><span class="fill" style="'+
        (pos?'left:50%;':'right:50%;')+'width:'+w+'%;background:'+(pos?'#137A46':'#B3261E')+'"></span>'+
        '</span><span class="vv" style="color:'+(pos?'#137A46':'#B3261E')+'">'+
        (pos?'+':'')+r.pct.toFixed(1)+'%</span></div>';}).join('');
    card.querySelectorAll('.fxr').forEach(b=>
      b.setAttribute('aria-pressed', (+b.dataset.d)===fxSpan?'true':'false'));
  };
  card.addEventListener('click',e=>{
    const b=e.target.closest('.fxr'); if(!b)return;
    fxSpan=+b.dataset.d||0; renderFxBars();});
  renderFxBars();
})();
"""

JS2 += r"""
// ---------------------------------------------------------------- calendar
const CAL=P.calendar||[], EVH=P.evhist||{};
const CNAME={US:'United States',EU:'Euro area',GB:'United Kingdom',JP:'Japan',CN:'China',
  KR:'Korea',SG:'Singapore',IN:'India',ID:'Indonesia',TH:'Thailand',MY:'Malaysia',
  PH:'Philippines',AU:'Australia',NZ:'New Zealand'};
// '__TODAY__' is a pseudo-country: every economy on one day, which is the view
// you want when the question is "what is happening today" rather than "what is
// coming for the US". It leads the row because it is the most common question.
const TODAY_KEY='__TODAY__';
let country=TODAY_KEY, minImp=0;
function calendar(){
  const ctry=document.getElementById('cctry'), list=document.getElementById('evlist'),
        imp=document.getElementById('cimp');
  if(!ctry)return;
  if(!CAL.length){list.innerHTML='<p class="empty">Calendar unavailable at last refresh.</p>';return;}
  const cn=document.getElementById('calnote');
  if(cn&&cn.dataset.srced!=='1'){
    cn.dataset.srced='1';
    cn.innerHTML+=' <span class="srcinline">Source: <a href="https://www.tradingview.com/economic-calendar/" '+
      'target="_blank" rel="noopener">TradingView economic calendar</a>.</span>';
  }
  const countries=[...new Set(CAL.map(e=>e.country))]
    .sort((a,b)=>(CNAME[a]||a).localeCompare(CNAME[b]||b));
  if(country!==TODAY_KEY&&!countries.includes(country))country=countries[0];
  ctry.innerHTML='<button class="t cbt" data-c="'+TODAY_KEY+'"'+
    (country===TODAY_KEY?' aria-pressed="true"':'')+
    ' style="font-weight:600">TODAY · ALL</button>'+
    '<span style="width:7px"></span>'+
    countries.map(c=>'<button class="t cbt" data-c="'+c+'"'+
    (c===country?' aria-pressed="true"':'')+'>'+c+'</button>').join('');
  imp.innerHTML='<span class="stamp" style="margin-right:3px">IMPORTANCE</span>'+
    [[-1,'All'],[0,'Medium+'],[1,'High only']].map(([v,l])=>
      '<button class="t ibt" data-i="'+v+'"'+(v===minImp?' aria-pressed="true"':'')+'>'+l+'</button>').join('');
  // The panel is a snapshot, so "has it printed yet" must be judged against the
  // moment the data was PULLED, not against the reader's clock. Judging it against
  // now would mark every event between the pull and now as released-with-no-value,
  // which is exactly the empty-actual row this is meant to remove.
  // refreshed_utc is absolute; `refreshed` is local wall-clock and must never be
  // parsed as UTC (8 hours out in Singapore, which mis-sorts the boundary rows).
  const asOf=P.refreshed_utc?new Date(P.refreshed_utc):new Date();
  const passes=e=>(e.importance==null||e.importance>=minImp);
  const byTime=(a,b)=>new Date(a.date)-new Date(b.date);
  const dayKey=d=>d.toDateString();
  const todayMode=(country===TODAY_KEY);
  let rows, fellBackTo=null, dayLabel='';
  if(todayMode){
    // "Today" is the READER's day, not the pull's — the question is what is on
    // today's schedule. A weekend or holiday has nothing, which would read as a
    // broken panel, so fall forward to the next day that does have releases and
    // say so rather than showing an empty list.
    const now=new Date();
    let target=dayKey(now);
    rows=CAL.filter(e=>passes(e)&&dayKey(new Date(e.date))===target).sort(byTime);
    if(!rows.length){
      const fut=CAL.filter(e=>passes(e)&&new Date(e.date)>now).sort(byTime);
      if(fut.length){
        target=dayKey(new Date(fut[0].date));
        fellBackTo=new Date(fut[0].date);
        rows=CAL.filter(e=>passes(e)&&dayKey(new Date(e.date))===target).sort(byTime);
      }
    }
    dayLabel=new Date(target).toLocaleDateString(undefined,
      {weekday:'long',day:'numeric',month:'long'});
  }else{
    rows=CAL.filter(e=>e.country===country&&passes(e)).sort(byTime);
  }
  const printed=rows.filter(e=>e.actual!=null).length;
  const ahead=rows.filter(e=>new Date(e.date)>asOf).length;
  const impWord=minImp>=1?'high-importance':(minImp>=0?'medium and high importance':'all');
  document.getElementById('calnote').textContent=todayMode
    ? (rows.length
        ? rows.length+' '+impWord+' releases across '+
          new Set(rows.map(e=>e.country)).size+' economies on '+dayLabel+
          (fellBackTo?' — nothing was scheduled today, so this is the next day with releases. '
                     :'. ')+
          printed+' have printed. Times are your local time; click a row to chart its last 36 prints.'
        : 'No '+impWord+' releases found in the calendar window. Try All importance.')
    : ahead+' upcoming '+(CNAME[country]||country)+' releases over the next 28 days, and '+
      printed+' that printed in the last '+CALBACK+' days with their actuals. '+
      'Click one to chart its last 36 prints — actual against consensus.';
  list.innerHTML='';
  let day='';
  const todayStr=asOf.toDateString();
  rows.forEach(e=>{
    const d=new Date(e.date), ds=d.toDateString();
    if(ds!==day){day=ds;
      const hd=document.createElement('div');
      hd.className='daysep'+(todayMode?' today':(ds===todayStr?' today':(d<asOf?' past':'')));
      hd.textContent=d.toLocaleDateString(undefined,
          {weekday:'short',day:'numeric',month:'short'})+
        (todayMode?'  ·  all economies, your local time'
                  :(ds===todayStr?'  ·  as of this pull':''));
      list.appendChild(hd);}
    const hist=EVH[e.country+'|'+e.title];
    const r=document.createElement('div');
    // An event is "done" when it carries an actual. An event whose time has passed
    // but that has no actual is "wait" — it is awaiting the print, or was not
    // captured, and must not read as a zero.
    const done=e.actual!=null, past=d<=asOf;
    let cls='ev '+(done?'done':(past?'wait':''));
    if(done&&e.forecast!=null)cls+=(e.actual>e.forecast?' beat':(e.actual<e.forecast?' miss':''));
    r.className=cls;
    const impc=e.importance>=1?'High':(e.importance>=0?'Medium':'Low');
    const u=e.unit||'';
    r.innerHTML='<span class="tm">'+d.toLocaleTimeString(undefined,{hour:'2-digit',minute:'2-digit'})+'</span>'+
      '<span class="nm"><i class="imp '+impc+'"></i>'+
        // In the all-economies view the country is the thing that is varying, so
        // it has to be on the row; in a single-country view it would be noise.
        (todayMode?'<span class="ctag" title="'+(CNAME[e.country]||e.country)+'">'+
          e.country+'</span>':'')+
        '<b>'+e.title+'</b>'+
        (hist?' <span style="color:var(--accent);font-size:10px">chart</span>':'')+'</span>'+
      '<span class="av">'+(done?e.actual+u:(past?'awaited':'–'))+'</span>'+
      '<span class="v">'+(e.forecast!=null?e.forecast+u:'–')+'</span>'+
      '<span class="v">'+(e.previous!=null?e.previous+u:'–')+'</span>';
    if(hist)r.addEventListener('click',()=>{
      list.querySelectorAll('.ev').forEach(x=>x.setAttribute('aria-selected','false'));
      r.setAttribute('aria-selected','true'); evchart(e.country,e.title,u);});
    list.appendChild(r);});
  // The list now begins a week in the past, so left alone it opens scrolled to
  // last week. Put the current day at the top of the visible area, with the
  // printed days still reachable by scrolling up.
  const anchor=list.querySelector('.daysep.today')||
    [...list.querySelectorAll('.daysep')].find(x=>!x.classList.contains('past'));
  if(anchor)list.scrollTop=Math.max(0,anchor.offsetTop-list.offsetTop-2);
  // Open on the next thing coming, not on the oldest row now that the list
  // starts a week in the past.
  const first=rows.find(e=>new Date(e.date)>asOf&&EVH[e.country+'|'+e.title])
            ||rows.find(e=>EVH[e.country+'|'+e.title]);
  if(first)evchart(first.country,first.title,first.unit||'');
  else document.getElementById('evchart').innerHTML=
    '<p class="empty">No release in this filter has enough history yet. Try All importance, '+
    'or another country.</p>';
}
document.addEventListener('click',e=>{
  const c=e.target.closest('.cbt'); if(c){country=c.dataset.c;calendar();return;}
  const i=e.target.closest('.ibt'); if(i){minImp=+i.dataset.i;calendar();}
});

function evchart(cty,title,unit){
  const host=document.getElementById('evchart'), h=EVH[cty+'|'+title];
  if(!h){host.innerHTML='<p class="empty">No history for “'+title+'”.</p>';return;}
  const pts=h.pts.slice(-24);
  const W=520,H=270,L=58,R=16,T=34,B=36;
  host.innerHTML='';
  const cap=document.createElement('div');
  cap.style.cssText='padding:10px 13px 0;font-size:12px;color:var(--dim)';
  cap.innerHTML='<b style="color:var(--ink)">'+title+'</b> — '+(CNAME[cty]||cty)+
    ' <span style="color:var(--faint)">(last '+pts.length+' prints'+(unit?', '+unit:'')+')</span>';
  host.appendChild(cap);
  const svg=el('svg',{viewBox:'0 0 '+W+' '+H}); host.appendChild(svg);
  const av=pts.map(p=>p[1]), fv=pts.map(p=>p[2]).filter(x=>x!=null);
  let lo=Math.min(...av,...(fv.length?fv:av)), hi=Math.max(...av,...(fv.length?fv:av));
  // A level series (unemployment ~4.1) must NOT be forced to a zero baseline —
  // that flattens every print into an identical bar and hides the whole story.
  const swing=(hi-lo)/Math.max(1e-9,Math.abs(hi))<0.25;
  if(!swing && lo>0) lo=0;
  if(hi===lo){hi=lo+1;lo=lo-1;}
  const pad=(hi-lo)*.18; lo-=pad; hi+=pad;
  const X=i=>L+i*(W-L-R)/Math.max(1,pts.length-1), Y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
  const dd=decs(hi-lo);
  for(let g=0;g<=4;g++){const val=lo+(hi-lo)*g/4,y=Y(val);
    svg.appendChild(el('line',{x1:L,y1:y,x2:W-R,y2:y,class:'gl'}));
    const t=el('text',{x:L-6,y:y+3,'text-anchor':'end',class:'ax'});
    t.textContent=Math.abs(val)>=10000?(val/1000).toFixed(0)+'k':val.toFixed(dd);
    svg.appendChild(t);}
  if(lo<0&&hi>0)svg.appendChild(el('line',{x1:L,y1:Y(0),x2:W-R,y2:Y(0),class:'zero'}));
  // actual as a line with markers; consensus as hollow dots, so surprises are visible
  let d='';
  pts.forEach((p,i)=>{d+=(i?'L':'M')+X(i).toFixed(1)+' '+Y(p[1]).toFixed(1)+' ';});
  svg.appendChild(el('path',{d:d,class:'ln',stroke:'#0B5FA5'}));
  pts.forEach((p,i)=>{
    if(p[2]!=null){
      svg.appendChild(el('circle',{cx:X(i),cy:Y(p[2]),r:3,fill:'#fff',
        stroke:'#C2410C','stroke-width':1.3}));
      svg.appendChild(el('line',{x1:X(i),y1:Y(p[2]),x2:X(i),y2:Y(p[1]),
        stroke:p[1]>=p[2]?'#137A46':'#B3261E','stroke-width':1,opacity:.55}));
    }
    svg.appendChild(el('circle',{cx:X(i),cy:Y(p[1]),r:2.6,fill:'#0B5FA5'}));});
  const last=pts[pts.length-1];
  svg.appendChild(el('circle',{cx:X(pts.length-1),cy:Y(last[1]),r:4.5,fill:'#0B5FA5'}));
  const st=Math.max(1,Math.ceil(pts.length/6));
  for(let i=0;i<pts.length;i+=st){
    const t=el('text',{x:X(i),y:H-9,'text-anchor':'middle',class:'ax'});
    t.textContent=lbl(pts[i][0],400); svg.appendChild(t);}
  const lg=el('text',{x:L,y:16,class:'ax'}); lg.textContent='● actual   ○ consensus';
  svg.appendChild(lg);
  const t2=el('text',{x:W-R,y:16,'text-anchor':'end',class:'ax'});
  t2.textContent='latest '+last[1].toFixed(dd)+(last[2]!=null?'  (cons '+last[2].toFixed(dd)+')':'');
  svg.appendChild(t2);
}
calendar();

// ---------------------------------------------------------------- Brent curve
(function(){
  const cv=P.brentcurve||[]; if(cv.length<2)return;
  const host=document.getElementById('sec-crude'); if(!host)return;
  const c=document.createElement('div'); c.className='card';
  const min=Math.min(...cv.map(x=>x.price)), max=Math.max(...cv.map(x=>x.price));
  const W=560,H=225,L=58,R=16,T=18,B=28;
  const X=i=>L+i*(W-L-R)/Math.max(1,cv.length-1);
  const lo=min-(max-min)*.22, hi=max+(max-min)*.22, Y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
  let grid='',d='',dots='',labs='';
  for(let g=0;g<=4;g++){const val=lo+(hi-lo)*g/4,y=Y(val);
    grid+='<line x1="'+L+'" y1="'+y+'" x2="'+(W-R)+'" y2="'+y+'" class="gl"/>'+
      '<text x="'+(L-6)+'" y="'+(y+3)+'" text-anchor="end" class="ax">'+val.toFixed(1)+'</text>';}
  cv.forEach((x,i)=>{d+=(i?'L':'M')+X(i)+' '+Y(x.price)+' ';
    dots+='<circle cx="'+X(i)+'" cy="'+Y(x.price)+'" r="3.4" fill="#C2410C"/>';
    labs+='<text x="'+X(i)+'" y="'+(H-9)+'" text-anchor="middle" class="ax">'+
        x.month.replace(' 20',"'")+'</text>'+
      '<text x="'+X(i)+'" y="'+(Y(x.price)-9)+'" text-anchor="middle" class="ax">'+
        x.price.toFixed(1)+'</text>';});
  c.innerHTML='<div class="chead"><h3>Brent futures curve</h3><p>Settlement by contract month, today. '+
    'Downward sloping is backwardation — the shape the roll turns into carry.</p></div>'+
    '<div class="cbody"><svg viewBox="0 0 '+W+' '+H+'">'+grid+
    '<path d="'+d+'" class="ln" stroke="#C2410C"/>'+dots+labs+'</svg></div>'+
    '<div class="srcline">Source: <a href="https://finance.yahoo.com/quote/BZ%3DF" target="_blank" '+
    'rel="noopener">Yahoo Finance</a> — ICE Brent contract months (BZ)</div>';
  host.appendChild(c);
})();

// ---------------------------------------------------------------- chrome
document.getElementById('gaps').innerHTML='<b>Not here, and why.</b> '+
 'Asia 10y yield <i>levels</i> have no free daily source — ADB gives the 2s10s slope and yield '+
 'volatility above, but not the level. Dubai crude and Dated Brent are Platts assessments and not public, '+
 'so Brent–Dubai and Dated–futures differentials cannot be built; Singapore product assessments likewise, '+
 'with US Gulf and NY Harbor standing in. DCE iron ore is not on a free feed, so SGX TSI stands in. '+
 'Bund and JGB dailies are not available either. FX implied volatility (1m ATM) is not free — CBOE '+
 'retired its EuroCurrency Volatility Index in March 2025 and nothing free replaced it. Vietnam is the '+
 'one requested calendar country TradingView does not carry. Offshore CNH is charted as onshore CNY: '+
 'every free CNH quote is spot-only with no history, and the CME CNH future carries 40-day gaps at '+
 'rollover, so a percent change across one would be wrong.';
document.getElementById('foot').textContent=
 'Daily business-day series. Weekly and monthly releases hold flat until the next print rather than '+
 'interpolating. EIA spot assessments are not carried forward at all, so those lines stop where the '+
 'data does rather than pretending to be current.';

document.querySelector('.topbar').addEventListener('click',e=>{
  const b=e.target.closest('button[data-r]'); if(!b)return;
  DEFAULT_SPAN=+b.dataset.r||N;
  document.querySelectorAll('.topbar button[data-r]').forEach(x=>
    x.setAttribute('aria-pressed',x===b?'true':'false'));
  charts.forEach(st=>{resetView(st);draw(st);});
  document.querySelectorAll('#sec-asiarates .card').forEach(c=>{if(c._render)c._render();});
});

const rb=document.getElementById('refresh');
rb.addEventListener('click',async()=>{
  rb.disabled=true; const was=rb.textContent; rb.textContent='Refreshing…';
  try{
    // A full pull takes several minutes. Without saying so, a button that sits
    // there looks broken and gets pressed again.
    rb.textContent='Refreshing… (2-5 min)';
    const r=await fetch('/refresh',{method:'POST',cache:'no-store'});
    if(!r.ok)throw new Error('status '+r.status);
    const upto=(await r.text()).trim();
    rb.textContent='Rebuilt to '+upto+' — reloading';
    // cache-bust: the file is rewritten in place, so a plain reload can be served
    // from cache and look identical to a refresh that did nothing.
    location.replace(location.pathname+'?t='+Date.now());
  }catch(err){
    // Never alert() here: a sandboxed frame suppresses modals, so the failure
    // would be invisible and the button would read as doing nothing at all.
    rb.disabled=false; rb.textContent=was;
    const msg=document.getElementById('snapmsg');
    if(msg){
      msg.className='snap old';
      msg.textContent='Refresh failed ('+(err&&err.message||'blocked')+
        ') · this page is not served by serve.py, so there is nothing to call';
      msg.title='Run  ./run.sh serve.py  and open http://localhost:8765 for a live refresh.';
    }
  }
});
})();
</script>
"""
