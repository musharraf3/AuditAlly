"""CLI.

  python -m auditally prep --letter examples/letters/adr_home_health.json
  python -m auditally prep --letter <file> --html packet.html
  python -m auditally prep --letter <file> --live      # AI-drafted prose (needs key)
  python -m auditally list
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .checklists import assess
from .drafter import draft

ROOT = Path(__file__).resolve().parent.parent
LETTERS = ROOT / "examples" / "letters"


def cmd_prep(args: argparse.Namespace) -> int:
    letter_path = Path(args.letter)
    letter = json.loads(letter_path.read_text(encoding="utf-8"))
    files_path = (Path(args.files) if args.files
                  else letter_path.parent.parent / "files" / letter_path.name)
    files = json.loads(files_path.read_text(encoding="utf-8"))["claims"]
    as_of = args.as_of or letter["as_of"]

    packet = assess(letter, files, as_of)
    cover, notes, mode = draft(packet, letter["practice"], live=args.live)

    bar = "=" * 72
    print(bar)
    print(f"AuditAlly — {packet.audit_type} from {packet.auditor}")
    print(f"{letter['practice']}   |   received {packet.received}   due {packet.due}")
    clock = ("RESPONSE WINDOW CLOSED" if packet.overdue
             else f"{packet.days_remaining:.0f} days remaining")
    print(f"CLOCK (computed in code): {clock}")
    print(bar)
    print(f"\n{packet.complete_claims} of {len(packet.claims)} claims ready to send · "
          f"${packet.at_risk:,.2f} of ${packet.total_billed:,.2f} billed has documentation gaps\n")

    for c in packet.claims:
        mark = "READY" if c.complete else f"{len(c.missing)} MISSING"
        print(f"--- {c.claim_id} · {c.service_label} · ${c.billed_amount:,.2f} · {mark}")
        for d, _ in c.present:
            print(f"      have: {d}")
        for d, why in c.missing:
            print(f"      NEED: {d} — {why}")
        for r in c.risks:
            print(f"      !! {r}")
        print()

    print("BEFORE YOU SIGN:")
    for i, n in enumerate(notes, 1):
        print(f"  {i}. {n}")

    print(f"\nDRAFT COVER LETTER ({mode} mode):")
    print("-" * 72)
    print(cover)
    print("-" * 72)
    print("No packet has been submitted. A human reviews, corrects, signs, and submits.")

    if args.html:
        from .report import write_report
        path = write_report(packet, letter["practice"], cover, notes, mode, Path(args.html))
        print(f"wrote {path}")
    return 0


def cmd_list(_: argparse.Namespace) -> int:
    for p in sorted(LETTERS.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        print(f"{p.name}: {d.get('one_liner', '')}")
    return 0


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="auditally", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prep", help="Prepare an audit response packet")
    p.add_argument("--letter", required=True)
    p.add_argument("--files", default=None,
                   help="what the practice has on hand (defaults to examples/files/<same name>)")
    p.add_argument("--as-of", default=None, help="override today's date (ISO)")
    p.add_argument("--live", action="store_true",
                   help="send assessment facts to Anthropic for drafting; synthetic data only (needs ANTHROPIC_API_KEY)")
    p.add_argument("--html", default=None)
    p.set_defaults(func=cmd_prep)
    l = sub.add_parser("list", help="List bundled example audit letters")
    l.set_defaults(func=cmd_list)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
