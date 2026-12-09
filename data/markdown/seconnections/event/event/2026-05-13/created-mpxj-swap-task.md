---
id: ca7e371f-62f1-49ae-93e5-c9c12fdd4221
application: seconnections
path: event/2026-05-13/created-mpxj-swap-task
entity_type: event
title: Created task to swap MPXJ for pure-Python reader in SEC tool
description: Captured a 3-phase plan to eliminate MPXJ/jpype/JRE from the shipped Resource Report binary by wiring in the
  existing in-repo mpp_reader.py.
tags:
- audience/internal
_sync:
  version: 1
  db_updated_at: '2026-05-14T07:20:18.469990'
  md_content_hash: 32801342b78c203c
---

# Created task to swap MPXJ for pure-Python reader in SEC tool

## Content

```yaml
actor: claude-code
details: 'Approach is 3-phase gated on validation. Phase 1 decides vendor-vs-depend
  on msp-export. Phase 2 builds a thin adapter behind extract_mpp_data(). Phase 3
  strips MPXJ + JRE + rebuilds. Target dist size under 20 MB (down from 62 MB). Approval
  gate set to before_action / medium threshold.

  '
event_type: feature
occurred_at: '2026-05-13T16:15:00Z'
scope:
- seconnections:task/swap-mpxj-for-pure-python-mpp-reader
summary: Created seconnections:task/swap-mpxj-for-pure-python-mpp-reader with 9 acceptance
  criteria, validation harness, considerations on material/cost resources and MPP12
  legacy file fallback.

```
