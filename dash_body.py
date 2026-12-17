BODY = r"""
<div class="wrap">
 <header>
  <h1>Macro Monitor</h1>
  <p class="sub">US rates and Fed plumbing, Asia rates and FX, crude and products, metals,
  and the AI complex. Daily since 2015 from FRED, Yahoo Finance, ADB, CFTC and TradingView — all free.</p>
 </header>

 <div class="topbar">
  <span class="stamp" style="margin-right:2px">Range</span>
  <button class="t" data-r="7">1W</button>
  <button class="t" data-r="30">1M</button>
  <button class="t" data-r="90">3M</button>
  <button class="t" data-r="180">6M</button>
  <button class="t" data-r="ytd">YTD</button>
  <button class="t" data-r="365" aria-pressed="true">1Y</button>
  <button class="t" data-r="1825">5Y</button>
  <button class="t" data-r="0">ALL</button>
  <span class="spacer"></span>
  <button class="t go" id="refresh">Refresh data</button><span id="snapmsg"></span>
  <span class="stamp" id="stamp"></span>
  <button class="t" id="helpbtn" type="button" aria-expanded="false" title="How to move and zoom the charts">?</button>
 </div>
 <div class="helpbox" id="helpbox" hidden>Drag inside a chart to pan · <b>shift + scroll</b> to zoom
 (plain scroll moves the page) · drag the left axis to stretch values · drag the date axis to stretch time
 · double-click resets · click a name above a chart to hide or show its line · click <b>i</b> beside a
 title for what the chart shows. Each name shows its latest value and its change over the range selected.</div>

 <h2 class="sec">Fed policy and money-market plumbing</h2>
 <div class="card" id="fedwatch">
  <div class="chead"><h3>What the fed funds futures price</h3>
   <p>Implied policy from CME 30-day fed funds futures (ZQ). Each contract month is split at the FOMC date
   to get a conditional probability of a move at that meeting, then chained across meetings — which is why
   a distant meeting spreads across several target ranges rather than two.</p></div>
  <div class="fw" id="fwcards"></div>
 </div>
 <div class="row c2" id="sec-fedpath"></div>
 <div class="row c2" id="sec-fed"></div>
 <div class="row c2" id="sec-bs"></div>

 <h2 class="sec">Inflation and jobs</h2>
 <p class="sub">Monthly and weekly releases, drawn one point per release and labelled with the month
 (or week) they describe, so a figure is never carried forward as if it were current. Year-on-year
 unless stated. These charts open on five years (two for claims) whatever range is selected above.</p>
 <div class="row c2" id="sec-infl"></div>
 <div class="row c2" id="sec-jobs"></div>

 <h2 class="sec">Treasury curve and what the yield is made of</h2>
 <div class="row c2" id="sec-rates"></div>
 <div class="row c2" id="sec-rates-ma"></div>

 <h2 class="sec">Credit and funding</h2>
 <div class="row c3" id="sec-credit"></div>

 <h2 class="sec">Government debt</h2>
 <div class="row" id="sec-debt"></div>

 <h2 class="sec">Asia rates</h2>
 <p class="sub" style="margin:0">Curve slope for 10 Asian economies from AsianBondsOnline (ADB),
 Bloomberg-sourced. Checked against FRED on ADB's US series in 2026: mean difference 0.8bp across
 167 days. ADB has since stopped serving the US series and its yield-volatility download
 (both found 2026-12-07).</p>
 <div class="row" id="sec-asiarates"></div>

 <h2 class="sec">Dollar and Asia FX</h2>
 <p class="sub" style="margin:0"><b>Asian currencies: ECB reference rate, a daily snapshot at 21:10 SGT</b>
 (14:10 Frankfurt), converted to dollars. It is the market rate the ECB records at that moment, not a closing
 price, and it is taken the same way every working day. Published around 23:00 SGT, so until then the latest
 point is the previous day's; moves during the US session show up in the next day's rate. USD/CNH is the CME
 future, the one exception.</p>
 <div class="row c2" id="sec-fx"></div>
 <div class="row c3" id="sec-fxrates"></div>
 <div class="row c4" id="sec-fxlevels"></div>

 <h2 class="sec">Crude</h2>
 <div class="row c2" id="sec-crude"></div>
 <div class="row" id="sec-crude2"></div>

 <h2 class="sec">Refined products and cracks</h2>
 <div class="row c2" id="sec-products"></div>

 <h2 class="sec">Metals and gas</h2>
 <div class="row c2" id="sec-metals-norm"></div>
 <div class="row c3" id="sec-metals-ind"></div>

 <h2 class="sec">US equities</h2>
 <div class="row" id="sec-useq"></div>
 <div class="row c3" id="sec-useq-ma"></div>
 <div class="row c2" id="sec-lead"></div>

 <h2 class="sec">Asia equities</h2>
 <div class="row c2" id="sec-asiaeq"></div>
 <div class="row c4" id="sec-asiaeq-ind"></div>

 <h2 class="sec">The AI complex</h2>
 <div class="row c3" id="sec-ai-names"></div>
 <div class="row c3" id="sec-ai"></div>

 <h2 class="sec">Economic calendar</h2>
 <div class="card">
  <div class="chead" style="display:flex;gap:10px;align-items:flex-start;flex-wrap:wrap">
   <div style="flex:1 1 260px"><h3>What's coming</h3><p id="calnote"></p></div>
   <div id="cctry" style="display:flex;gap:4px;flex-wrap:wrap;max-width:640px"></div>
  </div>
  <div class="chead" style="padding-top:0"><div id="cimp" style="display:flex;gap:4px"></div></div>
  <div class="cal">
   <div>
    <div class="evh"><span>When</span><span>Event</span><span>Actual</span><span>Forecast</span><span>Previous</span></div>
    <div class="evlist" id="evlist"></div>
   </div>
   <div id="evchart" style="border-left:1px solid var(--gridS)"></div>
  </div>
 </div>

 <div class="note" id="gaps"></div>
 <footer id="foot"></footer>
</div>
<div class="tip" id="tip"></div>
"""
