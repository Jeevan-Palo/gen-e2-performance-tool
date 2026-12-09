"""PALO IT document theme shared by every generated HTML page (report, test plan, client pack).
Adapted from the PALO IT template of the perf-html-presentation skill for long-form documents, not slides.
Logos are inline SVG so each file stays self-contained; fonts load from Google Fonts with a system fallback offline.
"""
import html

FONTS = ("<link rel='preconnect' href='https://fonts.googleapis.com'><link rel='preconnect' href='https://fonts.gstatic.com' crossorigin>"
         "<link rel='stylesheet' href='https://fonts.googleapis.com/css2?family=Montserrat:wght@500;600;700;800&family=Open+Sans:wght@400;600;700&display=swap'>")

P_ICON = ("<svg class='p-icon' viewBox='0 0 948 1354' xmlns='http://www.w3.org/2000/svg' aria-hidden='true' focusable='false'>"
          "<path fill='currentColor' d='M474.143 0 101.721 0C45.6705 0 0.138396 45.5254 0.138396 101.567 0.138396 152.351 37.3668 194.417 86.082 201.889 91.2027 202.719 96.4617 202.996 101.859 202.996L474.281 202.996C623.887 202.996 745.121 324.351 745.121 473.796 745.121 623.241 623.887 744.596 474.281 744.596L101.721 744.596C96.3233 744.596 91.0643 745.011 85.9436 745.842 37.3668 753.452 0 795.38 0 846.164L0 1252.43C0 1308.47 45.5321 1354 101.582 1354 157.633 1354 203.165 1308.47 203.165 1252.43L203.165 947.731 474.005 947.731C735.849 947.731 948.009 735.602 948.009 473.796 948.009 211.991 735.987 0 474.143 0Z'/></svg>")

# Colour wordmark: P green, A bright green, L yellow, O orange; "IT" follows currentColor so it stays readable on dark and light.
WORDMARK = ("<svg class='wordmark' viewBox='0 0 210 50' xmlns='http://www.w3.org/2000/svg' role='img' aria-label='PALO IT'>"
            "<path fill='#008F68' d='M17.8.5H4.3c-2,0-3.7,1.7-3.6,3.7,0,1.8,1.3,3.3,3.1,3.6.2,0,.4,0,.6,0h13.5c5.4,0,9.8,4.4,9.8,9.8,0,5.4-4.4,9.8-9.8,9.8H4.3c-.2,0-.4,0-.6,0-1.8.3-3.2,1.9-3.1,3.7v14.7c.1,2,1.8,3.6,3.9,3.5,1.9,0,3.4-1.6,3.5-3.5v-11h9.8c9.5,0,17.1-7.7,17.1-17.2,0-9.5-7.7-17.1-17.1-17.1h0Z'/>"
            "<path fill='#46C864' d='M78.5,48.9h0c1.3-.9,2-2.5,1.6-4h0c0,0,0-.2,0-.3h0c0-.1,0-.3,0-.3L60.6,3c-.1-.4-.3-.8-.6-1.1h0c0,0,0-.2,0-.2h0c0,0,0-.2,0-.2h-.1c0-.1-.1-.2-.1-.2h-.2c0-.1-.1-.2-.1-.2h-.2c0-.1-.2-.2-.2-.2h-.1s-.2-.1-.2-.1h-.2c0,0,0,0,0,0-.8-.2-1.7-.2-2.4.1h-.3c0,.1-.3.3-.3.3h0l-.2.2h-.2c0,.1,0,.2,0,.2h-.1c-.3.4-.5.8-.7,1.2l-19.3,41.2c-.8,1.4-.7,3.1.4,4.3h0c0,0,.1.2.1.2h.1c0,.1.1.2.1.2h.2c0,.1,0,.2,0,.2h.2c0,.1.2.2.2.2h.1c0,0,.2.1.2.1h.2c0,0,0,0,0,0,1.5.5,3.2,0,4.1-1.4h0l.2-.3h0c0-.1,0-.2,0-.2L57.1,12.9l15.9,34.1c.5,1.5,1.9,2.5,3.5,2.5h1.2c0,0,.2-.3.2-.3h.1s.1-.1.1-.1l.2-.2Z'/>"
            "<path fill='#FFD23C' d='M117,42.2h-21V4.2c-.1-2-1.8-3.6-3.9-3.5-1.9,0-3.4,1.6-3.5,3.5v41.8c0,2,1.6,3.5,3.5,3.5h24.8c2,0,3.5-1.6,3.6-3.5,0,0,0,0,0,0v-.3c0-2-1.5-3.6-3.5-3.6,0,0,0,0,0,0Z'/>"
            "<path fill='#FF9132' d='M146,7.8c9.5,0,17.2,7.6,17.2,17.1,0,9.5-7.6,17.2-17.1,17.2s-17.2-7.6-17.2-17.1c0,0,0,0,0,0,0-9.5,7.7-17.1,17.1-17.2M146,.5c-13.5,0-24.5,11-24.5,24.5,0,13.5,11,24.5,24.5,24.5,13.5,0,24.5-11,24.5-24.5,0-13.5-11-24.5-24.5-24.5,0,0,0,0,0,0Z'/>"
            "<path fill='currentColor' d='M181.9.5h-.4c-1,0-1.8,1-1.7,2v20.5c0,1,.6,1.9,1.7,2h.4c1,0,1.8-1,1.7-2V2.5c0-1-.7-1.9-1.7-2Z'/>"
            "<path fill='currentColor' d='M207.4.5h-15.7c-1,0-1.9.6-2,1.7v.3c0,1,1,1.8,2,1.7h5.7v18.8c0,1,.6,1.9,1.7,2h.4c1,0,1.8-1,1.7-2V4.2h6.2c1,0,1.9-.6,2-1.7v-.4c0-1-1-1.7-2-1.7Z'/></svg>")

# Chart series colours from the PALO IT accent palette, in an order that keeps neighbours distinct.
PAL = ["#008F68", "#5157DD", "#FF9132", "#37B2EF", "#15C4CD", "#46C864"]

CSS = """
:root{--palo-green:#008F68;--palo-dark:#191919;--palo-mint:#EFFEF9;--accent-green:#00A378;--accent-bright:#46C864;--accent-blue:#37B2EF;--accent-purple:#5157DD;--accent-yellow:#FFD23C;--accent-orange:#FF9132;
--font-heading:Montserrat,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;--font-body:"Open Sans",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
--bg:#fff;--fg:#191919;--mut:#5a6460;--line:#d6e6df;--card:#f4fbf8;--ok:#1e7a46;--okbg:#e6f4ec;--warn:#8a5a00;--warnbg:#fff3d6;--bad:#a3262a;--badbg:#fde8e8;--acc:#00755A}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 var(--font-body)}
h1,h2,h3,.kpis b,.verdict .big,th,.meta b{font-family:var(--font-heading)}
.hero{background:var(--palo-dark);color:#fff;position:relative}.hero::after{content:"";display:block;height:5px;background:linear-gradient(90deg,#008F68 0 25%,#46C864 25% 50%,#FFD23C 50% 75%,#FF9132 75%)}
.hero-in{max-width:1020px;margin:0 auto;padding:26px 24px 30px}.hero .wordmark{height:30px;width:auto;color:#d8d8d4;display:block;margin-bottom:22px}
.hero .eyebrow{font-family:var(--font-heading);font-weight:600;font-size:12px;letter-spacing:.15em;text-transform:uppercase;color:var(--accent-bright);margin:0 0 6px}
.hero h1{font-size:30px;font-weight:700;line-height:1.2;margin:0;color:#fff}.hero .sub{margin:8px 0 0;color:rgba(255,255,255,.74);font-size:15px}.hero a{color:#9ee6c4}
main{max-width:1020px;margin:0 auto;padding:28px 24px 48px}h1{font-size:26px;font-weight:700;margin:0 0 4px}h3{font-size:15px;font-weight:600;color:var(--acc);margin:18px 0 6px}
h2{font-size:20px;font-weight:700;margin:38px 0 12px;padding-bottom:8px;border-bottom:2px solid var(--line)}h2::before{content:"";display:inline-block;width:10px;height:10px;border-radius:2px;background:var(--palo-green);margin-right:10px;vertical-align:2px}
.muted{color:var(--mut);font-size:13px}.meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:0 0 16px}
.meta div{background:var(--palo-mint);border:1px solid var(--line);border-left:3px solid var(--palo-green);border-radius:10px;padding:10px 12px;overflow-wrap:anywhere}.meta b{display:block;font-size:11px;color:var(--acc);font-weight:600;text-transform:uppercase;letter-spacing:.08em}
.banner{border-radius:12px;padding:14px 16px;margin:18px 0;border:1px solid;font-size:16px}.banner.ok{background:var(--okbg);border-color:var(--ok);color:var(--ok)}.banner.warn{background:var(--warnbg);border-color:var(--warn);color:var(--warn)}.banner.bad{background:var(--badbg);border-color:var(--bad);color:var(--bad)}
.banner small{display:block;color:var(--fg);font-size:14px;margin-top:4px}
table{width:100%;border-collapse:collapse;margin:8px 0;font-size:14px}td:first-child{white-space:nowrap}th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{background:var(--palo-mint);font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.06em;color:var(--acc);border-bottom:2px solid var(--palo-green)}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}.pill{display:inline-block;padding:2px 10px;border-radius:99px;font-size:12px;font-weight:600;white-space:nowrap}
.pill.met{background:var(--okbg);color:var(--ok)}.pill.notmet{background:var(--badbg);color:var(--bad)}.pill.nm{background:var(--warnbg);color:var(--warn)}.pill.def{background:#e9edeb;color:var(--mut)}
.chart{width:100%;height:auto}.chart .lbl{font-size:13px;fill:var(--fg);font-weight:600}.chart .val{font-size:11px;fill:var(--mut)}.chart .ax{font-size:11px;fill:var(--mut)}.chart .b95{fill:#008F68}.chart .b99{fill:#8fd9c0}.chart .tgt{stroke:#a3262a;stroke-width:2;stroke-dasharray:3 2}.chart .bbad{fill:#a3262a}
.legend .sw{display:inline-block;width:11px;height:11px;border-radius:2px;margin:0 4px 0 12px;vertical-align:-1px}.sw.b95{background:#008F68}.sw.b99{background:#8fd9c0}.sw.tg{background:#a3262a}
ul{margin:6px 0 6px 20px;padding:0}li{margin:3px 0}details{margin:8px 0}summary{cursor:pointer;color:var(--acc);font-weight:600}code{font:12px ui-monospace,Menlo,Consolas,monospace;background:var(--palo-mint);padding:1px 5px;border-radius:4px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}.kpis div{background:var(--palo-mint);border:1px solid var(--line);border-radius:12px;padding:12px 14px}.kpis b{display:block;font-size:22px;font-weight:800;color:var(--palo-green)}.kpis span{font-size:12px;color:var(--mut)}
a{color:var(--acc)}:focus-visible{outline:3px solid var(--accent-blue);outline-offset:2px}footer{margin-top:40px;color:var(--mut);font-size:12px;border-top:1px solid var(--line);padding-top:12px}
.banner b{font-size:18px}.findings{border:1px solid var(--bad);border-left:6px solid var(--bad);background:var(--badbg);border-radius:10px;padding:10px 16px;margin:14px 0}.findings h3{margin:4px 0 6px;color:var(--bad)}
.recs{border:1px solid var(--line);border-left:6px solid var(--palo-green);background:var(--palo-mint);border-radius:10px;padding:10px 16px 10px 36px;margin:10px 0}.recs li{margin:5px 0}
tr.rbad td{background:var(--badbg)}tr.rwarn td{background:#fffaf0}tr.rok td{background:#f3faf6}.over{color:var(--bad);font-weight:700}
.verdict{display:flex;gap:16px;align-items:center;border-radius:14px;padding:16px 18px;margin:18px 0;border:2px solid}.verdict .big{font-size:28px;font-weight:800;letter-spacing:.04em;padding:6px 16px;border-radius:10px;color:#fff;white-space:nowrap}
.verdict.ok{border-color:var(--ok);background:var(--okbg)}.verdict.ok .big{background:var(--ok)}.verdict.warn{border-color:var(--warn);background:var(--warnbg)}.verdict.warn .big{background:var(--warn)}.verdict.bad{border-color:var(--bad);background:var(--badbg)}.verdict.bad .big{background:var(--bad)}
.verdict p{margin:2px 0}.verdict .q{font-weight:700;font-size:16px}@media (max-width:600px){.verdict{flex-direction:column;align-items:flex-start}.hero h1{font-size:24px}}
.wrap{overflow-x:auto}hr{border:0;border-top:1px solid var(--line);margin:24px 0}ol{margin:6px 0 6px 22px}
.brand-foot{max-width:1020px;margin:0 auto;padding:14px 24px 28px;display:flex;align-items:center;gap:10px;color:var(--mut);font-size:12px;font-family:var(--font-heading);letter-spacing:.08em}.brand-foot .p-icon{width:16px;height:auto;color:var(--palo-green)}
@media print{main{padding:16px 0 0}.hero-in,.brand-foot{padding-left:0;padding-right:0}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}details{display:block}details>summary{display:none}h2,h3{break-after:avoid}table,.kpis,.findings,.verdict,.recs{break-inside:avoid}}
"""

def esc(x):
    return html.escape("" if x is None else str(x))

def doc_start(title, heading, sub="", eyebrow="Performance testing", css=CSS):
    """Opening of a branded page up to and including <main>. `sub` is trusted HTML (callers escape their values)."""
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{esc(title)}</title>{FONTS}<style>{css}</style></head><body>"
            f"<header class='hero'><div class='hero-in'>{WORDMARK}<p class='eyebrow'>{esc(eyebrow)}</p><h1>{esc(heading)}</h1>"
            + (f"<p class='sub'>{sub}</p>" if sub else "") + "</div></header><main>")

def doc_end():
    return f"</main><div class='brand-foot'>{P_ICON}<span>PALO IT</span></div></body></html>"

def page(title, heading, body, sub="", eyebrow="Performance testing", css=CSS):
    return doc_start(title, heading, sub, eyebrow, css) + body + doc_end()
