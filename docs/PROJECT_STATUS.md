# Project Status Summary

**Project**: Resource Report Generator with Pure Python MPP Reader
**Last Updated**: December 2025

---

## Overview

This project provides two complementary approaches for reading Microsoft Project (MPP) files:

1. **Resource Report Generator** (`resource_report.py`) - GUI application using MPXJ (Java-based)
2. **Pure Python MPP Reader** (`mpp_reader.py`) - Native Python implementation using olefile

---

## Component Status

### 1. Resource Report Generator (MPXJ-based)

**Status**: ✅ Complete and Production Ready

| Feature | Status |
|---------|--------|
| GUI file picker | ✅ Working |
| MPP/XML/MPX file support | ✅ Working |
| Resource extraction | ✅ Working |
| Weekly hours breakdown | ✅ Working |
| HTML report generation | ✅ Working |
| Stacked bar chart | ✅ Working |
| Cumulative line overlay | ✅ Working |
| PyInstaller packaging | ✅ Working |
| macOS app bundle | ✅ Working |

**Requirements**: Java JDK 11+, Python 3.11+, mpxj, jpype1

### 2. Pure Python MPP Reader

**Status**: ✅ Functional with 100% work hours match

The pure Python reader successfully extracts data from MPP14+ files without requiring Java, achieving exact match with MPXJ output for work hours (15,635 hours in test file).

#### Implemented Features

| Entity | Feature | Status |
|--------|---------|--------|
| **Tasks** | Name, ID, Unique ID | ✅ Complete |
| | Start/Finish dates | ✅ Complete |
| | Duration, Work hours | ✅ Complete |
| | Outline level, Hierarchy | ✅ Complete |
| | Priority (0-1000) | ✅ Complete |
| | Summary task flag | ✅ Complete |
| | Constraint type (ASAP/ALAP/MSO/MFO/SNET/SNLT/FNET/FNLT) | ✅ Complete |
| | Constraint date | ✅ Complete |
| | Parent task linking | ✅ Complete |
| **Resources** | Name, ID, Type | ✅ Complete |
| | Initials, Group | ✅ Complete |
| | Work/Material/Cost types | ✅ Complete |
| **Assignments** | Task/Resource linking | ✅ Complete |
| | Work hours | ✅ Complete |
| | Units allocation | ✅ Complete |
| | Start/Finish dates | ✅ Complete |
| **Predecessors** | Link type (FS/SS/FF/SF) | ✅ Complete |
| | Lag duration | ✅ Complete |
| **Calendars** | Name, Working days | ✅ Complete |
| | Exception names | ✅ Complete |
| **Agile** | Board columns | ✅ Complete |
| | Sprint definitions | ✅ Complete |

#### Partially Implemented / Identified

| Feature | Status | Notes |
|---------|--------|-------|
| Actual Start/Finish | ⚠️ Identified | Offsets 150-162 |
| Early/Late Start/Finish | ⚠️ Identified | Offsets 158/162 |
| Percent Complete | ⚠️ Identified | Test file has 0% for all tasks |
| Cost fields | ⚠️ Identified | VarMeta flag 0x029B, test file has no costs |
| WBS code | ⚠️ Identified | VarMeta flag 0x04E3 |
| Calendar exception dates | ⚠️ Identified | GUID-based encoding |
| Resource rates | ⚠️ Identified | Sparse storage pattern |

#### Not Implemented

| Feature | Reason |
|---------|--------|
| Time-phased data | Complex encoding in Fixed2Data |
| Baseline fields | GUID-based encoding in Fixed2Data |
| Custom fields | Enterprise feature, not in test file |
| Task notes (RTF) | Parsing available, not decoded |

---

## Project Files

### Core Application
| File | Purpose |
|------|---------|
| `resource_report.py` | Main GUI application (MPXJ-based) |
| `mpp_reader.py` | Pure Python MPP reader |
| `build.py` | PyInstaller build script |
| `extract_mpp.py` | Standalone extraction utility |

### Documentation
| File | Purpose |
|------|---------|
| `CLAUDE.md` | Project configuration for Claude Code |
| `PATTERN_DISCOVERY.md` | Reverse-engineering methodology (11 phases) |
| `REMAINING_ENTITIES.md` | Field mapping status and priorities |
| `PROJECT_STATUS.md` | This summary document |

### Build Artifacts
| Path | Description |
|------|-------------|
| `dist/ResourceReport` | Standalone executable (macOS/Linux) |
| `dist/ResourceReport.app` | macOS application bundle |
| `jre/` | Bundled Java Runtime |

---

## Technical Discoveries

### MPP File Format (Phase 1-11)

The MPP file uses OLE2 Compound Document format with the following key discoveries:

1. **Storage Structure**: Main storage with `TBknd*` entity directories
2. **Record Sizes**: Task=202 bytes, Resource=120 bytes, Assignment=110 bytes
3. **Date Encoding**: `value / 65536 = days since 1983-12-31`
4. **Work Encoding**: `value / 60000 = hours`
5. **VarMeta Mapping**: Field type flags correlate with XML schema field IDs

### Key Field Offsets (Task FixedData)

| Offset | Field | Type |
|--------|-------|------|
| 18 | Outline Level | int16 |
| 32 | Constraint Date | int32 (MPP date) |
| 34 | Constraint Type | byte (0-7) |
| 48 | Task ID | int32 |
| 52 | Unique ID | int32 |
| 56 | Work | double |
| 126 | Priority | int16 |
| 132 | Duration | int32 |
| 144 | Start | int32 (MPP date) |
| 148 | Finish | int32 (MPP date) |
| 188 | Summary Flag | byte |

### VarMeta Field Type Flags

| Flag | Field |
|------|-------|
| 0x000E | TaskName |
| 0x007C | TaskNotes |
| 0x04E3 | TaskWBS |
| 0x0001 | ResourceName |
| 0x0002 | ResourceInitials |
| 0x029B | AssignmentCost |

---

## Test Results

**Test File**: EGNC Moriah Energy Center Meter Station 8.6.25 cp.mpp

| Metric | Value |
|--------|-------|
| Tasks | 63 |
| Resources | 11 |
| Assignments | 167 |
| Predecessors | 51 |
| Total Hours | 15,635 (100% match with MPXJ) |
| Summary Tasks | 25 |
| Constrained Tasks | 14 |
| Milestones | 8 |

---

## Future Work

### High Priority
1. Test with files containing actual progress (% complete)
2. Test with files containing cost data
3. Decode calendar exception dates (GUID encoding)

### Medium Priority
1. Extract time-phased data
2. Parse task notes (RTF format)
3. Link outline codes to tasks

### Low Priority
1. Enterprise custom fields
2. Attachments and conversations
3. Labels and checklist items

---

## Usage

### Resource Report Generator (GUI)
```bash
python resource_report.py
```

### Pure Python Reader (Library)
```python
from mpp_reader import MPPReader

reader = MPPReader("project.mpp")
project = reader.read()

for task in project.tasks:
    print(f"{task.name}: {task.duration_minutes/60:.1f}h")
    if task.constraint_type > 0:
        print(f"  Constraint: {task.constraint_type}")

for resource in project.resources:
    print(f"{resource.name} ({resource.type})")

total_hours = sum(a.work_minutes/60 for a in project.assignments)
print(f"Total: {total_hours:.1f} hours")
```

---

## References

- [MPXJ Library](https://www.mpxj.org/)
- [olefile Documentation](https://olefile.readthedocs.io/)
- [MS Project XML Schema](https://learn.microsoft.com/en-us/office-project/xml-data-interchange/)
- [OLE2 Specification](https://docs.microsoft.com/en-us/openspecs/windows_protocols/ms-cfb/)
