---
id: 646b68a4-1d41-49b2-ab3b-fe28216c03b1
application: bc_corp
path: lesson/default-copyright-rule-for-unspec-contractor-tooling
entity_type: lesson
title: Default Copyright Rule — Unspec'd Contractor Tooling Stays with the Author
description: Under Canadian and US copyright defaults, absent a written IP-assignment or work-for-hire clause, the author
  owns the copyright. For a contractor who builds their own tooling to produce a client deliverable, the tool stays with the
  contractor — the deliverable is what was paid for. The 'non-exclusive' license framing alone preserves the contractor's
  continuing right to use the tool elsewhere.
tags:
- audience/internal
_sync:
  version: 1
  db_updated_at: '2026-05-14T07:21:34.112874'
  md_content_hash: d9be7616fa82d0bf
---

# Default Copyright Rule — Unspec'd Contractor Tooling Stays with the Author

**Category:** best-practice | **Severity:** 🟠 high | **Outcome:** success

## Lesson Learned

When a contractor builds their own tooling (libraries, scripts, utilities) that they use to produce client deliverables, the tooling stays with the contractor under default copyright rules unless a written IP-assignment exists. The deliverable and the tool are separable: the client paid for the deliverable, not the means of producing it. Analogy: a designer using their own Figma library or a consultant using their own Excel templates — the library/template doesn't transfer with the deliverable.

## Recommendation

When the user asserts CBA didn't spec / didn't pay for / didn't agree to an IP transfer for a piece of tooling, accept that the default rule resolves it and don't propose defensive disclaimers. Save defensive framing for cases where the default actually IS ambiguous (employee-built work, work-for-hire categories under US §101, jointly authored code, etc.).

## Root Cause

Overcaution about IP framing in pre-departure communications, combined with imprecision about what 'non-exclusive' carries by definition.

## Additional Details

```yaml
context: 'Drafting Andrew''s first documented announcement to CBA about going independent
  June 1, 2026. Initial framing proposed a defensive IP-provenance disclaimer (''built
  on my own time, outside CBA engagements'') to clarify the Python MPP tool was Andrew''s.
  Andrew pushed back: there was no IP-assignment agreement, no working-hours agreement,
  and CBA never spec''d the tool in the first place.'
date_learned: '2026-05-13'
impact: Cleaner email draft to CBA. Tighter legal framing across both Andrew-built
  tools (Python MPP parser + activity-steps-manager) under one consistent offer. Reduced
  surface area for later 'we thought we owned it' disputes.
prevention: 'Before adding defensive language about IP ownership in any contractor-to-client
  communication, ask: does the default rule already cover this? If yes, silence is
  stronger than disclaimer. When granting licenses, use precise legal terms (''non-exclusive'',
  ''royalty-free'', ''perpetual'') and trust that they carry their established meanings
  — don''t pad with redundant clauses that signal uncertainty.'
problem: Without understanding the default rule, the temptation is to write defensive
  disclaimers ('I built this on my own time') which (a) implicitly concede the question
  is open and (b) invite scrutiny rather than close it. Worse, an offer to grant a
  license can be ambiguous on retention — 'use it in perpetuity as a marketable product'
  reads as potentially exclusive.
solution: 'Two clean rules: (1) The default rule is that the author owns the copyright
  unless transferred in writing. No disclaimer needed; the default IS the disclaimer.
  (2) ''Non-exclusive, royalty-free, perpetual license'' is sufficient — ''non-exclusive''
  by definition means the licensor (Andrew) retains the right to use the work elsewhere.
  A separate retention clause is redundant and clutters the offer.'
```
