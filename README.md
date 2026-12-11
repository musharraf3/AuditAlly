# AuditAlly — a human-in-the-loop audit response assistant for providers

**An audit letter arrives and a 45-day clock starts. AuditAlly reads the request, builds the documentation checklist for every claim, checks it against what the practice actually has, flags the gaps and the quiet killers (unsigned notes, out-of-period dates), and drafts the cover letter — for a human to verify, correct, and sign. It does not submit the packet.**

100% Python standard library · works with no API key · MIT

---

## Who this is for

The person in a small practice, agency, or supplier who opens the mail. Not a compliance department with a vendor contract — the office manager at a home health agency with three episodes under review, or the DME supplier in round two of Targeted Probe and Educate who has 5 days left and isn't sure which of the four required documents is actually in each file.

Audit volume is rising and the mechanics are tightening. Additional Documentation Requests give providers [45 calendar days to respond](https://www.cms.gov/data-research/monitoring-programs/medicare-fee-service-compliance-programs/medical-review-education/additional-documentation-request). TPE runs [up to three rounds of review and education](https://www.wachler.com/practice-areas/healthcare-audit-lawyers/targeted-probe-and-educate-tpe-audits-and-tpe-audit-appeals/). Under the [WISeR model](https://www.cms.gov/priorities/innovation/files/wiser-provider-supplier-guide.pdf), post-service pre-payment review gives providers 45 days to produce documentation and the reviewer 3 days to decide, with more real-time determinations expected through 2027. The documentation was always required; what's changing is how often someone asks to see it, and how quickly.

Nobody loses these reviews because the care was wrong. They lose because a face-to-face note is in a different system, a certification never got signed, or nobody noticed the clock until day 40.

## What it does

```bash
git clone https://github.com/musharraf3/auditally.git
cd auditally

python -m auditally list
python -m auditally prep --letter examples/letters/adr_home_health.json --html packet.html
```

![AuditAlly packet report: 1 of 3 claims ready, $4,590 billed with gaps, per-claim checklist with a missing face-to-face note and an unsigned certification flagged, and a draft cover letter stamped for human review](docs/packet.png)

Four things happen, in this order:

**Code computes the clock.** Received date plus the response window, days remaining, overdue or not. No model touches a date.

**Code checks the file.** Every claim gets its service-type checklist. Present, missing, and — the part people miss — *present but not credit-worthy*: an unsigned certification and a document dated outside the billed period are both flagged, and neither counts toward "ready." A claim with open risks is not ready to send, no matter how full the folder looks.

**AI drafts the letter.** The cover letter and the reviewer notes are prose, and prose is what models are for. The model receives only the assessment produced by code, which can include dates, claim identifiers, amounts, and document status. Its instructions forbid asserting compliance, arguing the appeal, or ever suggesting that a missing document be created. `--live` sends those assessment facts to Anthropic; use synthetic data only. The default template mode produces the same structure deterministically, so the demo runs with no key and no cost.

**A human signs.** Every output is stamped `DRAFT — FOR HUMAN REVIEW` with a sign-off block. AuditAlly has no ability to submit anything anywhere. That is a design decision, not a missing feature: the person who signs an audit response is accepting responsibility for it, and software should not be able to do that on their behalf.

## The honesty rule

When a document is missing, there is exactly one acceptable instruction, and it is in the code: *obtain the legitimate record; if it does not exist, do not create it — disclose the gap and let the reviewer rule.* A tool that helps providers respond to audits must be useless for fabricating a response. This one is.

## Honest limits

The checklists are simplified plain-language summaries of commonly requested documentation for five service types — a demo, not a compliance manual, and no substitute for the contractor's own letter, which always governs. Real practices have EHR integration problems this ignores entirely: here, "what the practice has" is a JSON file someone fills in. That is the honest boundary of a weekend build, and it is also the part a real implementation would spend most of its time on.

## Responsible use

All practices, patients, claims, and letters in this repository are synthetic. Nothing here is legal, coding, or compliance advice. AuditAlly generates no clinical content, transmits nothing to any contractor, and cannot be used to create documentation that does not exist.

## Author

**Musharraf Shaikh** — healthcare data professional writing about transparent AI for US healthcare. [LinkedIn](https://www.linkedin.com/in/musharraf-shaikh/)

Weekend Builds in Healthcare AI · #6 (see [#1 FirstPass](https://github.com/musharraf3/firstpass-prior-auth) · [#2 ClearAnswer](https://github.com/musharraf3/clearanswer) · [#3 RightCall](https://github.com/musharraf3/rightcall) · [#4 StayCovered](https://github.com/musharraf3/StayCovered) · [#5 AuditReady](https://github.com/musharraf3/AuditReady)). Built with Claude Fable 5 in Claude Cowork.

*Personal project. Views and code are my own — not affiliated with, endorsed by, or based on any employer's data, processes, or systems.*

MIT License — see [LICENSE](LICENSE).
