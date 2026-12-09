---
id: f6b432d9-53eb-40bd-bca2-7a80e7556ef7
application: bc_corp
path: event/2026-05-13/identified-sec-lgpl-compliance-gaps
entity_type: event
title: Identified SE Connections Resource Report LGPL compliance gaps
description: Walked the shipped SEC ResourceReport binary and confirmed it bundles MPXJ JARs into a 62/76 MB PyInstaller distribution
  without any LICENSE, attribution, source offer, or replacement instructions — MEDIUM-HIGH LGPL risk.
tags:
- audience/internal
_sync:
  version: 1
  db_updated_at: '2026-05-14T07:20:18.451064'
  md_content_hash: e7d0ebb7a8729864
---

# Identified SE Connections Resource Report LGPL compliance gaps

## Content

```yaml
actor: claude-code
details: 'Confirmed the dist zips bake all MPXJ JARs into ResourceReport.app/Contents/Resources/mpxj/lib/
  with a bundled JRE. README''s License section reads ''Proprietary - Southeast Connections,
  LLC'' with no acknowledgment of the bundled open-source components. The pure-Python
  mpp_reader.py (1239 lines, olefile-only) is present per PROJECT_STATUS.md but is
  NOT imported by resource_report.py — parallel implementation, never wired in.

  '
event_type: feature
occurred_at: '2026-05-13T16:00:00Z'
scope:
- /Users/andrew/Projects/cba-consulting/seconnections
- bc_corp:ip/mpxj-license-findings
summary: Investigated /Users/andrew/Projects/cba-consulting/seconnections; discovered
  both an MPXJ-based shipped tool and a pure-Python sibling reader (mpp_reader.py)
  not wired into the GUI.

```
