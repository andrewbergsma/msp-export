---
id: dcf9370a-44eb-46f2-b60b-33f702bc719a
application: bc_corp
path: communications/cba-independence-and-mpp-tooling-draft
entity_type: knowledge
title: Draft Announcement to Don (CBA) — Independence June 1 + MPP Tooling Options
description: 'Final draft of the documented announcement to Don at CBA covering (a) Andrew''s transition to independence June
  1, 2026 (informally communicated to Jeff at IMS on May 4) and (b) MPP conversion tooling options: MPXJ (LGPL v2.1, public)
  and Andrew''s pure-Python extraction tool (offered to CBA under a non-exclusive, royalty-free, perpetual license). This
  is the first documented communication on the independence transition.'
tags:
- audience/internal
_sync:
  version: 2
  db_updated_at: '2026-05-14T06:54:17.692122'
  md_content_hash: ee09c75984236c6c
---

# Draft Announcement to Don (CBA) — Independence June 1 + MPP Tooling Options

## Final Draft

> Don,
>
> Quick FYI in writing — I notified Jeff on May 4 that I'm going independent as of June 1. I'm open to continuing on engagements like this with CBA/IMS under whatever arrangement makes sense, but nothing is in place yet, so I want this on record before we dig in further.
>
> On the MPP conversion question, a few options:
>
> **MPXJ** — a public GitHub library, LGPL v2.1 licensed. Free for commercial use, but it requires attribution, redistributing the license, and a path for end users to swap the bundled library. Compliance is manageable but not trivial, and installation is heavy (Java runtime, ~60+ MB bundle). It's the most comprehensive option and the only one that does full MPP → P6 XML conversion today.
>
> **My Python tool** — I built this to extract `.mpp` data for reporting; it's what powers the Southeast Connections Resource Reporting Dashboard. It doesn't do MPP → XML today, but the groundwork is there. Lightweight, no Java, packages as a small executable without MPXJ's compliance overhead. I'd be glad to extend it and grant CBA a non-exclusive, royalty-free, perpetual license to use, modify, and distribute it. Happy to put that in a short note if useful.
>
> Happy to coordinate with Jonathan to understand what he's built and help shape a deployable tool. A couple of questions to scope it:
>
> - Is this meant to be something the client downloads and runs themselves, or something we run for them?
> - Is the scope just [TBD — clarify '5' referent before sending], or broader?
> - For a quick path, we could use MPXJ to convert, upload to CBA's OPC, and validate against the originals.
>
> Attached is the resource report for reference. It runs as an executable — the user picks an `.mpp` file and the report is generated from it.

## Open Item Before Sending

The phrase "Is it just 5?" in the original needs to be replaced with concrete scope language. Placeholder above flags this.

## Legal Posture Captured in This Draft

- **Independence transition:** documented in writing for the first time. Jeff at IMS informed informally via text May 4, 2026. This message creates the documented record with CBA.
- **IP — Python MPP tool:** no provenance disclaimer used. Default rule applies: absent a written IP-assignment or work-for-hire clause, the author owns the copyright. CBA never spec'd the tool; what they paid for was the SEC report deliverable. Tooling vs. deliverable is a clean separation. Offer is structured as a **non-exclusive, royalty-free, perpetual license** — the "non-exclusive" framing alone preserves Andrew's continuing right to use the tool on his own engagements (no additional retention clause needed).
- **IP — MPXJ:** specific terms stated (LGPL v2.1, attribution, license redistribution, library-replacement path). Avoids vague "some conditions" language that could be used later to argue non-disclosure. Also signals — implicitly — that the SEC dashboard's current binary carries unclosed compliance gaps (see [[mpxj-license-findings]]).
- **Tone:** independence note kept separate from the technical proposal to avoid the read of "become my customer or I won't help." Soft offer to continue under future arrangement, no pressure tied to the tooling discussion.

## Items Carved Out / Future Work

- **Activity Steps Manager:** unlike the Python MPP tool, CBA specifically requested the activity-steps-manager. That deliverable should likely sit with CBA, not with Andrew's continuing-use rights. Tracked separately — see [[review-activity-steps-manager-ip-status]].
- **License grant document:** if CBA accepts the offer of the Python tool, follow up with a one-paragraph written license grant memorializing the non-exclusive / royalty-free / perpetual terms. This draft offers to provide that on request rather than attaching it pre-emptively.
- **SEC dashboard LGPL remediation:** independent of this communication — see [[swap-mpxj-for-pure-python-mpp-reader]] for the technical task to remove MPXJ from the SEC binary and close the compliance gaps.

---

## Update — 2026-05-14: Activity-Steps-Manager Carve-Out Withdrawn

The dispatched review (see [[task/review-activity-steps-manager-ip-status]] and [[ip/activity-steps-manager-findings]]) confirmed there is no paper trail for a CBA request to build the activity-steps-manager. Andrew confirmed directly: no email, ticket, or other artifact exists.

**Effect on this draft:** the carve-out language above ("Activity Steps Manager … should likely sit with CBA, not with Andrew's continuing-use rights") is withdrawn. Activity-steps-manager and the MPP tool now sit on identical footing — both built without a documented CBA spec, both Andrew-retained under default copyright rules.

**Effect on the email body:** no change required. The announcement draft never mentioned activity-steps-manager in the body — only the meta-section flagged it for separate handling. That carve-out is no longer needed. The email goes out as drafted (modulo the 'Is it just 5?' clarification still pending).

**Recommendation for activity-steps-manager:** handle as a separate later conversation if and when it becomes relevant. Don't introduce it into the current MPP-focused thread.

## Key Points

- This is Andrew's first written communication to CBA documenting the June 1 transition to independence.
- Jeff (IMS) was informed informally via text on May 4, 2026 — not in writing.
- Python MPP tool offered to CBA under a non-exclusive, royalty-free, perpetual license; no IP-provenance disclaimer used because none is needed under default copyright rules.
- MPXJ described with specific terms (LGPL v2.1) rather than vague language, protecting the documented record.
- Independence FYI is structurally separated from the technical proposal to avoid implying conditional leverage.
- Outstanding item: 'Is it just 5?' placeholder must be resolved before sending.
- Activity Steps Manager is carved out as the one deliverable CBA specifically requested and should retain rights to — separate review needed.

## Related Topics

- bc_corp:ip/mpxj-license-findings
- bc_corp:ip/software-components
- seconnections:task/swap-mpxj-for-pure-python-mpp-reader
