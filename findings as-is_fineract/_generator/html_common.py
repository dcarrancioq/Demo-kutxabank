"""Shared self-contained HTML shell (no external requests)."""
import json

CSS = """
:root{--bg:#f6f8fb;--card:#fff;--ink:#16202c;--muted:#5b6878;--line:#d5dce5;--acc:#1f5fa8;--acc2:#e9f1fb;
--crit:#8e1b1b;--high:#c0392b;--med:#d68910;--low:#2e86c1;--info:#7f8c8d;--ok:#1e8449}
*{box-sizing:border-box}body{margin:0;font:13px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{padding:14px 20px;background:#13294b;color:#fff}header h1{margin:0;font-size:19px}header p{margin:4px 0 0;color:#c9d6ea;font-size:12px}
main{padding:14px 20px}.stats{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:12px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 12px;min-width:120px}
.stat b{display:block;font-size:19px}.stat span{color:var(--muted);font-size:11px}
.tabs{display:flex;gap:4px;border-bottom:1px solid var(--line);margin:8px 0}.tabs button{border:1px solid var(--line);border-bottom:none;background:#eef2f7;padding:6px 12px;border-radius:6px 6px 0 0;cursor:pointer}
.tabs button.on{background:var(--card);font-weight:600}.panel{display:none}.panel.on{display:block}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:8px 0}input,select,button{font:inherit}
input[type=search],select{padding:5px 7px;border:1px solid var(--line);border-radius:6px;background:#fff}
.btn{padding:5px 10px;border:1px solid var(--line);border-radius:6px;background:#fff;cursor:pointer}.btn:hover{background:var(--acc2)}
table{border-collapse:collapse;width:100%;background:var(--card)}th,td{border-bottom:1px solid var(--line);padding:5px 7px;text-align:left;vertical-align:top}
th{background:#eef2f7;position:sticky;top:0;cursor:pointer;font-size:12px}tr:hover td{background:#f3f7fc}tr.sel td{background:#e1ecf9}
.wrap{max-height:62vh;overflow:auto;border:1px solid var(--line);border-radius:6px}
.sev{display:inline-block;padding:1px 6px;border-radius:10px;color:#fff;font-size:11px;font-weight:600}
.CRITICAL{background:var(--crit)}.HIGH{background:var(--high)}.MEDIUM{background:var(--med)}.LOW{background:var(--low)}.INFORMATIONAL{background:var(--info)}
.st{font-size:11px;padding:1px 5px;border-radius:4px;background:#eef2f7;border:1px solid var(--line)}
#detail{position:fixed;right:0;top:0;bottom:0;width:min(460px,100%);background:var(--card);border-left:1px solid var(--line);box-shadow:-4px 0 14px rgba(0,0,0,.08);padding:14px;overflow:auto;transform:translateX(105%);transition:transform .18s;z-index:20}
#detail.on{transform:none}#detail h3{margin:0 0 8px}#detail dl{display:grid;grid-template-columns:130px 1fr;gap:4px 8px;margin:0}#detail dt{color:var(--muted)}#detail dd{margin:0;word-break:break-word}
.muted{color:var(--muted)}a{color:var(--acc)}footer{padding:12px 20px;color:var(--muted);font-size:11px}
.pager{display:flex;gap:6px;align-items:center;margin:6px 0}
"""


def page(title, subtitle, body, data, script):
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>{CSS}</style></head><body>
<header><h1>{title}</h1><p>{subtitle}</p></header>
{body}
<script id="data" type="application/json">{json.dumps(data, ensure_ascii=False).replace("</", "<\\/")}</script>
<script>const DATA=JSON.parse(document.getElementById('data').textContent);
function esc(s){{return String(s==null?'':s).replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]))}}
{script}</script></body></html>"""
