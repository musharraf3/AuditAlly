"""AuditAlly — a human-in-the-loop audit-response assistant for providers.

An audit letter arrives (ADR, TPE round, WISeR pre-payment review) and a
45-day clock starts. AuditAlly reads the letter, builds the documentation
checklist for every claim, checks what the practice has against what the
auditor needs, flags the gaps and risks, and drafts the cover letter —
which a human reviews and signs, because nothing leaves the office
without a person deciding it should.

Code computes; AI drafts; a human signs. In that order, always.
"""

__version__ = "0.1.0"
