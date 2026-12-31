"""The demo page: a tear-off calendar leaf for each contract, beside the sentences that set the date."""
from datetime import date
from html import escape

CSS = """
*{box-sizing:border-box}body{margin:0;background:#dfeaf0;color:#14242e;font:17px/1.6 Seravek,'Gill Sans Nova',Ubuntu,Calibri,'DejaVu Sans',sans-serif}
main{max-width:980px;margin:auto;padding:52px 22px 76px}h1{font-size:clamp(33px,6.2vw,58px);line-height:1.06;letter-spacing:-.02em;margin:0 0 18px;max-width:15ch}h2{font-size:28px;margin:64px 0 8px}p{margin:0 0 16px;max-width:66ch}
.c{display:grid;grid-template-columns:220px minmax(0,1fr);gap:34px;margin:34px 0 46px;align-items:start}
.leaf{background:#fff;text-align:center;border-radius:4px;box-shadow:0 5px 0 -1px #f4f8fa,0 6px 0 #b9cbd5,0 11px 0 -1px #f4f8fa,0 12px 0 #b9cbd5}.leaf .m{background:#c62f2f;color:#fff;font-weight:700;padding:9px 6px;border-radius:4px 4px 0 0;font-size:18px}.leaf .d{font:700 104px/1.12 Georgia,'DejaVu Serif',serif}.leaf .y{padding:0 10px 16px;font-size:16px;line-height:1.35}.leaf.late .m{background:#5a6b75}.leaf.none .d{font-size:62px;line-height:1.95;color:#7b8d97}.leaf.none .m{background:#5a6b75}
h3{font-size:22px;margin:0 0 6px}.say{font-weight:700}q{display:block;background:#f2f7f9;border-radius:4px;padding:10px 14px;margin:0 0 12px;font:16px/1.55 Georgia,'DejaVu Serif',serif;quotes:none}q b{background:#ffe58f;font-weight:400}
.sum{font-variant-numeric:tabular-nums;margin-bottom:12px}
table{border-collapse:collapse;width:100%;max-width:760px;margin:18px 0}td,th{text-align:left;padding:10px 12px 10px 0;border-bottom:1px solid #a9bfcb;vertical-align:top}th{font-size:15px}td:nth-child(n+2),th:nth-child(n+2){text-align:right;width:23%}td:last-child{font-weight:700}.small{font-size:15px;color:#3f5461}
@media(max-width:700px){.c{grid-template-columns:minmax(0,1fr);gap:26px}.leaf{width:200px}}
"""


def leaf(r: dict) -> str:
    d = r["next_last_day"] if r["too_late"] else r["last_day"]
    if d:
        return f'<div class="leaf{" late" if r["too_late"] else ""}"><div class="m">{d:%B}</div><div class="d">{d.day}</div><div class="y">{d.year}<br>{"next" if r["too_late"] else "last"} {"last " if r["too_late"] else ""}day to cancel</div></div>'
    return '<div class="leaf none"><div class="m">No end date</div><div class="d">...</div><div class="y">runs until someone ends it</div></div>'


def page(d: list[dict], got: list[dict], today: date, m: dict) -> str:
    from .cli import answer, nice

    cards = []
    for x, r in zip(d, got):
        quotes = "".join(f"<q>{escape(s)}</q>" for s in dict.fromkeys(s for s in (r["end_sentence"], r["renew_sentence"], r["notice_sentence"]) if s))
        how = ""
        if r["last_day"]:
            step = f"{nice(r['start'])} + {r['length']} = {nice(r['end'])}. " if r["length"] else f"The first term ends on {nice(r['end'])}. "
            how = f'<p class="sum">{step}Then {r["notice"]} back{", and one day more to be safe" if r["length"] else ""} = {nice(r["last_day"])}.</p>'
        cards.append(f'<section class="c">{leaf(r)}<div><h3>{escape(x["title"])}</h3><p class="say">{escape(answer(r, today))}</p>{quotes}{how}</div></section>')
    s = m["score"]
    e, n, b = s["dated"], s["notice"], s["both"]
    row = lambda name, a, c, of: f"<tr><td>{name}</td><td>{100 * a / of:.0f}%</td><td>{100 * c / of:.0f}%</td></tr>"
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>renewdate: the last day to cancel</title><style>{CSS}</style><main>
<h1>When is the last day to cancel?</h1>
<p>Many contracts renew by themselves unless you say no in time. renewdate reads a contract, finds the sentences that matter and works out the last day to say no.</p>
<h2>Four made-up contracts</h2><p>Read as if today were {nice(today)}.</p>{''.join(cards)}
<h2>How often is it right?</h2>
<p>Tested on {m['contracts']} real contracts from {m['companies']} companies set aside before the rules were written. It was given the whole contract, and lawyers had marked the right answers.</p>
<table><tr><th></th><th>Simple rule</th><th>renewdate</th></tr>
{row(f"End date right ({e['contracts']} contracts)", e['simple_right'], e['right'], e['contracts'])}
{row(f"Notice period right ({n['contracts']} contracts)", n['simple_right'], n['right'], n['contracts'])}
{row(f"Both right, so the first last day to cancel is right too ({b['contracts']} contracts)", b['simple_right'], b['right'], b['contracts'])}</table>
<p>It gave a wrong end date for {e['wrong_date']} of the {e['contracts']} contracts, and none for {e['contracts'] - e['right'] - e['wrong_date']}. When it had no doubts, {e['no_doubt_right']} of {e['no_doubt']} end dates were right. That is why every answer comes with the sentence it was taken from.</p>
<p class="small">The simple rule takes the first sentence about the term and uses its last date, or adds its first length to the first date in the contract. For the notice period, it takes the last length in the first sentence with both “renew” and “notice”.</p>
<p class="small">This is a reading aid, not legal advice. No language model runs here: it is written rules in plain Python. Test data: CUAD v1 by The Atticus Project, CC BY 4.0. The contracts shown above are made up.</p>
</main></html>"""
