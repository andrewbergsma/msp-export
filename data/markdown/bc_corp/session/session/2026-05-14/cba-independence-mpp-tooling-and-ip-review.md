---
id: a7068792-ee6c-455b-b91f-4388893bec50
application: bc_corp
path: session/2026-05-14/cba-independence-mpp-tooling-and-ip-review
entity_type: session
title: 'Session: CBA Independence Announcement Drafting + MPP Tooling IP Review'
description: Multi-thread session covering MPP conversion tooling research (MPXJ LGPL findings, SEC compliance gaps, swap-task
  creation), drafting and refining the first documented communication of Andrew's June 1 independence transition to CBA, and
  a dispatched IP review of activity-steps-manager that overturned the working assumption of CBA ownership.
tags:
- audience/internal
_sync:
  version: 1
  db_updated_at: '2026-05-14T07:21:24.471997'
  md_content_hash: 24a1fec317fe678f
---

# Session: CBA Independence Announcement Drafting + MPP Tooling IP Review

## Content

```yaml
ended_at: '2026-05-14T07:20:00Z'
errors_encountered:
- error: patch_content wire-serializes object/array values as JSON strings when called
    from this harness — outcomes and artifacts task fields ended up stored as 243+-char
    strings instead of structured objects.
  resolution: Acknowledged as a bookkeeping-format quirk; substantive deliverables
    (findings entry, task lifecycle) were clean. Did not attempt to repair the stringified
    fields.
- error: MCP knowledge session dropped mid-task ('Session not found' error from streamable
    HTTP endpoint).
  resolution: Fell back to the knowledge-cli shell binary per ~/.claude/CLAUDE.md
    guidance — same store, different transport. All subsequent patches and the import_entries
    call went through cleanly via CLI.
- error: knowledge-cli arg parsing broke on JSON payloads containing apostrophes;
    shell tokenization split the value across arguments.
  resolution: Wrote the JSON payload to a temp file and passed it via $(cat /tmp/payload.json)
    — robust against quoting issues.
- error: patch_content rejected 'append' on string-typed content section ('Cannot
    append to non-array section').
  resolution: Used 'set' with python-concatenated full-content string instead. Captured
    the existing content via get_entry with sections=['content'].
- error: import_entries rejected YAML timestamps as 'Object of type datetime is not
    JSON serializable' because YAML auto-parsed ISO timestamps to datetime objects.
  resolution: Quoted occurred_at values in the YAML to force string typing.
follow_up:
- Andrew needs to resolve the 'Is it just 5?' placeholder in the announcement draft
  before sending — flagged in bc_corp:communications/cba-independence-and-mpp-tooling-draft.
  (Andrew-action, not tasked.)
- If/when CBA asks about activity-steps-manager, fold it into the same offer as the
  MPP tool (non-exclusive, royalty-free, perpetual license) — no separate IP framing
  needed. (Contingent, not tasked.)
- SEC Resource Report MPXJ → pure-Python swap remains pending as seconnections:task/swap-mpxj-for-pure-python-mpp-reader
  (already tasked, before_action approval gate).
linked_entries:
- path: msp_export:overview
  relevance: Pure-Python MPP parser scope and key concepts — the existing knowledge
    anchor for the LGPL-free path.
- path: seconnections:diagram/pipeline-overview
  relevance: Diagram of the SEC Resource Report's MPXJ + jpype + Chart.js pipeline
    — the architecture the swap task targets.
- path: bc_corp:ip/oracle-p6-license-findings
  relevance: Template for the structure of the new MPXJ findings entry (mirrored format).
project_path: /Users/andrew/GitHub
resume_context:
  architecture:
  - path: bc_corp:ip/mpxj-license-findings
    relevance: MPXJ LGPL v2.1 obligations + risk tiering by distribution pattern.
      Load first when revisiting any MPP-tooling discussion with CBA or SEC.
  - path: bc_corp:ip/activity-steps-manager-findings
    relevance: 'Final ASM IP posture: Andrew-retained, parallel to MPP tool, after
      no-paper-trail confirmation. Load before any ASM conversation with CBA.'
  - path: bc_corp:communications/cba-independence-and-mpp-tooling-draft
    relevance: The drafted announcement email to Don. Load when revisiting before
      sending or when crafting follow-up CBA communications.
  implementation:
  - path: msp_export:reference/binary-format
    relevance: Limits of the pure-Python MPP reader (no time-phased data, MPP14+ only)
      — gates on whether SEC swap is feasible.
  - path: seconnections:task/swap-mpxj-for-pure-python-mpp-reader
    relevance: Concrete 3-phase plan with acceptance criteria for executing the SEC
      MPXJ removal.
  lessons:
  - path: bc_corp:lesson/default-copyright-rule-for-unspec-contractor-tooling
    relevance: 'The framing principle that anchored the entire CBA IP discussion:
      absent written IP-assignment, the author owns the copyright.'
  open_tasks:
  - path: seconnections:task/swap-mpxj-for-pure-python-mpp-reader
    relevance: Pending — gated on human approval before action. Executes the MPXJ
      removal from the SEC Resource Report.
  supporting:
  - path: bc_corp:ip/oracle-p6-license-findings
    relevance: Prior IP-findings entry that served as the structural template for
      new ones.
  - path: msp_export:overview
    relevance: Background on Andrew's pure-Python parser — the LGPL-free alternative
      path.
session_id: 2ef34986-a3a6-4592-a5be-fca374a3a098
started_at: '2026-05-13T15:29:57Z'
summary: Started by mapping the MPP conversion tooling landscape (~/GitHub/convert-mpp
  using MPXJ, ~/GitHub/msp-export pure-Python parser), documented MPXJ's LGPL v2.1
  commercial-use terms in a new bc_corp:ip findings entry, and surfaced that the shipped
  SE Connections Resource Report bundles MPXJ JARs without any compliance posture
  (LICENSE / attribution / source offer / replacement path all missing). Captured
  a 3-phase task to swap MPXJ for the pure-Python sibling reader already sitting in
  the SEC repo. Then proofread and iterated on Andrew's first documented announcement
  to Don (CBA) about going independent June 1 — landed on a non-exclusive royalty-free
  perpetual license framing for the MPP tool, with no provenance disclaimer (Andrew
  correctly noted no IP-assignment agreement exists, so default copyright applies).
  Dispatched an IP review of activity-steps-manager based on Andrew's stated premise
  that CBA specifically requested it; subagent found no documentary evidence, Andrew
  then confirmed directly there was no paper trail, and the carve-out was withdrawn
  — ASM now sits on identical footing with the MPP tool.
tools_used:
- mcp__claude_ai_kmcp-personal__search / hybrid_search / get_entry / create_entry
  / patch_content / list_entries / list_applications / get_entity_schema / import_entries
- knowledge-cli (shell fallback when MCP session dropped) — call / schema / list subcommands
- Bash (git remote/log, find, grep, head, python3, sed)
- Read / Write
- Skill (/dispatch) launching Agent (Explore subagent) with careful-auditor personality
- ToolSearch (loading deferred MCP and patch_content tools)

```
