"""The packet report — one page a practice manager can act on before lunch."""

from __future__ import annotations

import html
from pathlib import Path

from .checklists import PacketStatus

CSS = """
:root{--ink:#1a202c;--sub:#5a6472;--line:#e2e8f0;--brand:#0b6b52;--brand-lt:#e7f4ef;
--ok:#1a7f37;--ok-bg:#e8f5ec;--warn:#9a6700;--warn-bg:#fff8e5;--err:#b42318;--err-bg:#fdecea;
--chip:#eef2f7}
*{box-sizing:border-box;margin:0}
body{font-family:'Segoe UI',system-ui,Arial,sans-serif;color:var(--ink);background:#f5f7fa;
padding:26px;line-height:1.5}
.wrap{max-width:900px;margin:0 auto}
header{display:flex;align-items:baseline;gap:12px}
header h1{font-size:24px;color:var(--brand)}
header .tag{color:var(--sub);font-size:13px}
.clockbar{display:flex;gap:12px;align-items:center;margin:12px 0 4px}
.clock{font-family:Consolas,monospace;font-size:13px;padding:5px 12px;border-radius:999px;
background:var(--chip);font-weight:700}
.clock.warn{background:var(--warn-bg);color:var(--warn)}
.clock.err{background:var(--err-bg);color:var(--err)}
.grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin:12px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.stat h3{font-size:10.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--sub)}
.stat .n{font-size:23px;font-weight:800;margin-top:3px}
.stat.risk .n{color:var(--err)}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:12px 0;
box-shadow:0 1px 2px rgba(16,24,40,.04)}
.card h2{font-size:12.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--sub);margin-bottom:9px}
.badge{display:inline-block;font-size:10px;font-weight:700;letter-spacing:.04em;padding:2px 8px;
border-radius:999px;text-transform:uppercase}
.badge.code{background:#102a43;color:#fff}
.badge.ok{background:var(--ok-bg);color:var(--ok)}
.badge.err{background:var(--err-bg);color:var(--err)}
.claim{border:1px solid var(--line);border-radius:9px;padding:11px 13px;margin:8px 0}
.claim.gap{border-left:4px solid var(--err);background:#fffafa}
.claim.ok{border-left:4px solid var(--ok)}
.claim .head{display:flex;justify-content:space-between;gap:10px;align-items:baseline;flex-wrap:wrap}
.claim .cid{font-family:Consolas,monospace;font-weight:700}
.doc{font-size:12.5px;margin:3px 0 0 2px}
.doc .k{font-family:Consolas,monospace}
.doc.have{color:var(--ok)}
.doc.need{color:var(--err);font-weight:600}
.doc .why{color:var(--sub);font-weight:400}
.risk{background:var(--warn-bg);border-left:3px solid var(--warn);border-radius:5px;
padding:5px 9px;font-size:12px;margin-top:5px}
pre.letter{background:#fdfdfb;border:1px solid var(--line);border-radius:9px;padding:14px 16px;
font-family:Consolas,'Courier New',monospace;font-size:12px;white-space:pre-wrap;line-height:1.55}
.notes li{margin:5px 0 5px 2px;font-size:13px}
.hitl{background:var(--brand-lt);border:1.5px solid var(--brand);color:var(--brand);
border-radius:10px;padding:11px 15px;font-weight:600;font-size:13px;margin:12px 0}
footer{color:var(--sub);font-size:11.5px;margin-top:16px;border-top:1px solid var(--line);padding-top:10px}
"""


def _e(t) -> str:
    return html.escape(str(t))


def render(p: PacketStatus, practice: str, letter: str, notes: list[str], mode: str) -> str:
    cls = "err" if p.overdue else ("warn" if p.days_remaining <= 10 else "")
    clock = ("RESPONSE WINDOW CLOSED" if p.overdue
             else f"{p.days_remaining:.0f} days remaining")

    claims_html = []
    for c in p.claims:
        docs = "".join(
            f'<div class="doc have">✓ <span class="k">{_e(d)}</span> '
            f'<span class="why">— {_e(w)}</span></div>' for d, w in c.present)
        docs += "".join(
            f'<div class="doc need">✗ <span class="k">{_e(d)}</span> '
            f'<span class="why">— {_e(w)}</span></div>' for d, w in c.missing)
        risks = "".join(f'<div class="risk">⚠ {_e(r)}</div>' for r in c.risks)
        if c.complete:
            badge = '<span class="badge ok">complete</span>'
        elif c.missing:
            badge = (f'<span class="badge err">{len(c.missing)} missing</span>'
                     + (f' <span class="badge err">{len(c.risks)} to fix</span>'
                        if c.risks else ""))
        else:
            badge = f'<span class="badge err">{len(c.risks)} to fix before sending</span>'
        claims_html.append(
            f'<div class="claim {"ok" if c.complete else "gap"}">'
            f'<div class="head"><span><span class="cid">{_e(c.claim_id)}</span> — '
            f'{_e(c.service_label)}</span><span>${c.billed_amount:,.2f} {badge}</span></div>'
            f'{docs}{risks}</div>')

    notes_html = "".join(f"<li>{_e(n)}</li>" for n in notes)

    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>AuditAlly — {_e(p.audit_type)}</title><style>{CSS}</style></head><body><div class="wrap">
<header><h1>AuditAlly</h1><span class="tag">audit response packet · {_e(practice)} ·
{_e(p.audit_type)} from {_e(p.auditor)}</span></header>
<div class="clockbar"><span class="clock {cls}">received {_e(p.received)} · due {_e(p.due)} ·
{clock}</span><span class="badge code">clock computed in code</span></div>

<div class="grid">
<div class="stat"><h3>Claims requested</h3><div class="n">{len(p.claims)}</div></div>
<div class="stat"><h3>Ready to send</h3><div class="n">{p.complete_claims} of {len(p.claims)}</div></div>
<div class="stat risk"><h3>Billed $ with gaps</h3><div class="n">${p.at_risk:,.0f}</div></div>
</div>

<div class="hitl">Human in the loop by design: this packet is a draft. A person verifies every
document against the record, resolves each gap, and signs. AuditAlly transmits nothing.</div>

<div class="card"><h2>Claim-by-claim checklist <span class="badge code">computed in code — not by AI</span></h2>
{''.join(claims_html)}</div>

<div class="card"><h2>What to do before you sign</h2><ol class="notes">{notes_html}</ol></div>

<div class="card"><h2>Draft cover letter <span class="badge code">{_e(mode)} mode</span></h2>
<pre class="letter">{_e(letter)}</pre></div>

<footer>Checklists are simplified plain-language summaries of commonly requested documentation,
for demonstration only — not a compliance manual, not legal advice, and not a substitute for the
contractor's own request letter. All patients, claims, and practices in this demo are synthetic.
AuditAlly never creates clinical content and never submits anything.</footer>
</div></body></html>"""


def write_report(p: PacketStatus, practice: str, letter: str, notes: list[str],
                 mode: str, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(p, practice, letter, notes, mode), encoding="utf-8")
    return out
