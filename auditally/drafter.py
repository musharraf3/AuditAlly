"""The drafting layer — and the human-in-the-loop contract.

Two modes, same output shape:

  template  (default, no key, no cost) — a deterministic cover letter and
            per-claim narrative assembled from the code findings.
  live      (--live, needs ANTHROPIC_API_KEY) — the same findings handed to
            a model that writes the narrative in better prose.

In BOTH modes the rules are identical:
  * the model never sees or invents a date, an amount, or a document status;
    every fact in the letter comes from the deterministic assessment
  * every output is stamped DRAFT and carries a sign-off block
  * nothing is transmitted anywhere — the tool writes files to your disk

That last point matters more than any feature: this software does not
submit anything to any auditor. It prepares a packet for a person to check,
correct, sign, and send.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

from .checklists import PacketStatus

API_URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-haiku-4-5-20251001"

SYSTEM = """You draft cover letters for medical practices responding to a Medicare \
documentation audit (ADR, TPE, or pre-payment review). You are writing for a human \
compliance reviewer who will edit, verify, and sign before anything is sent.

Hard rules:
1. Use ONLY the facts in the assessment provided. Never state a date, dollar amount, \
document name, or claim status that is not in it. If something is missing from the \
assessment, do not mention it.
2. Never assert that a claim is compliant or that documentation is sufficient. That \
is the reviewer's and the auditor's judgment, not yours. Describe what is enclosed.
3. Professional, plain, and brief. No legal argument, no appeal language, no promises \
about outcomes.
4. Never suggest creating, backdating, or altering any document. If a document is \
missing or unsigned, the only acceptable guidance is to obtain the legitimate record \
or to disclose its absence.

Respond with ONLY JSON: {"cover_letter": str, "reviewer_notes": [str]}"""

DISCLAIMER = ("DRAFT — FOR HUMAN REVIEW. Prepared by AuditAlly from the practice's own "
              "records. Verify every statement against the source documents before "
              "signing. This tool submits nothing and gives no legal advice.")


def _facts(packet: PacketStatus, practice: str) -> dict:
    return {
        "practice": practice,
        "audit_type": packet.audit_type,
        "auditor": packet.auditor,
        "received_date": packet.received,
        "response_due": packet.due,
        "days_remaining": packet.days_remaining,
        "claims": [
            {
                "claim_id": c.claim_id,
                "service": c.service_label,
                "billed_amount": c.billed_amount,
                "documents_enclosed": [d for d, _ in c.present],
                "documents_missing": [d for d, _ in c.missing],
                "flags": c.risks,
            }
            for c in packet.claims
        ],
    }


def _template_letter(packet: PacketStatus, practice: str) -> tuple[str, list[str]]:
    enclosed = sum(len(c.present) for c in packet.claims)
    lines = [
        f"{practice}",
        "",
        f"RE: Response to {packet.audit_type} — {packet.auditor}",
        f"Request received: {packet.received}    Response due: {packet.due}",
        "",
        "To the reviewer:",
        "",
        f"Enclosed is our response to the above request, covering "
        f"{len(packet.claims)} claim(s). We are providing {enclosed} document(s) "
        f"from the patients' medical records, organized by claim and labeled with "
        f"the claim identifier.",
        "",
        "Claims and enclosures:",
    ]
    for c in packet.claims:
        lines.append(f"  {c.claim_id} — {c.service_label} (billed ${c.billed_amount:,.2f})")
        for d, _ in c.present:
            lines.append(f"      enclosed: {d}")
        for d, _ in c.missing:
            lines.append(f"      NOT ENCLOSED — reviewer to resolve: {d}")
    lines += [
        "",
        "Please contact the undersigned with any questions about the enclosed records.",
        "",
        "Sincerely,",
        "",
        "_______________________________        ____________",
        "Authorized representative                Date",
        "",
        DISCLAIMER,
    ]

    notes = []
    if packet.overdue:
        notes.append("The response window has passed. Contact the contractor before "
                     "sending; late submissions are handled case by case and a call "
                     "on the record helps.")
    elif packet.days_remaining <= 10:
        notes.append(f"Only {packet.days_remaining:.0f} days remain. Prioritize the "
                     "incomplete claims below or submit what is complete and note "
                     "what is following.")
    for c in packet.claims:
        for doc, why in c.missing:
            notes.append(f"{c.claim_id}: obtain '{doc}' — {why}. If it does not exist, "
                         "do not create it; disclose the gap and let the reviewer rule.")
        for r in c.risks:
            notes.append(f"{c.claim_id}: {r}")
    if not notes:
        notes.append("Every checklist item is present and signed. Verify the documents "
                     "match the billed dates of service, then sign and send.")
    return "\n".join(lines), notes


def _post(payload: dict) -> dict:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY not set — omit --live for template mode.")
    req = urllib.request.Request(
        API_URL, data=json.dumps(payload).encode("utf-8"),
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"API error {e.code}: "
                           f"{e.read().decode('utf-8', 'replace')[:200]}") from e


def draft(packet: PacketStatus, practice: str, live: bool = False) -> tuple[str, list[str], str]:
    """Returns (cover_letter, reviewer_notes, mode)."""
    if not live:
        letter, notes = _template_letter(packet, practice)
        return letter, notes, "template"

    facts = _facts(packet, practice)
    data = _post({
        "model": MODEL, "max_tokens": 1800, "system": SYSTEM,
        "messages": [{"role": "user", "content":
                      "ASSESSMENT (the only facts you may use):\n"
                      + json.dumps(facts, indent=2)
                      + "\n\nDraft the cover letter and the reviewer notes."}],
    })
    text = next(b["text"] for b in data["content"] if b.get("type") == "text")
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    obj = json.loads(text[text.find("{"):]) if not text.startswith("{") else json.loads(text)
    letter = obj["cover_letter"].rstrip() + "\n\n" + DISCLAIMER
    return letter, list(obj.get("reviewer_notes", [])), "live"
