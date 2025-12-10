# MSP Export - Microsoft Project File Parser

Pure Python library for parsing Microsoft Project files (MPP binary and XML formats) and exporting to JSON.

## Project Structure
```
msp-export/
├── src/
│   ├── msp_export.py      # Main CLI - parse MPP/XML to JSON
│   ├── mpp_reader.py      # Binary MPP parser (no Java required)
│   └── identify_remaining.py  # OLE structure analysis tool
├── test_data/
│   ├── Downtown Bank MPP.mpp  # Test file (binary format)
│   └── Downtown Bank XML.xml  # Same project in XML format
├── docs/
│   ├── PATTERN_DISCOVERY.md   # Reverse-engineering methodology
│   ├── REMAINING_ENTITIES.md  # Field mapping status
│   └── PROJECT_STATUS.md      # Implementation status
├── requirements.txt
└── CLAUDE.md
```

## Tech Stack
- **Python 3.11+**: Core implementation
- **olefile**: OLE2 compound document parsing (for MPP binary)
- **xml.etree**: XML parsing (stdlib, for MS Project XML)

## Features
- **No Java Required**: Pure Python implementation
- **MPP Binary Parsing**: Direct parsing of MPP14+ files (MS Project 2010+)
- **XML Support**: Full MS Project XML format support
- **JSON Export**: Structured JSON output with all project data

### Extracted Data
- Tasks (name, dates, duration, work, hierarchy, priority, constraints)
- Resources (name, type, rates)
- Assignments (task-resource links, work hours, units)
- Predecessors (link types: FS, SS, FF, SF with lag)
- Calendars (working days, exceptions/holidays)
- Agile features (board columns, sprints)

## Usage

### CLI
```bash
# Parse MPP and output JSON to stdout
python src/msp_export.py project.mpp

# Parse to file with pretty printing
python src/msp_export.py project.mpp output.json --pretty

# Parse XML format
python src/msp_export.py project.xml output.json

# Analyze MPP file structure (debugging)
python src/identify_remaining.py project.mpp
```

### Library
```python
from src.mpp_reader import MPPReader

reader = MPPReader("project.mpp")
project = reader.read()

for task in project.tasks:
    print(f"{task.name}: {task.work_minutes/60:.1f}h")

for resource in project.resources:
    print(f"{resource.name} ({['Work','Material','Cost'][resource.type]})")

# Get totals
totals = project.get_resource_totals()
print(f"Total: {sum(totals.values()):.1f} hours")
```

## Development

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Tests
```bash
# Compare MPP vs XML parsing (should produce identical output)
python src/msp_export.py test_data/"Downtown Bank MPP.mpp" /tmp/mpp.json --pretty
python src/msp_export.py test_data/"Downtown Bank XML.xml" /tmp/xml.json --pretty
diff /tmp/mpp.json /tmp/xml.json
```

### Binary Format Discovery
See `docs/PATTERN_DISCOVERY.md` for the reverse-engineering methodology used to decode the MPP binary format.

## Limitations
- **Binary parsing varies by file**: MPP record structures vary (172, 193, 202+ bytes observed). XML parsing is more reliable for unknown files.
- Only tested with MPP14+ files (MS Project 2010 and later)
- Time-phased data (daily work distribution) not extracted from binary
- Calendar exception dates use complex GUID encoding (names extracted, dates partial)
- Resource rates use sparse storage (partial support)
- No write support

## MPP Version Detection

The `detect_version.py` tool analyzes MPP files to determine:
- **Version**: From main storage name (e.g., "   114" = MPP14 = Project 2010+)
- **Record sizes**: Task/Resource/Assignment record byte sizes
- **Features**: Agile board columns, sprints, labels (Project 2019+)

```bash
python src/detect_version.py project.mpp
```

### Known Record Sizes
| Task Record Size | Format | Notes |
|-----------------|--------|-------|
| 172 bytes | Compact | Minimal fields, Downtown Bank test file |
| 193 bytes | Medium | Some UDFs enabled |
| 202 bytes | Standard | Full fields, original mpp_reader target |

Record size varies based on which project features are enabled.

## Binary Format Discovery

Analysis tools in `src/` for reverse-engineering MPP files:
- `detect_version.py` - Version detection and format analysis
- `analyze_mpp.py` - Compare MPP structure with XML ground truth
- `compare_records.py` - Search for known values to identify field offsets
- `decode_varmeta.py` - Analyze VarMeta structure for string mappings
- `explore_var2data.py` - Direct scan of variable data for strings
- `identify_remaining.py` - OLE stream inventory and entity analysis

See `docs/PATTERN_DISCOVERY.md` for methodology.

## Output JSON Schema
```json
{
  "project": {
    "title": "Project Name",
    "author": "Author",
    "start_date": "2025-01-06T00:00:00",
    "finish_date": "2025-03-15T00:00:00"
  },
  "summary": {
    "task_count": 50,
    "resource_count": 10,
    "total_hours": 1500.0
  },
  "tasks": [...],
  "resources": [...],
  "assignments": [...],
  "predecessors": [...],
  "calendars": [...],
  "resource_totals": {"Resource A": 500.0, ...}
}
```

## References
- [MS Project XML Schema](https://learn.microsoft.com/en-us/office-project/xml-data-interchange/)
- [OLE2 Compound Document Format](https://docs.microsoft.com/en-us/openspecs/windows_protocols/ms-cfb/)
- [olefile Documentation](https://olefile.readthedocs.io/)
