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

// ---- SOFR minus IORB through the calendar year, one line per year.
// Its own small renderer: every other chart shares one date axis, and a
// seasonal chart needs months along the bottom instead. IORB before
// 29 Jul 2021 is IOER (same rate, old name); SOFR starts 3 Apr 2018.
// The y axis is set from the 1st-99th percentile of the visible years, so
// the September 2019 repo spike (about +300bp) does not flatten every other
// year into a line at zero; anything off scale is clipped and named.
(function(){
  // SEASONAL CHART (Aaron's design A, chosen 2026-12-08): one line per year of
  // the WEEKLY average of SOFR minus IORB, each year measured against its own
  // median. The level moved between regimes (about +4bp in 2019, -11bp in
  // 2022), so raw lines sit at different heights; against each year's own norm
  // the repeating month-, quarter- and year-end upswings line up.
  const host=document.getElementById('sec-fed'); if(!host)return;
  const so=S['SOFR'], ib=S['IORB'], io=S['IOER']; if(!so||!(ib||io))return;
  const lastReal=(M['SOFR']&&M['SOFR'].last_real)||DATES[N-1];   // never draw a carried-forward tail
  const raw={};
  for(let i=0;i<N&&DATES[i]<=lastReal;i++){
    const s=so[i], r=(ib&&ib[i]!=null)?ib[i]:(io?io[i]:null); if(s==null||r==null)continue;
    const y=+DATES[i].slice(0,4);
    const doy=Math.round((Date.UTC(y,+DATES[i].slice(5,7)-1,+DATES[i].slice(8,10))-Date.UTC(y,0,1))/864e5);
    (raw[y]=raw[y]||[]).push({doy,v:(s-r)*100});
  }
  const years=Object.keys(raw).map(Number).sort((a,b)=>a-b); if(years.length<2)return;
  const cur=years[years.length-1], med={}, wk={};
  years.forEach(y=>{
    const a=raw[y].map(p=>p.v).sort((p,q)=>p-q); med[y]=a[Math.floor(a.length/2)];
    const b={}; raw[y].forEach(p=>{const w=Math.min(51,Math.floor(p.doy/7));(b[w]=b[w]||[]).push(p.v-med[y]);});
    wk[y]=Object.keys(b).map(Number).sort((p,q)=>p-q).map(w=>({w,f:(w*7+3.5)/365,
      v:b[w].reduce((s,x)=>s+x,0)/b[w].length}));
  });
  // older years in light-to-dark blue, the current year in orange on top
  const older=years.filter(y=>y!==cur);
  const mix=(a,b,t)=>'#'+[1,3,5].map(i=>Math.round(parseInt(a.substr(i,2),16)*(1-t)+
    parseInt(b.substr(i,2),16)*t).toString(16).padStart(2,'0')).join('');
  const col=y=>y===cur?'#B64E10':mix('#A9C1DD','#1F4E79',older.length>1?older.indexOf(y)/(older.length-1):1);
  const c=document.createElement('div'); c.className='card';
  c.innerHTML='<div class="chead"><h3>SOFR minus IORB: seasonal chart</h3><p>Weekly average, one line per '+
    'year, each year measured against its own median (in the legend), so years with different levels line '+
    'up. Above zero = funding tighter than usual for that year. '+cur+' in orange. Shaded: quarter-end '+
    'months, when banks shrink balance sheets for reporting dates and repo rates jump. SOFR starts in '+
    'April 2018; before 29 Jul 2021 IORB is IOER, the same rate under its old name. Click a year to hide it.</p></div>';
  const body=document.createElement('div'); body.className='cbody';
  const W=560,H=270,L=40,T=12,B=22,R=12;
  const svg=el('svg',{viewBox:'0 0 '+W+' '+H}); body.appendChild(svg); c.appendChild(body);
  const lg=document.createElement('div'); lg.className='legend'; c.appendChild(lg);
  const sc=document.createElement('div'); sc.className='srcline';
  sc.innerHTML=sourceLine({keys:['SOFR','IORB','IOER']}); c.appendChild(sc);
  host.appendChild(c);
  const tip=document.getElementById('tip'), off={};
  const MSTART=[0,31,59,90,120,151,181,212,243,273,304,334,365];
  let geom=null;
  function draw(){
    while(svg.firstChild)svg.removeChild(svg.firstChild);
    const vis=years.filter(y=>!off[y]);
    // The axis fits this year and last in full; older years only to their
    // 2nd-98th percentile, so 2019's repo spike is marked, not allowed to
    // flatten every other line.
    const core=[], rest=[];
    vis.forEach(y=>wk[y].forEach(p=>(y>=cur-1?core:rest).push(p.v)));
    rest.sort((a,b)=>a-b); const q=p=>rest[Math.min(rest.length-1,Math.floor(p*rest.length))];
    if(rest.length)core.push(q(0.02),q(0.98));
    let lo=Math.min(...core,-5), hi=Math.max(...core,5); const pad=(hi-lo)*.08; lo-=pad; hi+=pad;
    const X=f=>L+f*(W-L-R), Y=v=>T+(hi-Math.max(lo,Math.min(hi,v)))/(hi-lo)*(H-T-B);
    [2,5,8,11].forEach(m=>svg.appendChild(el('rect',{x:X(MSTART[m]/365),y:T,width:X(MSTART[m+1]/365)-X(MSTART[m]/365),
      height:H-T-B,fill:'#EEF0F3'})));
    // gridlines on round numbers (5, 10, 20bp...), not quarters of the span
    const step=[1,2,5,10,20,25,50,100].find(k=>(hi-lo)/k<=6)||100;
    for(let val=Math.ceil(lo/step)*step;val<=hi;val+=step){
      const y=Y(val);
      svg.appendChild(el('line',{x1:L,y1:y,x2:W-R,y2:y,class:'gl'}));
      const t=el('text',{x:L-5,y:y+3,'text-anchor':'end',class:'ax'});
      t.textContent=(val>0?'+':'')+val; svg.appendChild(t);
    }
    for(let m=0;m<12;m++){
      const t=el('text',{x:X((MSTART[m]+MSTART[m+1])/730),y:H-7,'text-anchor':'middle',class:'ax'});
      t.textContent=MON[m]; svg.appendChild(t);
    }
    svg.appendChild(el('line',{x1:L,y1:Y(0),x2:W-R,y2:Y(0),stroke:'#6B6F76','stroke-width':1}));
    const zl=el('text',{x:W-R-4,y:Y(0)-4,'text-anchor':'end',class:'ax'}); zl.textContent="that year's median";
    svg.appendChild(zl);
    const clipped=[];
    vis.slice().sort((a,b)=>(a===cur)-(b===cur)||a-b).forEach(y=>{
      let d='',prev=-9,peak=null;
      wk[y].forEach(p=>{
        d+=(p.w-prev>2?'M':'L')+X(p.f).toFixed(1)+' '+Y(p.v).toFixed(1)+' '; prev=p.w;
        if(p.v>hi||p.v<lo){
          if(peak==null||Math.abs(p.v)>Math.abs(peak.v))peak=p;
          const yy=p.v>hi?T+1:H-B-1, s=p.v>hi?1:-1;     // a small caret where a line leaves the chart
          svg.appendChild(el('path',{d:'M'+(X(p.f)-4)+' '+(yy+6*s)+'L'+X(p.f)+' '+yy+'L'+(X(p.f)+4)+' '+(yy+6*s)+'Z',
            fill:col(y)}));
        }
      });
      if(peak)clipped.push(y+' '+(peak.v>0?'+':'')+peak.v.toFixed(0)+'bp ('+MON[MSTART.findIndex(s=>s>peak.w*7)-1]+')');
      // inline style: the page's .ln rule (1.7px) would override an attribute
      svg.appendChild(el('path',{d,class:'ln',stroke:col(y),
        style:'stroke-width:'+(y===cur?2.8:y===cur-1?1.6:1.1)+'px;opacity:'+(y>=cur-1?1:.8)}));
    });
    const cross=el('line',{x1:0,y1:T,x2:0,y2:H-B,class:'cross',opacity:0}); svg.appendChild(cross);
    geom={X,cross,vis};
    lg.innerHTML='';
    years.forEach(y=>{
      const b=document.createElement('button'); b.className='lg'; b.type='button';
      b.setAttribute('aria-pressed',off[y]?'false':'true');
      b.innerHTML='<i style="background:'+col(y)+'"></i>'+(y===cur?'<b>'+y+'</b>':y)+
        ' <span style="color:var(--faint)">median '+(med[y]>0?'+':'')+med[y].toFixed(0)+'</span>';
      b.addEventListener('click',()=>{off[y]=!off[y];draw();}); lg.appendChild(b);
    });
    if(clipped.length){
      const s=document.createElement('span'); s.className='lg'; s.style.cursor='default';
      s.style.color='#B3261E'; s.textContent='off scale (weekly average): '+clipped.join(', ');
      lg.appendChild(s);
    }
  }
  svg.addEventListener('pointermove',ev=>{
    if(!geom)return;
    const bb=svg.getBoundingClientRect();
    const f=Math.max(0,Math.min(1,((ev.clientX-bb.left)/bb.width*W-L)/(W-L-R)));
    const w=Math.max(0,Math.min(51,Math.floor(f*365/7)));
    geom.cross.setAttribute('x1',geom.X((w*7+3.5)/365)); geom.cross.setAttribute('x2',geom.X((w*7+3.5)/365));
    geom.cross.setAttribute('opacity',1);
    const day=w*7, m=MSTART.findIndex(s=>s>day)-1;
    let html='<div class="d">Week from '+(day-MSTART[m]+1)+' '+MON[m]+', against each year\'s median</div>';
    geom.vis.slice().reverse().forEach(y=>{
      const p=wk[y].find(p=>p.w===w);
      html+='<div class="r"><span><i style="background:'+col(y)+'"></i>'+y+'</span><b>'+
        (p?(p.v>0?'+':'')+p.v.toFixed(1)+'bp':'–')+'</b></div>';
    });
    tip.innerHTML=html; tip.style.display='block';
    tip.style.left=Math.min(window.innerWidth-tip.offsetWidth-12,ev.clientX+14)+'px';
    tip.style.top=Math.max(8,Math.min(window.innerHeight-tip.offsetHeight-8,ev.clientY-12))+'px';
  });
  svg.addEventListener('pointerleave',()=>{tip.style.display='none';
    if(geom)geom.cross.setAttribute('opacity',0);});
  draw();
})();

put('sec-bs',{title:'Fed balance sheet — assets',
 keys:['WSHOTSL','WSHOMCB','WALCL'],stack:['WSHOTSL','WSHOMCB'],unit:'$bn',h:220,
 note:'Treasuries and MBS stacked; the line is total assets, so the gap above the stack is everything else the Fed holds.'});
put('sec-bs',{title:'Fed balance sheet — liabilities',
 keys:['WCICL','WRBWFRBL','WTREGEN'],unit:'$bn',h:220,
 note:'How the assets are funded.'});

// ------------------------------------------------------ inflation and jobs
// Monthly and weekly releases (macro.py): one point per release, joined, with a
// gap where a release is missing. Sources come from the meta, as everywhere.
put('sec-infl',{title:'CPI',keys:['CPI_YY','CORECPI_YY','SUPERCPI_YY'],unit:'%',minDays:1826,h:230,
 note:'Core leaves out food and energy. Supercore is core services less rent and owners’ equivalent rent, which BLS does not publish: it is built here from the components with BLS’s own weights, and matches published monthly figures (Oct 2026 0.40%, Nov 0.45%). No October 2025 CPI was published (government shutdown), so October 2025 and October 2026 have no year-on-year figure.'});
put('sec-infl',{title:'PCE — the Fed’s target measure',keys:['PCE_YY','COREPCE_YY','SUPERPCE_YY'],unit:'%',minDays:1826,h:230,
 refs:[{y:2,label:'2% target'}],
 note:'Supercore PCE is services excluding energy and housing, as published by BEA. PCE arrives about two weeks after CPI and weights items by what is spent on them, including what employers and government pay for healthcare.'});
put('sec-infl',{title:'Producer prices (PPI)',keys:['PPI_YY','COREPPI_YY','COREPPIX_YY'],unit:'%',minDays:1826,h:230,
 note:'Final demand: prices received by US producers. The core that also leaves out trade services is the one usually quoted, because trade services are retailers’ and wholesalers’ margins, which swing with their markups rather than with costs.'});
put('sec-infl',{title:'Underlying trend',keys:['MEDCPI','TRIMPCE','STICKYCPI'],unit:'%',minDays:1826,h:230,
 note:'Three ways to see past outliers. Median CPI (Cleveland Fed): the price change of the middle item. Trimmed-mean PCE (Dallas Fed): drops the biggest risers and fallers each month. Sticky CPI (Atlanta Fed): only items whose prices change rarely, such as rents and insurance, so it shows where inflation is settling.'});
put('sec-infl',{title:'How broad is inflation? (Warsh’s measure)',keys:['BREADTH12','BREADTH6'],unit:'%',minDays:1826,h:230,
 refs:[{y:32,label:'2000–19 average'}],
 note:'Share of the detailed PCE items whose prices rose more than 3%, over 12 months and over 6 months annualized. Chair Warsh cites it: 54% in August 2026, 32% in the two decades before the pandemic, about 77% at the peak. His item list is not published; this counts each bottom-level line of BEA table 2.4.4U equally (about 220 items), which gives the same 32% for 2000–19 and 51% for October 2026 against his 52%.'});
put('sec-infl',{title:'Wages and expected inflation',keys:['AHE_YY','WAGETRACK','EXPINF1Y'],unit:'%',minDays:1826,h:230,
 note:'Average hourly earnings, all private workers: it moves when the mix of who is employed changes. The Atlanta Fed tracker follows the same people’s pay (median, 3-month average), so it is steadier. Expected inflation over the next year is the Cleveland Fed’s model estimate.'});
put('sec-jobs',{title:'Jobless claims (weekly)',keys:['IC4WSA_K','ICSA_K','CCSA_MN'],axis2:['CCSA_MN'],dash:['ICSA_K'],
 lead:'IC4WSA_K',minDays:730,h:230,
 note:'Initial claims are new filings for unemployment benefit, the most timely read on layoffs (dashed: the raw weekly figure; solid: its 4-week average). Continuing claims, right axis in millions, count people still claiming: rising means the laid-off are taking longer to find work.'});
put('sec-jobs',{title:'Nonfarm payrolls, change on the month',keys:['NFP_CHG'],bars:true,unit:'k',minDays:1826,h:230,
 note:'Jobs added or lost each month, in thousands, from the BLS survey of employers. Each month is revised twice after it is first published. With All history selected, 2020 dwarfs everything else.'});
put('sec-jobs',{title:'Unemployment',keys:['UNRATE_M','U6_M'],axis2:['U6_M'],unit:'%',minDays:1826,h:230,
 note:'U-3 is the headline rate. U-6, right axis, adds people working part-time who want full-time work and people who want a job but have stopped looking. No October 2025 figure was published (government shutdown).'});
put('sec-jobs',{title:'Employed share of 25–54-year-olds',keys:['EPOP2554'],unit:'%',minDays:1826,h:230,
 note:'Prime-age employment-to-population ratio. Unlike the unemployment rate it is not flattered by people giving up looking, and an ageing population does not drag it down.'});
put('sec-jobs',{title:'Job openings, quits and hires (JOLTS)',keys:['JOLTS_OPEN','JOLTS_HIRE','JOLTS_QUIT'],unit:'%',minDays:1826,h:230,
 note:'All three as rates: openings as a % of jobs plus openings, hires and quits as a % of employment. Quits tend to lead wage growth, because people quit when they are confident of a better job. Published about five weeks after the month.'});
put('sec-jobs',{title:'Sahm rule recession indicator',keys:['SAHM'],unit:'pp',minDays:1826,h:230,
 refs:[{y:0.5,label:'0.50 trigger'}],
 note:'The 3-month average unemployment rate minus its lowest 3-month average of the past year, in percentage points. A reading of 0.5 or more has come near the start of past US recessions; it is a rule of thumb, not a forecast.'});

// ---------------------------------------------------------------- curve
put('sec-rates',{title:'Treasury curve levels',
 keys:['DGS3MO','DGS2','DGS5','DGS10','DGS30'],lead:'DGS10',unit:'%',h:240,
 note:'2y carries the market’s read on policy; 30y carries the term structure.'});
put('sec-rates',{title:'Curve spreads',
 keys:['T10Y2Y','DGS30-DGS5','FWD10Y10Y'],axis2:['FWD10Y10Y'],unit:'%',h:240,
 note:'2s10s and 5s30s, the two most-traded curve trades, on the left; the 10y10y forward (2×20y − 10y) on the right — the far-forward rate, which strips near-term policy out of the long end.'});
put('sec-rates',{title:'Forward rates',
 keys:['FWD1Y1Y','FWD2Y1Y','FWD5Y5Y','FWD10Y10Y','FWD20Y10Y','EFFR'],dash:['EFFR'],unit:'%',h:240,
 note:'The rate the Treasury curve implies for a future period: 1y1y is the 1-year rate one year from now; 5y5y the 5-year rate five years from now. The front forwards against fed funds (EFFR, dashed) show the policy path priced; 5y5y and beyond read as the long-run neutral rate plus term premium. Computed from Treasury par yields, within a few bp of the zero-coupon method. The traded benchmarks are SOFR swap forwards, whose prices are not free.'});
put('sec-rates',{title:'Curve butterflies',
 keys:['FLY-2-5-10','FLY-2-10-30','FLY-5-10-30'],unit:'bp',h:240,
 note:'2 × belly minus both wings, in bp. Above zero the belly yields more than the wings (belly cheap); a rising fly is the belly cheapening. A fly isolates curvature: it moves when the middle of the curve does something the ends do not.'});
put('sec-rates',{title:'What the 10y is made of',
 keys:['DFII10','T10YIE','DGS10'],stack:['DFII10','T10YIE'],lead:'DGS10',unit:'%',h:240,
 note:'Stacked: real 10y (blue) plus breakeven inflation (orange) sum to the nominal, drawn over the top. A move splits into real rates and inflation expectations. The ACM term premium used to sit here and was removed — it publishes about ten days in arrears, so it drew a flat line beside two live ones.'});
put('sec-rates',{title:'Real yields across the curve',
 keys:['DFII5','DFII10','DFII30'],lead:'DFII10',unit:'%',h:240});

// ---- The Treasury curve as a shape: yield against maturity, today against a
// week, a month and a year ago. Its own small renderer, because the x axis is
// maturity, not date. Maturities are spaced by log of years so the short end
// is not crushed into the left edge.
(function(){
  const host=document.getElementById('sec-rates'); if(!host)return;
  const TEN=[['DGS1MO','1m',1/12],['DGS3MO','3m',.25],['DGS6MO','6m',.5],['DGS1','1y',1],
             ['DGS2','2y',2],['DGS3','3y',3],['DGS5','5y',5],['DGS7','7y',7],['DGS10','10y',10],
             ['DGS20','20y',20],['DGS30','30y',30]].filter(t=>S[t[0]]);
  if(TEN.length<5)return;
  // Anchor on the last day the yields were actually PUBLISHED, not the last
  // row of the panel: the panel carries yields forward over gaps, and a curve
  // labelled with today's date but drawn from Thursday's prints reads as live.
  const real=TEN.map(t=>M[t[0]]&&M[t[0]].last_real).filter(Boolean).sort();
  const lastPub=real.length?real[real.length-1]:DATES[N-1];
  let i0=N-1; while(i0>0&&DATES[i0]>lastPub)i0--;
  const back=days=>{const t=new Date(DATES[i0]+'T00:00:00Z');t.setUTCDate(t.getUTCDate()-days);
    const iso=t.toISOString().slice(0,10);let i=i0;while(i>0&&DATES[i]>iso)i--;return i;};
  const snaps=[['latest',i0,'#B3261E',2.2],['1 week ago',back(7),'#1E5BA1',1.4],
               ['1 month ago',back(30),'#047857',1.4],['1 year ago',back(365),'#8B95A3',1.4]];
  const off={};
  const c=document.createElement('div'); c.className='card';
  c.innerHTML='<div class="chead"><h3>The Treasury curve: today against before</h3><p>Yield by '+
    'maturity, 1 month to 30 years, on '+DATES[i0]+' and a week, a month and a year earlier. A '+
    'parallel move is a level change; a twist is the curve steepening or flattening. Maturities are '+
    'spaced on a log scale so the bills stay readable. Click a date to hide it.</p></div>';
  const body=document.createElement('div'); body.className='cbody';
  const W=560,H=240,L=58,T=12,B=22,R=14;
  const svg=el('svg',{viewBox:'0 0 '+W+' '+H}); body.appendChild(svg); c.appendChild(body);
  const lg=document.createElement('div'); lg.className='legend'; c.appendChild(lg);
  const sc=document.createElement('div'); sc.className='srcline';
  sc.innerHTML=sourceLine({keys:TEN.map(t=>t[0])}); c.appendChild(sc);
  host.appendChild(c);
  const lx=Math.log(TEN[0][2]), hx=Math.log(TEN[TEN.length-1][2]);
  const X=y=>L+(Math.log(y)-lx)/(hx-lx)*(W-L-R);
  function draw(){
    while(svg.firstChild)svg.removeChild(svg.firstChild);
    const pts=snaps.map(s=>({s,v:TEN.map(t=>S[t[0]][s[1]])}));
    const all=[]; pts.filter(p=>!off[p.s[0]]).forEach(p=>p.v.forEach(v=>{if(v!=null)all.push(v);}));
    let lo=Math.min(...all), hi=Math.max(...all); if(!isFinite(lo)){lo=0;hi=1;}
    const pad=(hi-lo)*.09||.1; lo-=pad; hi+=pad;
    const Y=v=>T+(hi-v)/(hi-lo)*(H-T-B), d1=decs(hi-lo);
    const nt=niceTicks(lo,hi); for(const val of nt.ticks){const y=Y(val);
      svg.appendChild(el('line',{x1:L,y1:y,x2:W-R,y2:y,class:'gl'}));
      const t=el('text',{x:L-6,y:y+3,'text-anchor':'end',class:'ax'}); t.textContent=val.toFixed(nt.dec);
      svg.appendChild(t);}
    TEN.forEach(t=>{const x=X(t[2]);
      svg.appendChild(el('line',{x1:x,y1:T,x2:x,y2:H-B,class:'glm'}));
      const tx=el('text',{x,y:H-7,'text-anchor':'middle',class:'ax'}); tx.textContent=t[1];
      svg.appendChild(tx);});
    pts.slice().reverse().forEach(p=>{ if(off[p.s[0]])return;
      let d='',pen=false;
      p.v.forEach((v,j)=>{if(v==null){pen=false;return;}
        d+=(pen?'L':'M')+X(TEN[j][2]).toFixed(1)+' '+Y(v).toFixed(1)+' ';pen=true;
        svg.appendChild(el('circle',{cx:X(TEN[j][2]),cy:Y(v),r:p.s[0]==='latest'?2.4:1.6,fill:p.s[2]}));});
      svg.appendChild(el('path',{d,class:'ln',stroke:p.s[2],'stroke-width':p.s[3]}));});
    lg.innerHTML='';
    pts.forEach(p=>{const b=document.createElement('button'); b.className='lg'; b.type='button';
      b.setAttribute('aria-pressed',off[p.s[0]]?'false':'true');
      const v10=p.v[TEN.findIndex(t=>t[0]==='DGS10')];
      b.innerHTML='<i style="background:'+p.s[2]+'"></i>'+p.s[0]+' ('+DATES[p.s[1]]+') <b>10y '+
        (v10==null?'–':v10.toFixed(2))+'</b>';
      b.addEventListener('click',()=>{off[p.s[0]]=!off[p.s[0]];draw();}); lg.appendChild(b);});
  }
  draw();
})();

// ---------------------------------------------------------------- FX
put('sec-fx',{title:'Dollar and speculative positioning',
 note:'DXY on the left; CFTC net non-commercial positioning in the dollar index on the right, in contracts — leveraged funds and asset managers, long minus short. Weekly Tuesday snapshot released Friday, so it lags price by up to a week. Crowded longs unwinding often turns the dollar before the macro does.',
 keys:['DX-Y.NYB','CFTC-USD-LEV','CFTC-USD-AM'],axis2:['CFTC-USD-LEV','CFTC-USD-AM'],h:255,unit:'idx'});
put('sec-fx',{title:'Precious metals',keys:['GC=F','SI=F','PL=F','PA=F'],rebase:true,h:255,
 note:'Rebased over the visible range. Gold in particular trades like a currency — the one with no central bank — so it sits here beside the dollar rather than with industrial metals.'});

// ECB reference rates (series.py), one fixing a day at ~14:10 CET; CNH is the
// CME future, the one non-ECB line. AUD is drawn as the market quotes it,
// AUD/USD (dollars per AUD), so raw:false inverts the stored AUD per USD.
[['JPY-ECB','USD/JPY'],['KRW-ECB','USD/KRW'],['SGD-ECB','USD/SGD'],['AUD-ECB','AUD/USD',false],
 ['CNY-ECB','USD/CNY onshore'],['CNH=F','USD/CNH offshore (CME future)'],['HKD-ECB','USD/HKD (7.75–7.85 band)'],
 ['INR-ECB','USD/INR'],['IDR-ECB','USD/IDR'],['THB-ECB','USD/THB'],['MYR-ECB','USD/MYR'],
 ['PHP-ECB','USD/PHP']]
 .forEach(([k,t,raw])=>put('sec-fxlevels',{title:t,keys:[k],raw:raw!==false,h:155}));

// Currencies against 2-year rate differentials, the way Robin Brooks draws
// them: the gap on the left, the currency on the right, both signed so the
// lines should move together. Two axes because one is basis points and the
// other a price.
const FXR='The 2-year yield is the market’s view of where the central bank takes rates over the next two years, which is the part of the rate outlook a currency trades on. When the line and the currency part ways, either the gap is about to matter or something else (risk, fiscal, intervention) is driving the currency. ';
const FXSRC=' Yields are next-day from each issuer; the currency is the ECB’s 14:10 Frankfurt fixing.';
put('sec-fxrates',{title:'EUR/USD and the Germany–US 2-year gap',keys:['DE2Y-DGS2','EUR-ECB'],corr:['DE2Y-DGS2','EUR-ECB'],
 axis2:['EUR-ECB'],raw:false,unit:'bp',h:245,
 note:FXR+'German 2-year Bund (the euro area’s benchmark) minus the US 2-year Treasury, in basis points (left); EUR/USD, dollars per euro (right). A less negative gap should lift EUR/USD.'+FXSRC});
put('sec-fxrates',{title:'GBP/USD and the UK–US 2-year gap',keys:['GB2Y-DGS2','GBP-ECB'],corr:['GB2Y-DGS2','GBP-ECB'],
 axis2:['GBP-ECB'],raw:false,unit:'bp',h:245,
 note:FXR+'UK 2-year gilt (Bank of England fitted curve) minus the US 2-year Treasury, in basis points (left); GBP/USD, dollars per pound (right). The BoE curve is published a day or two after the date it describes.'+FXSRC});
put('sec-fxrates',{title:'USD/JPY and the US–Japan 2-year gap',keys:['DGS2-JGB2Y','JPY-ECB'],corr:['DGS2-JGB2Y','JPY-ECB'],
 axis2:['JPY-ECB'],raw:true,unit:'bp',h:245,
 note:FXR+'US 2-year Treasury minus the 2-year JGB, in basis points (left); USD/JPY, yen per dollar (right). Signed the other way from the two charts beside it because the market quotes the yen per dollar: a wider gap should lift USD/JPY, a weaker yen.'+FXSRC});

// Government debt, % of GDP, IMF World Economic Outlook. Annual, so it does
// not ride on the daily panel: P.debt holds it. Years after each country's
// latest actual are IMF estimates and projections, drawn dashed.
(function(){
  const host=document.getElementById('sec-debt'); const D=P.debt;
  if(!host||!D||!D.countries)return;
  const names=Object.keys(D.countries); if(!names.length)return;
  const HIDE={'Spain':1,'Greece':1};          // on the legend, off by default: 10 lines is too many
  const off={}; names.forEach(n=>{if(HIDE[n])off[n]=true;});
  const col={}; names.forEach((n,i)=>col[n]=CC[i%CC.length]);
  col['China']='#2B2F36';                     // CC's last colour is a brown too close to Japan's and Germany's
  let y0=Infinity,y1=-Infinity;
  names.forEach(n=>D.countries[n].values.forEach(p=>{y0=Math.min(y0,p[0]);y1=Math.max(y1,p[0]);}));
  const acts=names.map(n=>D.countries[n].actual_to).filter(Boolean);
  const proj=acts.length?Math.max.apply(null,acts):null;
  const c=document.createElement('div'); c.className='card';
  c.innerHTML='<div class="chead"><h3>Government debt, % of GDP</h3><p>General government gross debt '+
    '(central, state and local government and social security together), one IMF definition for every '+
    'economy, '+y0+' to '+y1+'. Solid is reported; dashed is the IMF’s estimate or projection, from the '+
    'year after each country’s latest reported figure. Annual, revised in each April and October '+
    'edition'+(D.edition?' (this is '+D.edition+')':'')+'. Germany stands in for the euro’s core, Italy, '+
    'France, Spain and Greece for its periphery; click a name to show or hide it.</p></div>';
  const body=document.createElement('div'); body.className='cbody';
  const W=900,H=300,L=48,T=12,B=24,R=16;
  const svg=el('svg',{viewBox:'0 0 '+W+' '+H}); body.appendChild(svg); c.appendChild(body);
  const lg=document.createElement('div'); lg.className='legend'; c.appendChild(lg);
  const sc=document.createElement('div'); sc.className='srcline';
  sc.innerHTML='Source: <a href="https://www.imf.org/en/Publications/WEO" target="_blank" rel="noopener">IMF World Economic Outlook</a>';
  c.appendChild(sc); host.appendChild(c);
  const X=y=>L+(y-y0)/Math.max(1,y1-y0)*(W-L-R);
  function draw(){
    while(svg.firstChild)svg.removeChild(svg.firstChild);
    const on=names.filter(n=>!off[n]);
    let lo=Infinity,hi=-Infinity;
    on.forEach(n=>D.countries[n].values.forEach(p=>{lo=Math.min(lo,p[1]);hi=Math.max(hi,p[1]);}));
    if(!isFinite(lo)){lo=0;hi=100;}
    const pad=(hi-lo)*.06||5; lo=Math.max(0,lo-pad); hi+=pad;
    const Y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
    const nt=niceTicks(lo,hi,6);
    nt.ticks.forEach(v=>{const y=Y(v);
      svg.appendChild(el('line',{x1:L,y1:y,x2:W-R,y2:y,class:'gl'}));
      const t=el('text',{x:L-6,y:y+3.5,'text-anchor':'end',class:'ax'}); t.textContent=v.toFixed(nt.dec)+'%';
      svg.appendChild(t);});
    for(let y=y0;y<=y1;y++){ if((y-y0)%5&&y!==y1)continue;
      const t=el('text',{x:X(y),y:H-7,'text-anchor':'middle',class:'ax'}); t.textContent=y; svg.appendChild(t);}
    if(proj&&proj<y1){const x=X(proj+.5);
      svg.appendChild(el('rect',{x,y:T,width:W-R-x,height:H-T-B,fill:'#8B95A3',opacity:.07}));
      const t=el('text',{x:x+6,y:T+11,class:'ax'}); t.textContent='IMF projections'; svg.appendChild(t);}
    on.forEach(n=>{const C=D.countries[n], a=C.actual_to||y1;
      let ds='',dp='';
      C.values.forEach((p,j)=>{const xy=X(p[0]).toFixed(1)+' '+Y(p[1]).toFixed(1);
        if(p[0]<=a) ds+=(ds?'L':'M')+xy+' ';
        if(p[0]>=a) dp+=(dp?'L':'M')+xy+' ';});
      if(ds)svg.appendChild(el('path',{d:ds,class:'ln',stroke:col[n],'stroke-width':1.8}));
      if(dp)svg.appendChild(el('path',{d:dp,class:'ln',stroke:col[n],'stroke-width':1.5,'stroke-dasharray':'4 3'}));});
    lg.innerHTML='';
    names.forEach(n=>{const C=D.countries[n], a=C.actual_to;
      const pt=C.values.filter(p=>p[0]===a)[0]||C.values[C.values.length-1];
      const b=document.createElement('button'); b.className='lg'; b.type='button';
      b.setAttribute('aria-pressed',off[n]?'false':'true');
      b.innerHTML='<i style="background:'+col[n]+'"></i>'+n+' <b>'+pt[1].toFixed(0)+'%</b> <em>'+pt[0]+'</em>';
      b.title='Latest reported year. Click to hide or show.';
      b.addEventListener('click',()=>{off[n]=!off[n];draw();}); lg.appendChild(b);});
  }
  draw();
})();

// ---------------------------------------------------------------- crude
put('sec-crude',{title:'Brent and WTI front futures',keys:['BZ=F','CL=F'],unit:'$/bbl',h:225,
 note:'The two liquid benchmarks on one axis. This is what news pages mean by “oil price”.'});
put('sec-crude2',{title:'Time spreads',
 keys:['BRENT-WTI','BRENT-M1M2'],axis2:['BRENT-M1M2'],unit:'$/bbl',h:230,
 note:'Brent minus WTI (the transatlantic differential, left) and the spread between the first two Brent contracts still trading (named in the legend, right) — positive is backwardation, the shape that pays to roll. Two axes because the calendar spread is a fraction of the transatlantic one. The two spot-minus-front lines were removed: EIA publishes its physical assessments two to four days late, so a lagged spot against a live future produced a basis that was mostly staleness.'});
put('sec-products',{title:'Product prices',
 keys:['RB=F','HO=F'],unit:'$/gal',h:230,
 note:'RBOB gasoline and heating-oil (ULSD) futures, which are the same-day legs the crack spreads below are built from. The EIA cash assessments that used to be drawn here — NY Harbor and US Gulf — publish two to four days in arrears and were removed. Singapore assessments are Platts and not public.'});
put('sec-products',{title:'Crack spreads',keys:['CRACK-GASO','CRACK-DIST','CRACK-321'],unit:'$/bbl',h:230,
 note:'Product converted to a barrel (×42 gal) minus Brent — the refining-margin proxy. The 3-2-1 crack is the blended margin of a typical refinery: three barrels of crude into two of gasoline and one of diesel.'});

// ---------------------------------------------------------------- metals
put('sec-metals-norm',{title:'Base metals',keys:['HG=F','ALI=F','DBB'],rebase:true,h:200,
 note:'Rebased — copper trades in $/lb, aluminium in $/t and DBB is a fund price, so levels cannot share an axis. CME zinc was dropped: it is thinly traded and its settles repeat for days, which drew a staircase rather than a price. LME licenses the liquid zinc and nickel prices, so there is no free substitute.'});
put('sec-metals-norm',{title:'Bulks',keys:['TIO=F','HRC=F'],rebase:true,h:200,
 note:'SGX TSI iron ore 62% Fe and US hot-rolled coil. The DCE contract is not on a free feed; SGX is the cash-settled benchmark from your iron ore note.'});
// Precious metals moved to the Dollar and Asia FX section (2026-12-07).
[['HG=F','Copper'],['ALI=F','Aluminium'],['DBB','Base metals basket'],['TIO=F','Iron ore 62% Fe'],
 ['HRC=F','HRC steel'],['NG=F','Natural gas']]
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
// A price with its 50- and 200-day averages, crosses marked. Colours fixed so
// the averages read the same on every one of these charts.
const maChart=(id,k,title,note)=>put(id,{title,keys:[k,k+'-MA50',k+'-MA200'],lead:k,
 cross:[k+'-MA50',k+'-MA200'],cols:{[k]:CC[0],[k+'-MA50']:CC[4],[k+'-MA200']:CC[3]},h:230,
 note:(note?note+' ':'')+'Averages are of the last 50 and 200 closes. A green dot is a golden cross (the 50-day rises above the 200-day), a red dot a death cross (it falls below).'});
const RATIO='Rebased: the line is how far the first leg has gained (+) or lost (−) against the second over the range shown.';

// ---------------------------------------------------------------- Treasuries: trend
maChart('sec-rates-ma','DGS2','US 2-year Treasury yield and its trend',
 'Moving-average crosses on a yield are a momentum read traders use, not a standard macro signal.');
maChart('sec-rates-ma','DGS10','US 10-year Treasury yield and its trend','');

// ---------------------------------------------------------------- Credit and funding
put('sec-credit',{title:'Investment-grade spreads (bp)',keys:['BAMLC0A0CM-BP','BAMLC0A4CBBB-BP'],h:220,
 note:'Extra yield over Treasuries on US company bonds, ICE BofA option-adjusted spreads. BBB is the lowest investment-grade rung. ICE lets FRED publish only the last three years, so history starts Dec 2023 and grows from there.'});
put('sec-credit',{title:'High-yield spreads (bp)',keys:['BAMLH0A1HYBB-BP','BAMLH0A0HYM2-BP'],h:220,
 note:'BB is the top rung of high yield and ICE\'s version of the Ba spread ZeroHedge charts from Bloomberg (moves agreed, correlation 0.87, checked 2026-12-16). HY is the whole index.'});
put('sec-credit',{title:'CCC and lower spread (bp)',keys:['BAMLH0A3HYC-BP'],h:220,
 note:'The weakest borrowers, on their own chart: at over 1,000bp they would flatten every other spread.'});
put('sec-credit',{title:'Commercial paper minus T-bill, 3 months (bp)',keys:['CP-BILL'],h:220,
 note:'What strong financial companies pay to borrow for three months over the government. It widens when short-term funding is stressed.'});
put('sec-credit',{title:'30-year mortgage rate minus 10-year Treasury (bp)',keys:['MORT-10Y'],h:220,minDays:120,
 note:'Freddie Mac\'s weekly survey (Thursdays) against the same day\'s 10-year: one dot per week, not a daily line.'});

// ---------------------------------------------------------------- US equities
put('sec-useq',{title:'S&P 500, Nasdaq 100 and Dow',keys:['^GSPC','^NDX','^DJI'],rebase:true,h:260,
 note:'Each index as % change since the start of the range shown, so their moves compare directly. YTD matches ZeroHedge\'s "normalized as of 31 Dec". Each index at its own level, with its trend, is below.'});
maChart('sec-useq-ma','^GSPC','S&P 500 and its trend','');
maChart('sec-useq-ma','^NDX','Nasdaq 100 and its trend','');
maChart('sec-useq-ma','^DJI','Dow Jones Industrial and its trend','');
put('sec-lead',{title:'Magnificent 7 vs the other 493',keys:['MAGS-XMAG'],rebase:true,h:220,
 note:'MAGS (Roundhill Magnificent Seven ETF) divided by XMAG (Defiance Large Cap ex-Mag 7: the 500 largest US stocks without the seven). XMAG began Oct 2024. '+RATIO});
put('sec-lead',{title:'Cyclicals vs Defensives',keys:['CYC-DEF'],rebase:true,h:220,
 note:'Discretionary, Industrials, Materials, Financials and Energy against Staples, Utilities and Health Care, each side an equal weighting of its sector ETFs. Built here, not Goldman\'s basket: checked against it 2026-12-16, the moves agreed (correlation 0.89) but this swings less. '+RATIO});
put('sec-lead',{title:'Energy stocks vs the S&P 500',keys:['XLE-SPX','XOP-SPX'],rebase:true,h:220,
 note:'XLE is the large integrated oil companies; XOP the producers, which move more with the oil price. '+RATIO});
put('sec-lead',{title:'Banks vs the S&P 500',keys:['BKX-SPX','KRE-SPX'],rebase:true,h:220,
 note:'KBW Bank Index (large US banks) and KRE (regional banks). '+RATIO});

// ---------------------------------------------------------------- AI
put('sec-ai-names',{title:'Anthropic, Nvidia and Oracle since Anthropic listed',keys:['ANT','NVDA','ORCL'],
 rebase:true,from:'ANT',h:230,
 note:'% change from Anthropic\'s first close on 19 Nov 2026 (not its IPO price), so all three start together.'});
maChart('sec-ai-names','NVDA','Nvidia and its trend','');
maChart('sec-ai-names','ORCL','Oracle and its trend','');
// Six ratios, one question each. Replaced (2026-12-17) three rebased charts of
// 6-8 ETFs, several near-duplicates: daily moves of XLU/VPU, SMH/SOXX and
// NLR/URA correlate 0.97-0.99 since 2024. Those series are still pulled.
put('sec-ai',{title:'Is AI beating the average stock?',keys:['AIQ-RSP'],rebase:true,h:210,
 note:'AIQ (AI & big data ETF) divided by the equal-weight S&P 500. The closest free stand-in for Goldman\'s AI vs ex-AI baskets; not checked against them. '+RATIO});
put('sec-ai',{title:'Are chips leading tech?',keys:['SMH-QQQ'],rebase:true,h:210,
 note:'Semiconductors (SMH) divided by the Nasdaq 100. '+RATIO});
put('sec-ai',{title:'Is the chip rally broad or narrow?',keys:['XSD-SMH'],rebase:true,h:210,
 note:'Equal-weight semis (XSD) divided by cap-weight (SMH). Falling means a few giants are carrying the sector. '+RATIO});
put('sec-ai',{title:'Software vs chips',keys:['IGV-SMH'],rebase:true,h:210,
 note:'Software (IGV) divided by semis (SMH). Rising means money moving from the builders of AI to its users. '+RATIO});
put('sec-ai',{title:'Datacentre infrastructure vs the Nasdaq',keys:['DTCR-QQQ'],rebase:true,h:210,
 note:'Datacentre and digital infrastructure (DTCR) divided by the Nasdaq 100. '+RATIO});
put('sec-ai',{title:'The power trade',keys:['GRID-SPX','NLR-XLU'],rebase:true,h:210,
 note:'Grid and electrification (GRID) against the S&P 500; nuclear and uranium (NLR) against ordinary utilities (XLU). '+RATIO});
"""

JS2 += r"""
// ---------------------------------------------------------------- Fed path over time
// Hikes priced by the end of next year: December fed funds contract minus EFFR
// (fetch.py, FF-YEAREND), daily; and the same from 15-minute bars over the last
// week (P.ffintra). The Bloomberg "Fed rate-change expectations" chart Aaron
// tracks is this number; the daily close matched it to ~2bp on 10-16 Dec 2026.
const FPREFS=[{y:50,label:'2 hikes',color:'#B3261E'},{y:25,label:'1 hike',color:'#B3261E'},
              {y:-25,label:'1 cut',color:'#137A46'},{y:-50,label:'2 cuts',color:'#137A46'}];
const FPSRC='<a href="https://finance.yahoo.com/quote/ZQ'+((M['FF-YEAREND']&&M['FF-YEAREND'].contract)||(P.ffintra&&P.ffintra.code)||'')+'.CBT/" target="_blank" rel="noopener">CME fed funds futures via Yahoo Finance</a> · '+
  '<a href="https://fred.stlouisfed.org/series/EFFR" target="_blank" rel="noopener">EFFR, New York Fed via FRED</a>';
if(M['FF-YEAREND']){const zc=M['FF-YEAREND'].contract||'';
put('sec-fedpath',{title:'Fed moves priced by end-20'+zc.slice(1)+', daily',keys:['FF-YEAREND'],unit:'bp',h:240,
 refs:FPREFS,src:FPSRC,
 note:'The December 20'+zc.slice(1)+' fed funds contract’s implied rate minus today’s effective fed funds rate (EFFR), in basis points: '+
  'how much the market expects the Fed to raise (above zero) or cut (below) by the end of 20'+zc.slice(1)+'. 25bp is one quarter-point move. '+
  (zc==='Z27'?'The Fed’s 2027 calendar has no December meeting, so the December contract is the rate after the year’s last decision. ':
   'If the Fed meets in December 20'+zc.slice(1)+', the December contract averages the rate before and after that meeting. ')+
  'One value per day, the contract’s close; <b>the newest point is provisional</b> until Yahoo replaces the last trade with the day’s final price, which moved it 2bp on 16 Dec 2026.'});}

(function(){
  const host=document.getElementById('sec-fedpath'); const F=P.ffintra;
  if(!host||!F||!F.bars||F.bars.length<20)return;
  const effr=lastVal('EFFR'); if(effr==null)return;
  const pts=F.bars.map(b=>({t:new Date(b[0].replace('Z',':00Z')),v:Math.round((b[1]-effr)*1000)/10}));
  const sgt=d=>new Date(d.getTime()+8*3600e3);              // the page is read in Singapore
  const DAY=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
  const c=document.createElement('div'); c.className='card';
  c.innerHTML='<div class="chead"><h3>Fed moves priced by end-20'+F.code.slice(1)+', every 15 minutes</h3><p>The same measure as '+
    'the daily chart beside it, from 15-minute bars over the last week, against the latest EFFR ('+effr.toFixed(2)+'%). '+
    'Shows the within-day swings a daily close hides. The futures price moves in steps of half a basis point, so the '+
    'line is stepped; the site rebuilds every 3 hours, so the last bar can be that old. Hours with no trading are '+
    'squeezed out; dashed lines separate CME trading sessions, labelled with their New York date (a session opens '+
    'at 07:00 SGT the morning of that date and closes at 06:00 SGT the next morning).</p></div>';
  const body=document.createElement('div'); body.className='cbody';
  const W=560,H=240,L=46,T=12,B=22,R=48;
  const svg=el('svg',{viewBox:'0 0 '+W+' '+H}); body.appendChild(svg); c.appendChild(body);
  const lg=document.createElement('div'); lg.className='legend'; c.appendChild(lg);
  const sc=document.createElement('div'); sc.className='srcline'; sc.innerHTML='Source: '+FPSRC; c.appendChild(sc);
  host.appendChild(c);
  const vs=pts.map(p=>p.v); let lo=Math.min(...vs), hi=Math.max(...vs);
  const pad=Math.max(2,(hi-lo)*.12); lo-=pad; hi+=pad;
  const X=i=>L+i*(W-L-R)/Math.max(1,pts.length-1), Y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
  const nt=niceTicks(lo,hi,5);
  nt.ticks.forEach(v=>{const y=Y(v);
    svg.appendChild(el('line',{x1:L,y1:y,x2:W-R,y2:y,class:'gl'}));
    const t=el('text',{x:L-6,y:y+3.5,'text-anchor':'end',class:'ax'}); t.textContent=v.toFixed(nt.dec); svg.appendChild(t);});
  FPREFS.forEach(r=>{if(r.y<lo||r.y>hi)return; const y=Y(r.y);
    svg.appendChild(el('line',{x1:L,y1:y,x2:W-R,y2:y,stroke:r.color,'stroke-width':1,'stroke-dasharray':'5 3',opacity:.7}));
    const t=el('text',{x:W-R-4,y:y-3,'text-anchor':'end',class:'ax',fill:r.color}); t.textContent=r.label; svg.appendChild(t);});
  // CME's session for date D opens at 17:00 Chicago on D-1: shift to New York
  // time (UTC-5; the 1-hour daylight-saving error only moves the split within
  // the closed hour) and roll anything from 18:00 on into the next date.
  const sess=t=>{const d=new Date(t.getTime()-5*3600e3); if(d.getUTCHours()>=18)d.setUTCDate(d.getUTCDate()+1); return d;};
  let prev=null, lastLbl=-1e9;
  pts.forEach((p,i)=>{const d=sess(p.t), k=d.toISOString().slice(0,10);
    if(k!==prev){prev=k; const x=X(i);
      if(i>0)svg.appendChild(el('line',{x1:x,y1:T,x2:x,y2:H-B,stroke:'#8B95A3','stroke-width':1,'stroke-dasharray':'3 3',opacity:.6}));
      const near=x>W-R-62;                      // the newest session: right-align so it is not clipped,
      if((near?W-R-58:x)-lastLbl>=62){lastLbl=x; // and skip its label if that would hit the one before
        const t=el('text',{x:near?W-R:x+3,y:H-7,'text-anchor':near?'end':'start',class:'ax'});
        t.textContent=DAY[d.getUTCDay()]+' '+d.getUTCDate()+' '+MON[d.getUTCMonth()];
        svg.appendChild(t);}}});
  let dp=''; pts.forEach((p,i)=>{dp+=(i?'H'+X(i).toFixed(1)+'V':'M'+X(i).toFixed(1)+' ')+Y(p.v).toFixed(1)+' ';});
  svg.appendChild(el('path',{d:dp,class:'ln',stroke:CC[0],'stroke-width':1.5}));
  const last=pts[pts.length-1], ly=Y(last.v);
  svg.appendChild(el('rect',{x:W-R+2,y:ly-8,width:R-4,height:16,rx:2,fill:CC[0]}));
  const tt=el('text',{x:W-R+6,y:ly+4,class:'tag'}); tt.textContent=last.v.toFixed(1); svg.appendChild(tt);
  const ld=sgt(last.t);
  lg.innerHTML='<span class="lg"><i style="background:'+CC[0]+'"></i>Dec-'+F.code.slice(1)+' minus EFFR <b>'+last.v.toFixed(1)+'bp</b> <em>'+
    String(ld.getUTCHours()).padStart(2,'0')+':'+String(ld.getUTCMinutes()).padStart(2,'0')+' SGT '+ld.getUTCDate()+' '+MON[ld.getUTCMonth()]+
    '</em> · week range '+Math.min(...vs).toFixed(1)+' to '+Math.max(...vs).toFixed(1)+'bp</span>';
})();

// ---------------------------------------------------------------- FedWatch
// CME's method: each meeting gets a CONDITIONAL probability of a 25bp move,
// derived from the change in implied rate between consecutive contract months.
// The distribution at a later meeting is the convolution of those conditionals,
// which is why December spreads across four target ranges, not two. An earlier
// version reported only the single-meeting binary and so could never match CME.
// Decision days (the second day of each meeting), from
// https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm, checked
// 2026-12-07. EXTEND THIS EACH YEAR when the Fed publishes the next calendar;
// meetings already past are skipped automatically. m = the ZQ contract month.
const FOMC_ALL=[{d:'2026-09-16',m:'U26'},{d:'2026-10-28',m:'V26'},{d:'2026-12-09',m:'Z26'},
  {d:'2027-01-27',m:'F27'},{d:'2027-03-17',m:'H27'},{d:'2027-04-28',m:'J27'},
  {d:'2027-06-09',m:'M27'},{d:'2027-07-28',m:'N27'},{d:'2027-09-15',m:'U27'},
  {d:'2027-11-17',m:'X27'}];
// Oct 26-27 2027 is a "Monetary Policy Strategy Meeting" on the Fed's calendar,
// not a rate decision: CME FedWatch omits it, so October is a no-meeting month.
// Listing it (until 2026-12-08) also stopped October anchoring Sep and Nov.
const FOMC=FOMC_ALL.filter(mt=>mt.d>=DATES[N-1]).map(mt=>{
  const t=new Date(mt.d+'T00:00:00Z');
  return Object.assign({n:MON[t.getUTCMonth()]+' '+t.getUTCDate()+', '+t.getUTCFullYear()},mt);});
const MC='FGHJKMNQUVXZ';
// the contract code for the month after / before a contract month
const shiftM=(code,k)=>{let m=MC.indexOf(code[0])+k, y=+code.slice(1);
  while(m>11){m-=12;y++;} while(m<0){m+=12;y--;} return MC[m]+String(y).padStart(2,'0');};
function lastVal(k){const a=S[k];if(!a)return null;
  for(let i=a.length-1;i>=0;i--)if(a[i]!=null)return a[i];return null;}

function fedwatch(){
  const host=document.getElementById('fwcards'); if(!host)return;
  const strip={}; (P.ffstrip||[]).forEach(x=>strip[x.code]=x);
  const up=lastVal('DFEDTARU'), dn=lastVal('DFEDTARL'), effr=lastVal('EFFR');
  if(up==null||dn==null){host.innerHTML='<p class="empty">Target range unavailable.</p>';return;}
  // CME's published method ("Understanding the CME Group FedWatch Tool
  // Methodology", read 2026-12-08). A month with no meeting (an ANCHOR) has one
  // rate all month, so its contract is that rate. An anchor's rate is the END
  // of the month before it and the START of the month after it (forward one
  // month only). Every other meeting month is filled BACKWARDS from the next
  // anchor: its end is the start of the month after, and its start is solved
  // from its own average. Two rules CME does not spell out, inferred by
  // reproducing CME's own table from CME's own prices (to within 0.9pt for
  // every meeting, 2026-12-08):
  //  - the current month's meeting starts from LAST month's realised average
  //    EFFR (what its expired contract settled at), when last month had no
  //    meeting; today's published EFFR is not used;
  //  - an anchor must lie inside the published FOMC calendar: past the last
  //    listed meeting, nobody knows which months are meeting-free, so the last
  //    meeting's end is solved forward from its own month's average.
  // The current month itself is never an anchor (part of it has happened).
  const codes=(P.ffstrip||[]).map(x=>x.code);
  const avg=c=>strip[c]?strip[c].implied:null;
  const dim=c=>new Date(Date.UTC(2000+(+c.slice(1)),MC.indexOf(c[0])+1,0)).getUTCDate();
  const ord=c=>(+c.slice(1))*12+MC.indexOf(c[0]);
  const day={}; FOMC.forEach(mt=>day[mt.m]=+mt.d.slice(8,10));   // decision day
  const curM=MC[+DATES[N-1].slice(5,7)-1]+DATES[N-1].slice(2,4);
  const lastM=FOMC_ALL[FOMC_ALL.length-1].m;
  const anchor=c=>day[c]==null&&avg(c)!=null&&c!==curM&&ord(c)<=ord(lastM);
  // calendar-day average of the published EFFR over a past month (weekends and
  // holidays at the previous business day's rate, as the contract settles)
  function monthEFFR(c){
    const e=S['EFFR']; if(!e)return null;
    const y=2000+(+c.slice(1)), m=MC.indexOf(c[0]); let i=0,v=null,sum=0;
    for(let d=1;d<=dim(c);d++){
      const iso=y+'-'+String(m+1).padStart(2,'0')+'-'+String(d).padStart(2,'0');
      while(i<N&&DATES[i]<=iso){if(e[i]!=null)v=e[i];i++;}
      if(v==null)return null; sum+=v;
    }
    return sum/dim(c);
  }
  const st={}, en={};
  const prevM=shiftM(curM,-1);
  if(day[curM]!=null&&!FOMC_ALL.some(mt=>mt.m===prevM)){const a=monthEFFR(prevM); if(a!=null)st[curM]=a;}
  codes.forEach((c,i)=>{
    if(!anchor(c))return;
    const nx=codes[i+1]; if(nx&&day[nx]!=null&&st[nx]==null)st[nx]=avg(c);
    let end=avg(c);
    for(let j=i-1;j>=0&&day[codes[j]]!=null;j--){
      const m=codes[j], D=dim(m), Nb=day[m], Ma=D-Nb;   // days at the old / new rate
      en[m]=end; if(st[m]==null)st[m]=(avg(m)-Ma/D*end)/(Nb/D); end=st[m];
    }
  });
  codes.forEach(c=>{                          // meetings with no anchor after them
    if(day[c]!=null&&en[c]==null&&st[c]!=null&&avg(c)!=null){
      const D=dim(c), Nb=day[c], Ma=D-Nb; if(Ma>0)en[c]=(avg(c)*D-Nb*st[c])/Ma;}});
  const cond=FOMC.map(mt=>{const c=strip[mt.m];
    return (c&&st[mt.m]!=null&&en[mt.m]!=null)
      ?{mt,c,exp:en[mt.m],p:(en[mt.m]-st[mt.m])/0.25}:null;});
  // convolve the conditionals into a distribution over cumulative 25bp steps;
  // a move priced above 25bp splits between the two nearest whole steps
  let dist=new Map([[0,1]]);
  let html=''; const table=[];
  cond.forEach((cd,mi)=>{
    if(!cd)return;
    const pm=Math.max(-4,Math.min(4,cd.p));
    const dir=pm>=0?1:-1, k0=Math.floor(Math.abs(pm)), fr=Math.abs(pm)-k0;
    const nd=new Map();
    dist.forEach((prob,steps)=>{
      nd.set(steps+dir*k0,(nd.get(steps+dir*k0)||0)+prob*(1-fr));
      if(fr>0)nd.set(steps+dir*(k0+1),(nd.get(steps+dir*(k0+1))||0)+prob*fr);
    });
    dist=nd;
    table.push({cd,dist:new Map(dist)});
  });
  // One fixed column per target range, as CME lays it out, so a range lines up
  // down the meetings and the drift of the distribution reads at a glance.
  const steps=[...new Set(table.flatMap(r=>[...r.dist.entries()].filter(([,p])=>p>=0.001)
                                               .map(([s])=>s)))].sort((a,b)=>a-b);
  const head=steps.map(s=>'<th>'+((dn+s*0.25)*100).toFixed(0)+'–'+((up+s*0.25)*100).toFixed(0)+
    (s===0?'<br>(now)':'')+'</th>').join('');
  table.forEach(({cd,dist})=>{
    const top=Math.max(...dist.values());
    const cells=steps.map(s=>{const p=dist.get(s)||0;
      return p<0.001?'<td style="color:var(--faint)">–</td>'
        :'<td'+(p===top?' class="hi"':'')+' style="background:rgba(30,91,161,'+(0.05+0.4*p).toFixed(3)+')">'+
          (p*100).toFixed(1)+'%</td>';}).join('');
    html+='<tr><td class="lft"><b>'+cd.mt.n+'</b><br><span style="color:var(--faint);'+
      'font-family:IBM Plex Sans,sans-serif;font-size:10px">ZQ'+cd.mt.m+' @ '+cd.c.price.toFixed(4)+
      ' · rate after '+cd.exp.toFixed(3)+'%</span></td>'+cells+'</tr>';
  });
  host.innerHTML='<div style="padding:0 0 10px;overflow-x:auto">'+
    '<table class="cme"><thead><tr><th style="text-align:left">Meeting</th>'+head+
    '</tr></thead><tbody>'+html+'</tbody></table></div>'+
    '<div class="hint">Current target '+(dn*100).toFixed(0)+'–'+(up*100).toFixed(0)+
    'bp, EFFR '+(effr!=null?effr.toFixed(2):'–')+'%. Calculated here with CME FedWatch\'s published '+
    'method, from the last ZQ prices on Yahoo Finance, not taken from CME. CME uses live mid-prices to '+
    'the quarter basis point; these are last trades to the half point, and the first meeting is the most '+
    'sensitive (half a basis point moves it about three points), so expect gaps of a few points. '+
    'Checked against CME on 2026-12-08: fed CME\'s own prices, this calculation reproduces CME\'s table to '+
    'within 0.9 points; on these prices, within 2.6.</div>';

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
      const cutoff=DATES[startIdx(DEFAULT_SPAN)];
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
      const nt=niceTicks(lo,hi); for(const val of nt.ticks){const y=Y(val);
        svg.appendChild(el('line',{x1:L,y1:y,x2:W-R,y2:y,class:'gl'}));
        const t=el('text',{x:L-6,y:y+3,'text-anchor':'end',class:'ax'});
        t.textContent=val.toFixed(nt.dec); svg.appendChild(t);}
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
  // ECB reference rates. A wrong id resolves to nothing and is filtered out
  // silently (in Sept 2026 eight of ten pairs vanished that way), so ids here
  // must match series.py.
  const FX=[['KRW-ECB','KRW'],['SGD-ECB','SGD'],['JPY-ECB','JPY'],['AUD-ECB','AUD'],
            ['IDR-ECB','IDR'],['INR-ECB','INR'],['THB-ECB','THB'],['MYR-ECB','MYR'],
            ['PHP-ECB','PHP'],['CNY-ECB','CNY'],['HKD-ECB','HKD']];
  // The ECB fixes once a day and publishes ~23:00 SGT, so the window ends at the
  // latest fixing, not at the page's last date (which has no fix yet).
  const END=(()=>{for(let i=N-1;i>=0;i--)if(FX.some(([k])=>S[k]&&S[k][i]!=null))return i;return N-1;})();
  let fxSpan=DEFAULT_SPAN;
  const card=document.createElement('div'); card.className='card';
  card.innerHTML='<div class="chead"><h3>Asia FX against the dollar</h3><p id="fxbn"></p></div>'+
    '<div class="hbars" id="fxbars"></div>'+
    '<div class="chead" style="padding-top:0;display:flex;gap:5px;flex-wrap:wrap;align-items:center">'+
    '<span class="stamp" style="margin-right:3px">WINDOW</span>'+
    ['1:1D','3:3D','5:5D','30:1M','90:3M','180:6M','365:1Y','1825:5Y','0:ALL'].map(x=>{
      const[d,l]=x.split(':');
      return '<button class="t fxr" data-d="'+d+'">'+l+'</button>';}).join('')+'</div>';
  card.style.gridColumn='1 / -1';      // full width, so the two charts below pair up
  host.insertBefore(card,host.firstChild);
  window.renderFxBars=function(){
    // 1D/3D/5D step back that many fixings; 1M and longer are CALENDAR spans
    // (counting 365 rows as "1Y" reached back 17 months, since rows are weekdays)
    const a=fxSpan&&fxSpan<=5?Math.max(0,END-fxSpan):startIdx(fxSpan,END);
    const rows=FX.map(([k,n])=>{
      const v=vals(k); if(!v)return null;
      const seg=v.slice(a,END+1).filter(x=>x!=null);
      if(seg.length<2)return null;
      return {n,pct:(seg[seg.length-1]/seg[0]-1)*100};}).filter(Boolean).sort((x,y)=>y.pct-x.pct);
    const max=Math.max(...rows.map(r=>Math.abs(r.pct)),0.5);
    document.getElementById('fxbn').textContent=
      'Percent change against USD, ECB rate of '+DATES[a]+' to ECB rate of '+DATES[END]+
      ' (each a 21:10 SGT snapshot). Green gained on the dollar, red lost. '+
      'Sorted strongest to weakest. The window below is independent of the page range.';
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
  const nt=niceTicks(lo,hi); for(const val of nt.ticks){const y=Y(val);
    svg.appendChild(el('line',{x1:L,y1:y,x2:W-R,y2:y,class:'gl'}));
    const t=el('text',{x:L-6,y:y+3,'text-anchor':'end',class:'ax'});
    t.textContent=Math.abs(val)>=10000?(val/1000).toFixed(0)+'k':val.toFixed(nt.dec);
    svg.appendChild(t);}
  if(lo<0&&hi>0)svg.appendChild(el('line',{x1:L,y1:Y(0),x2:W-R,y2:Y(0),class:'zero'}));
  // actual as a line with markers; consensus as hollow dots, so surprises are visible
  let d='';
  pts.forEach((p,i)=>{d+=(i?'L':'M')+X(i).toFixed(1)+' '+Y(p[1]).toFixed(1)+' ';});
  svg.appendChild(el('path',{d:d,class:'ln',stroke:'#1E5BA1'}));
  pts.forEach((p,i)=>{
    if(p[2]!=null){
      svg.appendChild(el('circle',{cx:X(i),cy:Y(p[2]),r:3,fill:'#fff',
        stroke:'#B64E10','stroke-width':1.3}));
      svg.appendChild(el('line',{x1:X(i),y1:Y(p[2]),x2:X(i),y2:Y(p[1]),
        stroke:p[1]>=p[2]?'#137A46':'#B3261E','stroke-width':1,opacity:.55}));
    }
    svg.appendChild(el('circle',{cx:X(i),cy:Y(p[1]),r:2.6,fill:'#1E5BA1'}));});
  const last=pts[pts.length-1];
  svg.appendChild(el('circle',{cx:X(pts.length-1),cy:Y(last[1]),r:4.5,fill:'#1E5BA1'}));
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
  const nt=niceTicks(lo,hi); for(const val of nt.ticks){const y=Y(val);
    grid+='<line x1="'+L+'" y1="'+y+'" x2="'+(W-R)+'" y2="'+y+'" class="gl"/>'+
      '<text x="'+(L-6)+'" y="'+(y+3)+'" text-anchor="end" class="ax">'+val.toFixed(nt.dec)+'</text>';}
  cv.forEach((x,i)=>{d+=(i?'L':'M')+X(i)+' '+Y(x.price)+' ';
    dots+='<circle cx="'+X(i)+'" cy="'+Y(x.price)+'" r="3.4" fill="#B64E10"/>';
    labs+='<text x="'+X(i)+'" y="'+(H-9)+'" text-anchor="middle" class="ax">'+
        x.month.replace(' 20',"'")+'</text>'+
      '<text x="'+X(i)+'" y="'+(Y(x.price)-9)+'" text-anchor="middle" class="ax">'+
        x.price.toFixed(1)+'</text>';});
  c.innerHTML='<div class="chead"><h3>Brent futures curve</h3><p>Settlement by contract month, today. '+
    'Downward sloping is backwardation — the shape the roll turns into carry.</p></div>'+
    '<div class="cbody"><svg viewBox="0 0 '+W+' '+H+'">'+grid+
    '<path d="'+d+'" class="ln" stroke="#B64E10"/>'+dots+labs+'</svg></div>'+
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
  // YTD: calendar days back to 31 Dec of the year before the latest data,
  // so the base is the last close of that year.
  if(b.dataset.r==='ytd'){const y=+DATES[N-1].slice(0,4);
    DEFAULT_SPAN=Math.round((Date.parse(DATES[N-1]+'T00:00:00Z')-Date.UTC(y-1,11,31))/864e5);}
  else DEFAULT_SPAN=+b.dataset.r||0;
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

// ---------------------------------------------- explanations one click away
// Each chart's explanation sits behind an "i" beside its title, so the page
// reads as charts first; the text itself is unchanged (2026-12-09).
(function(){try{
  document.querySelectorAll('.chead').forEach(h=>{
    const kids=Array.prototype.slice.call(h.children||[]);
    const t=kids.find(c=>(c.tagName||'').toUpperCase()==='H3'),
          p=kids.find(c=>(c.tagName||'').toUpperCase()==='P');
    if(!t||!p)return;
    h.classList.add('fold');
    const b=document.createElement('button'); b.type='button'; b.className='info';
    b.textContent='i'; b.title='What this chart shows'; b.setAttribute('aria-expanded','false');
    b.addEventListener('click',()=>{const o=h.classList.toggle('open');
      b.setAttribute('aria-expanded',o?'true':'false');});
    t.appendChild(b);});
  const hb=document.getElementById('helpbtn'), hx=document.getElementById('helpbox');
  if(hb&&hx)hb.addEventListener('click',()=>{hx.hidden=!hx.hidden;
    hb.setAttribute('aria-expanded',hx.hidden?'false':'true');});
  // The hand-built charts (seasonal, curve, Asia 2s10s, Brent curve, event
  // history) keep their own layout: their text shrinks on wide cards and grows
  // only a little on a phone, where their fixed gutters would not fit more.
  const own=new Set(charts.map(c=>c.svg));
  const fit=()=>document.querySelectorAll('svg').forEach(sv=>{
    if(own.has(sv)||!sv.viewBox||!sv.viewBox.baseVal)return;
    const w=sv.getBoundingClientRect().width; if(!w)return;
    sv.style.fontSize=Math.min(13,11.5*sv.viewBox.baseVal.width/w).toFixed(1)+'px';});
  fit();
  // chart text is sized to the card, so a window resize redraws
  let rz; window.addEventListener('resize',()=>{clearTimeout(rz);
    rz=setTimeout(()=>{charts.forEach(draw);fit();},200);});
}catch(e){}})();
})();
</script>
"""
