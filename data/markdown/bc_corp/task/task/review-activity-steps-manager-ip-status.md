---
id: 3a2508a7-8b1b-4d2a-87bb-b1123aaad549
application: bc_corp
path: task/review-activity-steps-manager-ip-status
entity_type: task
title: Review Activity Steps Manager — confirm CBA-owned IP, not Andrew-retained
description: Unlike the pure-Python MPP tool (which CBA never spec'd), the activity-steps-manager was specifically requested
  by CBA — making it the one Andrew-built deliverable that CBA should retain rights to going forward. Review the codebase,
  the engagement context, and any artifacts to confirm posture before the June 1 transition.
tags:
- audience/internal
_sync:
  version: 11
  db_updated_at: '2026-05-14T06:54:26.872519'
  md_content_hash: 26fdc8fb5247c073
---

# Review Activity Steps Manager — confirm CBA-owned IP, not Andrew-retained

## Content

```yaml
acceptance_criteria:
- 'Repository at ~/Projects/activity-steps-manager is read and summarized: what it
  does, what was delivered to CBA, what state it''s in.'
- The originating CBA request is identified — in email, Slack, ticket, or memory —
  and the scope of that request is captured (so the boundary of 'what CBA asked for
  vs. what got built' is explicit).
- 'IP posture is recorded explicitly: CBA-owned (clean handoff), CBA-licensed with
  Andrew retention, or ambiguous-needs-conversation.'
- Any third-party / open-source dependencies are noted with their licenses (so the
  handoff doesn't carry hidden compliance debt).
- 'If posture is ''clean handoff to CBA,'' the handoff mechanics are scoped: repo
  transfer, deployment artifacts, documentation state, credentials, anything Andrew
  still controls that should move.'
- Findings are written up as a bc_corp:ip/activity-steps-manager-findings entry (mirroring
  bc_corp:ip/mpxj-license-findings in structure).
- If anything needs to be communicated to CBA as part of the June 1 transition, draft
  language is captured — do not send without explicit approval.
activity_log:
- '{"timestamp": "2026-05-13T16:35:00Z", "actor": "dispatch-runner", "action": "needs_correction",
  "details": "Investigation complete, findings entry created. Blocked on verifying
  CBA-request origin against documentary evidence — none found. IP posture recorded
  as ambiguous-needs-conversation; A/B handoff drafts prepared conditionally."}'
- action: completed
  actor: human
  details: 'Andrew confirmed: no paper trail whatsoever for CBA request. Posture finalized
    as Andrew-retained, parallel to MPP tool. Findings entry and announcement draft
    updated. Carve-out withdrawn.'
  timestamp: '2026-05-14T06:55:00Z'
approach: Read-only investigation first. Walk the repo, read the README / CLAUDE.md,
  look at git log to understand the build history and any client-facing milestones.
  Then locate the originating request — likely email or Slack from a CBA contact —
  to anchor the scope. Only after both halves are understood, write the findings entry
  and decide whether the handoff has open items.
artifacts: '[{"type": "entry", "path": "bc_corp:ip/activity-steps-manager-findings",
  "description": "Findings entry: project scope, readiness, third-party deps, and
  the unverified CBA-request premise. Mirrors bc_corp:ip/mpxj-license-findings structure."}]'
claimed_at: '2026-05-13T16:25:00Z'
completed_at: '2026-05-14T06:55:00Z'
considerations:
- The 'CBA specifically asked for it' framing is Andrew's stated position — verify
  against the actual request artifact before acting on it. Memory of how a project
  started can drift.
- Even where CBA owns the deliverable, any **third-party libraries** Andrew chose
  to use carry their own license obligations that travel with the code. Note these
  so the handoff is complete.
- If Andrew used patterns, modules, or sub-components from his own personal tooling
  inside the activity-steps-manager, the boundary between 'CBA-owned deliverable'
  and 'Andrew-owned tooling that was used' may need to be drawn explicitly. The MPP-tool
  / SEC-dashboard split is the template.
- Don't surface this to CBA proactively until the picture is complete — the announcement
  draft already carves it out for separate handling. Premature disclosure of incomplete
  findings invites questions Andrew can't yet answer cleanly.
- After June 1, any further work on the activity-steps-manager that isn't covered
  by a written arrangement could create new ambiguity — worth flagging in the findings
  whether the tool is in a 'done / handed off' state or 'still needs work to be operational.'
context: 'During the CBA-independence announcement drafting (see bc_corp:communications/cba-independence-and-mpp-tooling-draft),
  Andrew flagged the activity-steps-manager as the one project where CBA''s IP claim
  is clean: CBA specifically asked for it. This contrasts with the pure-Python MPP
  tool, where CBA never spec''d the work and the tool emerged as Andrew''s own tooling
  used to produce a CBA deliverable (the SEC dashboard).


  The repo lives at ~/Projects/activity-steps-manager (per Projects directory listing).


  Why now: clarifying IP status across all Andrew-built artifacts before June 1 reduces
  ambiguity once Andrew is independent. The MPP tool was framed in the announcement
  as ''I''m offering CBA a license.'' The activity-steps-manager should be framed
  as ''this is yours — here''s the handoff.'''
estimated_duration: 2-3h
objective: 'Confirm and document the IP posture of the activity-steps-manager project
  before Andrew''s June 1, 2026 transition to independence. Working assumption: CBA
  specifically requested this tool, making it a CBA deliverable that CBA should retain
  rights to — the opposite of the Python MPP tooling stance.'
priority: medium
references:
- path: bc_corp:communications/cba-independence-and-mpp-tooling-draft
  relevance: Originating context. The draft announcement contrasts the Python MPP
    tool (Andrew retains, grants CBA non-exclusive license) with the activity-steps-manager
    (CBA-requested, CBA retains) and carves the latter out for this separate review.
  type: knowledge
- path: /Users/andrew/Projects/activity-steps-manager
  relevance: Repository to review. Confirm scope, deliverable boundaries, what was
    actually built vs. what CBA asked for.
  type: file
- path: bc_corp:ip/software-components
  relevance: Existing inventory of software components by IP posture — update with
    the activity-steps-manager classification once reviewed.
  type: knowledge
related_applications:
- bc_corp
requires_human_approval: false
started_at: '2026-05-13T16:25:00Z'
status: completed
task_type: analysis

```
