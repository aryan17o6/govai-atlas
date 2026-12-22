"""Build a static, searchable website from the dataset (for GitHub Pages or any static host)."""

from __future__ import annotations

import html
import json
from pathlib import Path

from .build import is_genai
from .model import Record

COUNTRY_NAMES = {"US": "United States", "CA": "Canada", "NL": "Netherlands", "GB": "United Kingdom"}


def _compact(r: Record) -> dict:
    return {
        "i": r.id, "c": r.country, "n": r.name, "o": r.organisation, "s": r.status,
        "h": 1 if r.high_impact else 0, "g": 1 if is_genai(r) else 0, "l": r.level,
        "t": r.techniques[:80], "u": r.url, "d": r.description[:280], "y": r.started, "lang": r.language,
    }


def build_site(data_dir: str | Path = "data", out_dir: str | Path = "site") -> Path:
    data, out = Path(data_dir), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    records = [Record.from_dict(json.loads(x)) for x in (data / "records.jsonl").read_text("utf-8").splitlines() if x]
    summary = json.loads((data / "summary.json").read_text("utf-8"))
    sources = json.loads((data / "sources.json").read_text("utf-8"))
    (out / "records.json").write_text(json.dumps([_compact(r) for r in records], ensure_ascii=False,
                                                 separators=(",", ":")), "utf-8")
    for name in ("records.csv", "records.jsonl", "summary.json", "sources.json"):
        (out / name).write_bytes((data / name).read_bytes())
    (out / "index.html").write_text(_page(summary, sources), "utf-8")
    return out / "index.html"


def _page(summary: dict, sources: list[dict]) -> str:
    e = html.escape
    cards = []
    for code, c in summary["countries"].items():
        in_use = c.get("status_in_use", 0) + c.get("status_pilot", 0)
        cards.append(f"""<div class="card"><div class="cc">{e(COUNTRY_NAMES.get(code, code))}</div>
<div class="big">{c['total']:,}</div><div class="lbl">systems disclosed</div>
<dl><dt>In use or pilot</dt><dd>{in_use:,}</dd><dt>Labelled high-impact by the government</dt><dd>{c.get('high_impact', 0):,}</dd>
<dt>Mention generative AI or LLMs</dt><dd>{c.get('generative_ai', 0):,}</dd></dl></div>""")
    src_rows = "".join(
        f"<tr><td>{e(s['country'])}</td><td><a href=\"{e(s['home'])}\">{e(s['name'])}</a><br><small>{e(s['publisher'])}</small></td>"
        f"<td>{s['records']:,}</td><td>{e((s.get('fetched_at') or '')[:10])}{' · ' + e(s['state']) if s['state'] != 'ok' else ''}</td>"
        f"<td><a href=\"{e(s['licence_url'])}\">{e(s['licence'])}</a></td></tr>" for s in sources)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GovAI Atlas: where governments say they use AI</title>
<meta name="description" content="One open, searchable dataset of the AI and algorithmic systems that governments publicly disclose.">
<style>
:root{{--ink:#16202a;--muted:#5b6672;--line:#dde3e8;--bg:#f7f9fa;--accent:#0b6e4f;--warn:#a4441c}}
*{{box-sizing:border-box}}body{{margin:0;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:var(--bg)}}
main{{max-width:1100px;margin:0 auto;padding:32px 20px 60px}}h1{{font-size:2rem;margin:0 0 4px}}
.lead{{color:var(--muted);margin:0 0 24px;max-width:760px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px;margin-bottom:28px}}
.card{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px}}.cc{{font-weight:600}}
.big{{font-size:2.1rem;font-weight:700;line-height:1.1;margin-top:6px}}.lbl{{color:var(--muted);font-size:.85rem}}
dl{{display:grid;grid-template-columns:1fr auto;gap:2px 10px;margin:12px 0 0;font-size:.88rem}}dt{{color:var(--muted)}}dd{{margin:0;font-weight:600;text-align:right}}
.filters{{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:8px 0 12px}}
input[type=search]{{flex:1 1 280px;padding:10px 12px;border:1px solid var(--line);border-radius:8px;font:inherit}}
select{{padding:9px;border:1px solid var(--line);border-radius:8px;font:inherit;background:#fff}}
label.chk{{font-size:.9rem;color:var(--muted)}}#count{{color:var(--muted);font-size:.9rem;margin-bottom:8px}}
.item{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-bottom:8px}}
.item h3{{font-size:1rem;margin:0}}.meta{{color:var(--muted);font-size:.85rem}}.desc{{font-size:.92rem;margin-top:4px}}
.tag{{display:inline-block;font-size:.72rem;padding:1px 7px;border-radius:99px;border:1px solid var(--line);margin-left:6px;vertical-align:middle}}
.tag.hi{{border-color:var(--warn);color:var(--warn)}}.tag.g{{border-color:var(--accent);color:var(--accent)}}
button{{padding:9px 14px;border:1px solid var(--line);border-radius:8px;background:#fff;font:inherit;cursor:pointer}}
table{{width:100%;border-collapse:collapse;background:#fff;font-size:.88rem}}td,th{{border-bottom:1px solid var(--line);padding:8px;text-align:left;vertical-align:top}}
a{{color:var(--accent)}}footer{{color:var(--muted);font-size:.85rem;margin-top:28px}}
</style></head><body><main>
<h1>GovAI Atlas</h1>
<p class="lead">{summary['total']:,} AI and algorithmic systems that governments have published about themselves, from {len(summary['countries'])} national registers, in one searchable place.
Every entry comes from an official register and links back to it. Updated automatically every week.</p>
<div class="cards">{''.join(cards)}</div>
<h2>Search the systems</h2>
<div class="filters">
<input type="search" id="q" placeholder="Search, e.g. fraud, chatbot, police, benefits, facial" aria-label="Search">
<select id="country" aria-label="Country"><option value="">All countries</option>{''.join(f'<option value="{k}">{e(COUNTRY_NAMES.get(k, k))}</option>' for k in summary['countries'])}</select>
<select id="status" aria-label="Status"><option value="">Any status</option><option value="in_use">In use</option><option value="pilot">Pilot</option><option value="in_development">In development</option><option value="retired">Retired</option><option value="unknown">Not stated</option></select>
<label class="chk"><input type="checkbox" id="hi"> High-impact only</label>
<label class="chk"><input type="checkbox" id="gen"> Generative AI only</label>
</div>
<div id="count">Loading…</div><div id="list"></div><button id="more" hidden>Show more</button>
<h2>Sources</h2>
<table><thead><tr><th>Country</th><th>Register</th><th>Records</th><th>Last fetched</th><th>Licence</th></tr></thead><tbody>{src_rows}</tbody></table>
<footer><p>"High-impact" means the government itself labelled the system high-impact, impactful or high-risk; GovAI Atlas does not judge any system.
Dutch entries are shown in Dutch, as published. Contact email addresses are removed from all records.</p>
<p>GovAI Atlas is an independent project and is not affiliated with or endorsed by any government.
Data: <a href="records.csv">CSV</a> · <a href="records.jsonl">JSON Lines</a> · <a href="summary.json">summary</a> ·
<a href="https://github.com/aryan17o6/govai-atlas">code and methodology</a>. Generated {e(summary['generated_at'][:10])}.</p></footer>
</main>
<script>
const NAMES={json.dumps(COUNTRY_NAMES)};const ST={{in_use:"In use",pilot:"Pilot",in_development:"In development",retired:"Retired",unknown:"Status not stated"}};
let ALL=[],shown=0,hits=[];const $=id=>document.getElementById(id);
function esc(s){{return String(s||"").replace(/[&<>"]/g,c=>({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}})[c])}}
function run(){{const q=$("q").value.trim().toLowerCase().split(/\\s+/).filter(Boolean),c=$("country").value,s=$("status").value,h=$("hi").checked,g=$("gen").checked;
hits=ALL.filter(r=>(!c||r.c==c)&&(!s||r.s==s)&&(!h||r.h)&&(!g||r.g)&&q.every(w=>(r.n+" "+r.o+" "+r.d+" "+r.t).toLowerCase().includes(w)));
shown=0;$("list").innerHTML="";$("count").textContent=hits.length.toLocaleString()+" of "+ALL.length.toLocaleString()+" systems";more()}}
function more(){{const html=hits.slice(shown,shown+40).map(r=>`<div class="item"><h3>${{r.u?`<a href="${{esc(r.u)}}" rel="noopener">${{esc(r.n)}}</a>`:esc(r.n)}}
${{r.h?'<span class="tag hi">high-impact</span>':""}}${{r.g?'<span class="tag g">generative AI</span>':""}}</h3>
<div class="meta">${{esc(r.o)}} · ${{esc(NAMES[r.c]||r.c)}} · ${{ST[r.s]}}${{r.y?" · since "+esc(r.y):""}}${{r.lang!="en"?" · in "+esc(r.lang.toUpperCase()):""}}</div>
${{r.d?`<div class="desc">${{esc(r.d)}}${{r.d.length>=280?"…":""}}</div>`:""}}</div>`).join("");
$("list").insertAdjacentHTML("beforeend",html);shown+=40;$("more").hidden=shown>=hits.length}}
["q","country","status","hi","gen"].forEach(id=>$(id).addEventListener("input",run));$("more").onclick=more;
fetch("records.json").then(r=>r.json()).then(d=>{{ALL=d;run()}});
</script></body></html>
"""
