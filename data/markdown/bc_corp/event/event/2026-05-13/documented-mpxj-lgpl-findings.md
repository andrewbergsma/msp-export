---
id: 97ea91df-f6d0-4444-b7ba-51d5a81de43a
application: bc_corp
path: event/2026-05-13/documented-mpxj-lgpl-findings
entity_type: event
title: Documented MPXJ LGPL v2.1 commercial-use terms and obligations
description: Created bc_corp:ip/mpxj-license-findings capturing the LGPL v2.1 terms governing MPXJ — the Java library that
  powers convert-mpp's .mpp → P6 PMXML conversion — with risk tiering by distribution pattern.
tags:
- audience/internal
_sync:
  version: 1
  db_updated_at: '2026-05-14T07:20:14.283761'
  md_content_hash: adf37ed7c0169c16
---

# Documented MPXJ LGPL v2.1 commercial-use terms and obligations

## Content

```yaml
actor: claude-code
details: 'Located the relevant repos (~/GitHub/convert-mpp using MPXJ via jpype, ~/GitHub/msp-export
  pure-Python alternative) and the existing msp_export knowledge app. Extracted MPXJ''s
  explicit LGPL v2.1 statement from readme.md and codified the four commercial-use
  obligations: ship LICENSE, attribute, allow library replacement, publish modifications.
  Distinguished from Aspose.Tasks (paid commercial) sitting next to it in convert-mpp/.

  '
event_type: feature
occurred_at: '2026-05-13T15:50:00Z'
scope:
- bc_corp:ip/mpxj-license-findings
- /Users/andrew/GitHub/convert-mpp
- /Users/andrew/GitHub/msp-export
summary: Researched MPXJ's licensing posture from the bundled LICENSE/readme.md, documented
  obligations, and recorded risk tiers (dynamic-linking LOW, single-file binary MEDIUM-HIGH).

```
