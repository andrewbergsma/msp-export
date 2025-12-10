# Remaining MPP Entities and Fields

## Entity Implementation Status

### ✅ Fully Implemented
| Entity | Table | Description |
|--------|-------|-------------|
| Tasks | TBkndTask | Task records with names, dates, hierarchy, priority, outline level |
| Resources | TBkndRsc | Resource records with names, types (Work/Material/Cost) |
| Assignments | TBkndAssn | Resource-to-task assignments with work hours, dates |
| Predecessors | TBkndCons | Task dependency relationships (FS, SS, FF, SF with lag) |
| **Calendars** | TBkndCal | Calendar names, working days, exception names (holidays) |
| **Board Columns** | TBkndBoardColumn | Agile/Kanban board columns (Not Started, Next up, In progress, Done) |
| **Sprints** | TBkndSprint | Sprint names with start/finish dates |

### ⚠️ Partially Implemented
| Entity | Table | What's Done | What's Missing |
|--------|-------|-------------|----------------|
| Calendar Exceptions | TBkndCal | Exception names extracted | Exception start/finish dates (GUID-based encoding) |
| Outline Codes | TBkndOutlCode | Table structure identified | Values not linked to tasks, custom field mapping |

### ❌ Not Implemented (Empty in test file)
| Entity | Table | Records | Description |
|--------|-------|---------|-------------|
| **Attachments** | TBkndAttachment | 0 | File attachments to tasks |
| **Checklist Items** | TBkndChecklistItem | 0 | Task checklist items |
| **Conversations** | TBkndConversation | 0 | Task comments/conversations |
| **Labels** | TBkndLabel | 0 | Task labels/tags |
| **Label Associations** | TBkndLabelAssociation | 0 | Label-to-task mappings |
| **Enterprise Global** | TBkndEgmt | N/A | Enterprise custom fields (not in test file) |

---

## Unimplemented Task Fields

### FixedData Fields (Record Size: 202 bytes)
| Offset | Size | Field | Status |
|--------|------|-------|--------|
| 0-3 | 4 | Null marker (-65536 = deleted) | ✅ Identified |
| 18 | 2 | Outline Level | ✅ Implemented |
| 32 | 4 | Constraint Date | ✅ Implemented |
| 34 | 1 | Constraint Type (0-7) | ✅ Implemented |
| 48 | 4 | Task ID | ✅ Implemented |
| 52 | 4 | Unique ID | ✅ Implemented |
| 56 | 8 | Work | ✅ Implemented |
| 126 | 2 | Priority | ✅ Implemented |
| 132 | 4 | Duration | ✅ Implemented |
| 144 | 4 | Start Date | ✅ Implemented |
| 148 | 4 | Finish Date | ✅ Implemented |
| 150 | 4 | Date (sparse) | ⚠️ Identified as Actual Start variant |
| 154 | 4 | Date | ⚠️ Identified as Actual Finish variant |
| 158 | 4 | Date (duplicate of 150) | ⚠️ Identified as Early Start |
| 162 | 4 | Date | ⚠️ Identified as Late Finish |
| 166-185 | 20 | Constants (0xFFFFFFFF patterns) | ⚠️ Identified as flags |
| 186 | 4 | Flag (65535 or 131071) | ⚠️ Identified as boolean |
| 188 | 1 | Summary Task Flag | ✅ Implemented |
| 190 | 4 | Small int (0-62) | ⚠️ Identified as task index/type |
| 194-201 | 8 | Zero (unused) | ✅ Identified |

### Potential Task Fields Not Extracted
- **Actual Start/Finish** - Offsets unknown
- **Baseline Start/Finish** - Likely in Fixed2Data
- **Cost fields** - Not located
- **Deadline** - Not located
- **WBS code** - In Var2Data (flag 0x04E3)
- **Calendar ID** - Task calendar assignment
- **PercentComplete** - Likely in Fixed2Data or VarData (test file has all 0%)
- **Leveling fields** - Delay, can level, level assignments

---

## Unimplemented Resource Fields

### FixedData Fields (Record Size: 120 bytes)
| Offset | Size | Field | Status |
|--------|------|-------|--------|
| 0-3 | 4 | Resource ID | ⚠️ Variable position |
| 70 | 2 | Type indicator | ✅ Implemented |
| Various | 8 | Standard Rate (10000.0) | ⚠️ Sparse storage |

### Potential Resource Fields Not Extracted
- **Max Units** (% availability) - Not located
- **Accrue At** - Cost accrual method
- **Base Calendar** - Calendar assignment
- **Code** - Resource code
- **Email Address** - Not located
- **Hyperlink** - Not located
- **Material Label** - For material resources
- **Availability periods** - In Fixed2Data

---

## Unimplemented Assignment Fields

### FixedData Fields (Record Size: 110 bytes)
| Offset | Size | Field | Status |
|--------|------|-------|--------|
| 0 | 4 | Assignment ID | ✅ Implemented |
| 4 | 4 | Task ID | ✅ Implemented |
| 8 | 4 | Resource ID | ✅ Implemented |
| 12-15 | 4 | Unknown (always 0) | ⚠️ Reserved |
| 16 | 4 | Units marker (float ~6.11 = 100%) | ✅ Implemented |
| 20 | 8 | Work (double, /60000 = hours) | ✅ Implemented |
| 24 | 8 | Work duplicate | ⚠️ Identified |
| 40 | 8 | Remaining Work (double) | ⚠️ Identified |
| 48 | 8 | Baseline Work (double) | ⚠️ Identified |
| 52 | 4 | Start Date | ✅ Implemented |
| 56 | 4 | Finish Date | ✅ Implemented |
| 60 | 4 | Actual Start (same as Start) | ⚠️ Identified |
| 64-91 | 28 | Sparse storage | ⚠️ Variable usage |
| 92 | 4 | Status flag (constant = 7) | ⚠️ Identified |
| 104 | 4 | Created Date or Baseline | ⚠️ Identified |
| 108 | 2 | Unknown | ❌ |

### Potential Assignment Fields Not Extracted
- **Actual Work** - May be at offset 28 or 40
- **Remaining Work** - Calculated or stored
- **Overtime Work** - Not located
- **Cost** - Not located
- **Actual Cost** - Not located
- **Units** - May be implied (100% default)
- **Peak Units** - Maximum allocation
- **Confirmed** - Assignment confirmation status
- **Response Pending** - Awaiting response
- **Leveling Delay** - Not located

---

## Unimplemented Calendar Fields

### Fixed2Data (Record Size: 48 bytes, 18 records)
- **Exception dates** - Complex encoding, not decoded
- **Working hours** - Start/end times per day
- **Day of week settings** - Which days are working

### Exception Names Found in Var2Data
- "Standard" (base calendar)
- "Labor Day"
- "Thanksgiving 2025"
- "Thanksgiving"

---

## Unimplemented Predecessor Fields

### FixedData (Record Size: 20 bytes)
| Offset | Size | Field | Status |
|--------|------|-------|--------|
| 0 | 4 | Link ID | ✅ Implemented |
| 4 | 4 | Predecessor Task ID | ✅ Implemented |
| 8 | 4 | Successor Task ID | ✅ Implemented |
| 12 | 4 | Link Type | ✅ Implemented |
| 16 | 4 | Lag | ✅ Implemented |

### Fixed2Data (2448 bytes)
- **Extended predecessor data** - Not analyzed
- May contain lag calendar, leveling info

---

## Time-Phased Data

### Location
- Likely in assignment Fixed2Data (9120 bytes)
- Or in Var2Data streams

### What's Missing
- **Daily/weekly work distribution** - Actual hour breakdown by period
- **Baseline work by period** - Original plan distribution
- **Actual work by period** - Recorded actuals
- **Resource availability by period** - When resources are available

---

## Agile/Board Features (New in MS Project)

### TBkndBoardColumn (4 records)
- Column definitions for Kanban board
- Not decoded

### TBkndSprint (2 records)
- Sprint definitions
- Start/end dates
- Sprint goals
- Not decoded

---

## Enterprise Features

### TBkndEgmt (Enterprise Global)
- Enterprise custom fields
- Enterprise calendars
- Enterprise resources
- Not present in this file (0 bytes)

### TBkndOutlCode (4 records)
- Outline code definitions
- Custom hierarchical codes
- Partially present, not linked to tasks

---

## Summary Statistics

| Category | Implemented | Partial | Not Implemented |
|----------|-------------|---------|-----------------|
| Entities | 7 | 2 | 6 |
| Task Fields | ~15 | 2 | ~10 |
| Resource Fields | ~7 | 2 | ~8 |
| Assignment Fields | ~7 | 1 | ~8 |
| Calendar Fields | 3 | 1 | ~3 |

### Priority for Future Implementation
1. **High**: Calendar exception dates (complex GUID-based encoding)
2. **High**: Time-phased data (actual work distribution by period)
3. **Medium**: Outline code values linked to tasks
4. **Medium**: Cost fields extraction
5. **Low**: Attachments, Conversations, Labels (empty in most files)
6. **Low**: Enterprise features (not commonly used)

### Recently Completed
- ✅ Board columns (Agile/Kanban support)
- ✅ Sprints with dates
- ✅ Calendar exception names
- ✅ Assignment dates (start/finish)
