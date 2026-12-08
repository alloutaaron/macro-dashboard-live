HEAD = r"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Macro Monitor</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
:root{
  --page:#F4F5F7; --card:#FFFFFF; --ink:#15181D; --dim:#5B6472; --faint:#8B95A3;
  --rule:#DDE1E7; --grid:#EAEDF1; --gridS:#F2F4F7; --accent:#1E5BA1;
  --up:#137A46; --down:#B3261E; --band:#EEF3F9;
  --c0:#1E5BA1;--c1:#B64E10;--c2:#007F62;--c3:#733F94;--c4:#966800;
  --c5:#007BAD;--c6:#A13567;--c7:#5D7627;--c8:#474698;--c9:#7F4413;
}
*{box-sizing:border-box}
body{background:var(--page);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;
  line-height:1.45;-webkit-font-smoothing:antialiased;font-size:14px;font-variant-numeric:tabular-nums}
.wrap{max-width:1320px;margin:0 auto;padding:22px 18px 60px;display:flex;flex-direction:column;gap:16px}
h1{font-size:24px;font-weight:600;margin:0;letter-spacing:-.01em}
.sub{font-size:13px;color:var(--dim);margin:4px 0 0}
code{font-family:"IBM Plex Mono",monospace;font-size:.9em;background:#EEF1F4;padding:1px 5px;border-radius:2px}

.topbar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;position:sticky;top:0;z-index:40;
  background:var(--page);padding:9px 0;border-bottom:1px solid var(--rule)}
button.t{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:11px;font-weight:500;letter-spacing:.04em;
  padding:6px 11px;border-radius:3px;cursor:pointer;border:1px solid var(--rule);background:var(--card);color:var(--dim)}
button.t:hover{border-color:var(--faint)}
button.t[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:#fff}
button.t:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
button.t.go{background:var(--up);border-color:var(--up);color:#fff}
button.t.go:disabled{opacity:.55;cursor:default}
.spacer{margin-left:auto}
.stamp{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:12px;color:var(--faint)}

h2.sec{font-size:16px;font-weight:600;margin:16px 0 0;padding-bottom:6px;border-bottom:1px solid var(--rule)}
.row{display:grid;gap:14px}
.row.c2{grid-template-columns:repeat(2,1fr)}
.row.c3{grid-template-columns:repeat(3,1fr)}
.row.c4{grid-template-columns:repeat(4,1fr)}
@media(max-width:1080px){.row.c3,.row.c4{grid-template-columns:repeat(2,1fr)}}
@media(max-width:720px){.row.c2,.row.c3,.row.c4{grid-template-columns:1fr}
  /* phone: keep the sticky bar to two rows */
  .topbar>.stamp:first-child,#stamp{display:none} button.t{padding:5px 8px}}

.card{background:var(--card);border:1px solid var(--rule);border-radius:4px;overflow:hidden}
.chead{padding:10px 13px 8px}
.chead h3{font-size:13.5px;font-weight:600;margin:0}
.chead p{font-size:12px;color:var(--dim);margin:3px 0 0;line-height:1.45}
.chead.fold>p{display:none} .chead.fold.open>p{display:block}
.info{margin-left:7px;width:17px;height:17px;border-radius:50%;border:1px solid var(--rule);background:#fff;
  color:var(--dim);font:600 10.5px/15px "IBM Plex Sans",system-ui,sans-serif;cursor:pointer;padding:0;
  vertical-align:1px;font-style:italic}
.info:hover{border-color:var(--faint);color:var(--ink)}
.chead.open .info{background:var(--accent);border-color:var(--accent);color:#fff}
.helpbox{font-size:12px;color:var(--dim);background:var(--card);border:1px solid var(--rule);
  border-radius:4px;padding:9px 12px;margin-top:-8px}
.cbody{padding:2px 8px 6px}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;padding:2px 13px 4px}
.srcline{padding:0 13px 11px;font-size:10.5px;color:var(--dim);
  border-top:1px solid var(--gridS);margin-top:2px;padding-top:8px}
.srcline a{color:var(--dim);text-decoration:none;border-bottom:1px dotted var(--gridS)}
.srcline a:hover{color:var(--ink);border-bottom-color:currentColor}
.srcinline{color:var(--faint)}
.srcinline a{color:var(--faint);text-decoration:none;border-bottom:1px dotted var(--gridS)}
.lg{display:inline-flex;align-items:center;gap:5px;font-size:12px;color:var(--dim);cursor:pointer;
  font-family:"IBM Plex Sans",system-ui,sans-serif;border:0;background:none;padding:0}
.lg i{width:12px;height:2.5px;border-radius:1px;display:inline-block;flex:none}
.lg[aria-pressed="false"]{opacity:.3}
.lg b{color:var(--ink);font-weight:600;font-variant-numeric:tabular-nums}
.lg em{font-style:normal;font-size:11.5px;color:var(--faint);font-variant-numeric:tabular-nums}
.lg em.up{color:var(--up)} .lg em.dn{color:var(--down)}
svg{display:block;width:100%;height:auto;font-size:11px}
.gl{stroke:var(--grid);stroke-width:1}
.glm{stroke:var(--gridS);stroke-width:1}
.ax{font-family:"IBM Plex Sans",system-ui,sans-serif;fill:#6B7380}
.tag{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:.95em;font-weight:600;fill:#fff}
.ln{fill:none;stroke-width:1.6;stroke-linejoin:round;stroke-linecap:round}
.zero{stroke:#B8BFC9;stroke-width:1;stroke-dasharray:3 3}
.cross{stroke:#9AA3AF;stroke-width:1;stroke-dasharray:2 2}
.hit{fill:transparent;cursor:crosshair}
.tip{position:fixed;pointer-events:none;background:#fff;border:1px solid var(--rule);border-radius:3px;
  box-shadow:0 4px 14px rgba(0,0,0,.10);padding:7px 9px;font-family:"IBM Plex Sans",system-ui,sans-serif;
  font-size:11px;z-index:99;display:none;min-width:150px}
.tip .d{color:var(--faint);margin-bottom:4px}
.tip .r{display:flex;justify-content:space-between;gap:12px}
.tip .r i{width:9px;height:2.5px;display:inline-block;margin-right:5px;vertical-align:middle}
.tip .r b{font-weight:600;font-variant-numeric:tabular-nums}

/* calendar */
.cal{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:900px){.cal{grid-template-columns:1fr}}
.evlist{max-height:340px;overflow-y:auto}
.ev{display:grid;grid-template-columns:50px 1fr 60px 60px 60px;gap:7px;padding:7px 13px;
  border-bottom:1px solid var(--gridS);align-items:center;cursor:pointer;font-size:12px}
.ev:hover{background:#F7F9FB}
.ev[aria-selected="true"]{background:#EEF3F9}
.ev .tm{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:10.5px;color:var(--faint)}
.ev .nm{display:flex;align-items:center;gap:6px}
.ev .nm b{font-weight:500}
.ev .v{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:11px;text-align:right;font-variant-numeric:tabular-nums}
.imp{width:6px;height:6px;border-radius:50%;flex:none}
.imp.High{background:#B3261E}.imp.Medium{background:#C2410C}
.imp.Low{background:#9AA3AF}.imp.Holiday{background:#6D28D9}
.evh{display:grid;grid-template-columns:50px 1fr 60px 60px 60px;gap:7px;padding:7px 13px;
  font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:9.5px;letter-spacing:.08em;text-transform:uppercase;
  color:var(--faint);border-bottom:1px solid var(--rule)}
.evh span:nth-child(3),.evh span:nth-child(4),.evh span:nth-child(5){text-align:right}
/* a release that has printed: its actual is the number that matters, so it is the
   only one in full ink. A row still awaiting its print is dimmed instead. */
.ev.done .av{color:var(--ink);font-weight:600}
.ev.done .tm{color:var(--dim)}
.ev.wait{opacity:.88}
.ev.wait .av{color:var(--faint)}
.ev .av{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:11px;text-align:right;font-variant-numeric:tabular-nums}
.ev.beat .av{color:var(--up)}
.ev.miss .av{color:var(--down)}
.daysep{padding:6px 13px;background:#F7F9FB;border-bottom:1px solid var(--gridS);
  font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:10px;letter-spacing:.08em;color:var(--dim)}
.daysep.past{background:#F1F3F6;color:var(--faint)}
.daysep.today{background:#EEF3F9;color:var(--accent);font-weight:600}
/* country code on a row in the all-economies view */
.ctag{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:9.5px;font-weight:600;letter-spacing:.03em;
  color:var(--dim);background:#EEF1F4;border-radius:2px;padding:1px 4px;flex:none}

/* PHONE: the calendar row carries five columns, and on a 390px screen the three
   value columns plus the time leave about 68px for the event name — enough to
   mangle "ECB President Lagarde Speech" into four lines. Below 700px the row
   becomes two lines: time and name on top, the three numbers beneath with their
   own labels, since the column headers are hidden at this width. */
@media(max-width:700px){
  .evh{grid-template-columns:46px 1fr}
  .evh span:nth-child(3),.evh span:nth-child(4),.evh span:nth-child(5){display:none}
  .ev{grid-template-columns:46px repeat(3,1fr);grid-template-rows:auto auto;
      row-gap:2px;column-gap:7px;padding:8px 13px}
  .ev>:nth-child(1){grid-column:1;grid-row:1}
  .ev>:nth-child(2){grid-column:2 / span 3;grid-row:1}
  .ev>:nth-child(3),.ev>:nth-child(4),.ev>:nth-child(5){grid-row:2;text-align:left}
  .ev>:nth-child(3){grid-column:2}
  .ev>:nth-child(4){grid-column:3}
  .ev>:nth-child(5){grid-column:4}
  .ev>:nth-child(3)::before{content:"act ";color:var(--faint);font-weight:400}
  .ev>:nth-child(4)::before{content:"fc ";color:var(--faint);font-weight:400}
  .ev>:nth-child(5)::before{content:"prev ";color:var(--faint);font-weight:400}
  .ev .nm b{white-space:normal}
  /* the event-history chart sits beside the list on a desktop and below it on a
     phone; 340px of list before it is most of a screen. */
  .evlist{max-height:260px}
}
/* snapshot banner: a published artifact can never refresh itself, and a dead
   Refresh button that silently does nothing is worse than no button at all. */
.snap{font-size:12px;color:var(--ink);font-weight:500}
.snap.old{display:inline-flex;padding:4px 9px;border-radius:3px;border:1px solid #E3A9A4;background:#FDF1F0;color:#8C2F28}

/* fedwatch */
.fw{display:grid;grid-template-columns:1fr;gap:10px;padding:4px 13px 12px}
@media(max-width:720px){.fw{grid-template-columns:1fr}}
.mt{border:1px solid var(--rule);border-radius:3px;padding:9px 11px}
.mt .dt{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:10.5px;color:var(--faint)}
.mt .hd{font-size:12.5px;font-weight:600;margin:1px 0 7px}
.pb{display:flex;height:9px;border-radius:2px;overflow:hidden;background:#EEF1F4;margin-bottom:6px}
.pb span{display:block}
.pk{display:flex;justify-content:space-between;font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:10.5px;color:var(--dim)}
.pk b{color:var(--ink);font-variant-numeric:tabular-nums}

.note{background:#FFF8ED;border-left:3px solid #C2410C;padding:10px 13px;font-size:12.5px;color:var(--dim);border-radius:2px}
.note b{color:var(--ink)}

.empty{padding:14px 10px;color:var(--faint);font-size:12px}
.hint{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:11px;color:var(--faint);padding:0 13px 8px}
/* CME-style fed funds table */
.cme{width:100%;border-collapse:collapse;font-size:12px}
.cme th{background:#F7F9FB;text-align:center;font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:9.5px;
  letter-spacing:.07em;text-transform:uppercase;color:var(--dim);font-weight:500;padding:6px 8px;
  border:1px solid var(--rule)}
.cme td{padding:6px 8px;border:1px solid var(--rule);text-align:center;
  font-family:"IBM Plex Sans",system-ui,sans-serif;font-variant-numeric:tabular-nums}
.cme td.lft{text-align:left;font-family:"IBM Plex Sans",sans-serif}
.cme tr.cur td{background:#FFFBEB}
.cme .hi{font-weight:600}
.fwbars{display:flex;align-items:flex-end;gap:8px;height:175px;padding:10px 16px 0}
.fwb{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:4px}
.fwb .pair{display:flex;align-items:flex-end;gap:2px;width:78%;justify-content:center}
.fwb .bar{width:46%;background:#1E5BA1;border-radius:2px 2px 0 0}
.fwb .bar.prev{background:#C8D4E0}
.fwb .dlt{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:9px;font-weight:600}
.fwb .pv{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:11px;font-weight:600}
.fwb .bl{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:9.5px;color:var(--dim)}
/* horizontal % bars for FX */
.hbars{padding:6px 13px 12px;display:flex;flex-direction:column;gap:3px}
.hb{display:grid;grid-template-columns:74px 1fr 58px;gap:8px;align-items:center;font-size:11.5px}
.hb .nm{font-family:"IBM Plex Sans",system-ui,sans-serif;color:var(--dim);text-align:right}
.hb .tr{position:relative;height:15px;background:linear-gradient(90deg,transparent 49.7%,#D7DCE3 49.7%,#D7DCE3 50.3%,transparent 50.3%)}
.hb .fill{position:absolute;top:2px;height:11px;border-radius:2px}
.hb .vv{font-family:"IBM Plex Sans",system-ui,sans-serif;font-variant-numeric:tabular-nums;font-weight:600}
footer{border-top:1px solid var(--rule);padding-top:12px;font-size:12px;color:var(--dim)}
</style>
"""
