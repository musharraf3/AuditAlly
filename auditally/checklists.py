"""Documentation checklists per service type, and the deterministic checks.

The checklist knowledge here is the plain-language shape of what Medicare
reviewers ask for — simplified for demonstration, not a compliance manual.
Everything in this module is code: dates, completeness, and risk flags are
never delegated to a model.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

RESPONSE_DAYS = 45  # ADR / WISeR post-service documentation window

CHECKLISTS: dict[str, list[tuple[str, str]]] = {
    # service_type -> [(doc_key, why the reviewer wants it)]
    "home_health": [
        ("physician_certification", "certifies homebound status and skilled need"),
        ("face_to_face_note", "the encounter that supports the certification"),
        ("plan_of_care_485", "signed plan of care covering the billed period"),
        ("visit_notes", "the visits actually billed, each note signed and dated"),
    ],
    "snf_stay": [
        ("hospital_discharge_summary", "establishes the qualifying stay context"),
        ("physician_certification", "certifies daily skilled need"),
        ("therapy_notes", "daily skilled services matching billed days"),
        ("mds_assessment", "supports the billed assessment level"),
    ],
    "dme_wheelchair": [
        ("standard_written_order", "the order predating delivery"),
        ("face_to_face_mobility_exam", "the exam supporting medical necessity"),
        ("home_assessment", "supports in-home use of the equipment"),
        ("proof_of_delivery", "signed delivery ticket for the billed item"),
    ],
    "em_high_level": [
        ("visit_note", "the note for the billed encounter, signed and dated"),
        ("problem_list_and_history", "supports the complexity billed"),
        ("orders_and_results", "work actually ordered/reviewed that day"),
    ],
    "skin_substitute": [
        ("wound_measurements", "serial measurements supporting continued use"),
        ("failed_conservative_care", "what was tried before, and for how long"),
        ("physician_order", "order for the specific product and applications"),
        ("application_notes", "each billed application documented"),
    ],
}


@dataclass
class ClaimStatus:
    claim_id: str
    service_type: str
    service_label: str
    billed_amount: float
    present: list[tuple[str, str]] = field(default_factory=list)
    missing: list[tuple[str, str]] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        # An unsigned or out-of-period document is not "present" in any way the
        # reviewer will credit, so open risks block readiness just as gaps do.
        return not self.missing and not self.risks


@dataclass
class PacketStatus:
    audit_type: str
    auditor: str
    received: str
    due: str
    days_remaining: float
    overdue: bool
    claims: list[ClaimStatus] = field(default_factory=list)

    @property
    def complete_claims(self) -> int:
        return sum(1 for c in self.claims if c.complete)

    @property
    def total_billed(self) -> float:
        return sum(c.billed_amount for c in self.claims)

    @property
    def at_risk(self) -> float:
        return sum(c.billed_amount for c in self.claims if not c.complete)


def _parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


def assess(letter: dict, files: dict, as_of: str) -> PacketStatus:
    received = _parse(letter["received_date"])
    due = received + timedelta(days=RESPONSE_DAYS)
    now = _parse(as_of)
    remaining = (due - now).total_seconds() / 86400

    packet = PacketStatus(
        audit_type=letter["audit_type"], auditor=letter["auditor"],
        received=letter["received_date"], due=due.date().isoformat(),
        days_remaining=round(remaining, 1), overdue=remaining < 0)

    for claim in letter["claims"]:
        stype = claim["service_type"]
        have = files.get(claim["claim_id"], {})
        status = ClaimStatus(claim_id=claim["claim_id"], service_type=stype,
                             service_label=claim["service_label"],
                             billed_amount=claim["billed_amount"])
        if stype not in CHECKLISTS:
            status.risks.append("No checklist for this service type; review manually before submission")
        for doc_key, why in CHECKLISTS.get(stype, []):
            meta = have.get(doc_key)
            if meta is None:
                status.missing.append((doc_key, why))
                continue
            status.present.append((doc_key, why))
            if not meta.get("signed", True):
                status.risks.append(f"{doc_key}: present but UNSIGNED — reviewers "
                                    "treat unsigned notes as absent; get it signed "
                                    "and dated before submission")
            if meta.get("date_outside_period"):
                status.risks.append(f"{doc_key}: document date falls outside the "
                                    "billed period — attach an explanation or the "
                                    "correct-period record")
        packet.claims.append(status)
    return packet
