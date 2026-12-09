---
id: c28df691-d1f5-4996-9add-b35d9f633f47
application: bc_corp
path: ip/activity-steps-manager-findings
entity_type: knowledge
title: Activity Steps Manager IP Status — Unverified CBA Request, Incomplete Deliverable
description: Investigation of activity-steps-manager project reveals feature-complete but untested Excel import/export CLI
  for P6 EPPM Activity Steps. The stated premise (CBA specifically requested) could not be verified against documentary evidence.
  IP posture unclear pending clarification of actual request origin and scope.
tags:
- audience/internal
_sync:
  version: 2
  db_updated_at: '2026-05-14T06:54:06.333952'
  md_content_hash: 7f78d1f5b986e972
---

# Activity Steps Manager IP Status — Unverified CBA Request, Incomplete Deliverable

## Investigation Summary

Reviewed the activity-steps-manager project at ~/Projects/activity-steps-manager to determine IP ownership: whether CBA-commissioned (CBA-owned) or Andrew-built internal tooling. The investigation uncovered a feature-rich but untested application, with **no documentary evidence verifying the claimed CBA request**. The foundational premise ("CBA specifically requested the activity-steps-manager") appears only in bc_corp:communications/cba-independence-and-mpp-tooling-draft and lacks independent verification against email, tickets, consulting records, or git history.

## Key Findings

### Project Scope & Readiness

**Functionality**: Fully functional CLI for bulk P6 Activity Steps management via Excel: export to .xlsx with color-coded columns (Activity context, Activity Step core, UDF values, metadata), import with change detection (CREATE/UPDATE/DELETE), dry-run mode, backup creation, validation, logging.

**NOT PRODUCTION-READY**. README marks status "In Progress" (Feb 2025 timestamp). Blockers:
- No unit tests, no integration tests
- No error handling beyond basic try/except stubs
- Rollback & sheet-protection are Future Enhancements v2.0
- No production deployment guide

**Code quality**: Well-structured, modular design, comprehensive README (129 lines) + USAGE_GUIDE (506 lines). Suitable for proof-of-concept; not customer deployment.

### Dependencies & Compliance

All dependencies open-source, permissively licensed: aiohttp (MIT), openpyxl (MIT), python-dotenv (BSD-3), colorama (BSD-3). No LGPL/GPL. No third-party compliance debt.

### Git Provenance

Single commit: 4fa5659 (Oct 20, 2025, "First!") with full project snapshot. No prior history, no branches, no development trail. .cache/auth_cache.json shows Oct 2025 test run; no ongoing operational use evident.

### CBA Request Documentation — CRITICAL FINDING

**No evidence found.** Thorough search:
- consulting knowledge-mcp: "CBA activity steps manager" → zero results
- CBA client entry in consulting app → does not exist
- bc_corp IP inventory → activity-steps-manager not listed in ip/software-components
- Git history/code comments → no CBA reference
- Project documentation → no mention of request origin

**Where claim appears**: Only in bc_corp:communications/cba-independence-and-mpp-tooling-draft as unstated premise. No originating request artifact (email, ticket, Slack, consulting scope) was located.

### Integration & Deployment

Configuration: .env.template requires P6 server URL/credentials, all placeholders. No live setup or customer deployment evidence. Pure Python; portable as standalone executable.

## Critical Uncertainty

**The unresolved question is origin, not quality.**

The assumption "CBA specifically requested this" could not be verified. Three scenarios are plausible:
- **Scenario A**: CBA request exists in unchecked channel (Slack DM, verbal conversation, email now deleted, or pre-knowledge-mcp engagement)
- **Scenario B**: Built as internal tooling for P6 consulting workflows; claim misremembered or conflates with different deliverable
- **Scenario C**: General feature request ("Excel import/export for steps") made without formal scope; tool built speculatively

**Without the originating request artifact, the IP boundary cannot be cleanly drawn.**

## IP Posture Under Each Scenario

### If CBA Owns It (Request Confirmed)

Handoff mechanics must cover: (1) repository transfer or access grant, (2) P6 credentials/server configuration, (3) documentation/test sign-off (tool is untested), (4) post-June 1 support decision, (5) SLA disclaimer. Explicit ownership or exclusive license memo required.

### If CBA Does Not Own It (Request Unverified)

IP remains with Andrew post-June 1. Offer **non-exclusive, royalty-free, perpetual license** (mirroring Python MPP tool offer): right to use/modify/distribute, no indemnification, no support unless separately negotiated.

## State Summary

**Strengths**: Feature-complete for stated use case, well-structured code, modular design, comprehensive documentation.

**Weaknesses**: Untested, In Progress status, no production deployment evidence, Future Enhancements pending.

**Unresolved**: **Origin**. Is this CBA-commissioned or Andrew's internal tooling? Answer determines IP ownership post-June 1.

**Recommendation**: Confirm originating request with CBA contact (likely Don Monteleone per communications draft). If confirmed, document scope and update findings. If request cannot be found, treat as Andrew-owned tooling with non-exclusive license offer to CBA.

---

## Update — 2026-05-14: Paper Trail Confirmed Absent

Andrew confirmed directly: **there was no paper trail whatsoever** for a CBA request to build the activity-steps-manager. No email, ticket, Slack thread, or other artifact exists documenting CBA asking for this tool.

**Revised posture:** ambiguous-needs-conversation collapses to **Andrew-retained, parallel to the pure-Python MPP tool**. The framing that survives:

- Andrew built activity-steps-manager on his own initiative — no CBA spec, no CBA-billed engagement attached to the tool itself (whatever client work it was used on is a separable deliverable).
- Default copyright rule applies: absent a written IP-assignment, the author owns the copyright. The activity-steps-manager and the MPP tool sit on identical footing.
- The June 1 transition should treat both tools under one consistent offer to CBA: non-exclusive, royalty-free, perpetual license to use, modify, and distribute. No special carve-out for activity-steps-manager.

**Implication for the announcement draft:** the activity-steps-manager carve-out in [[cba-independence-and-mpp-tooling-draft]] is now stale. Recommend handling activity-steps-manager as a separate later conversation rather than folding it into the current MPP-focused email.

## Key Points

- Feature-complete but untested Excel import/export for P6 Activity Steps management
- No documentary evidence verifying CBA request (email, ticket, consulting record, git history, project docs)
- Pure Python, standard dependencies, zero third-party license compliance issues
- Single initial commit (Oct 2025), full project snapshot; no incremental development history
- Not production-ready: no tests, rollback/sheet-protection are Future Enhancements
- IP ownership hinges on confirming actual request origin; currently ambiguous
- If CBA-owned: handoff requires test sign-off, support terms, documentation completion
- If Andrew-owned: offer non-exclusive, royalty-free, perpetual license (MPP tool model)

## Common Mistakes

- Assuming well-documented, structured code is proof of CBA ownership absent evidence
- Treating feature-completeness as readiness for production use without test coverage
- Committing to IP handoff without confirming request origin with the client

## Related Topics

- bc_corp:communications/cba-independence-and-mpp-tooling-draft
- bc_corp:ip/mpxj-license-findings
- bc_corp:ip/software-components
