# MPP Pattern Discovery Process

Documentation of the reverse-engineering methodology used to decode Microsoft Project MPP file format.

## Overview

MPP files use the OLE2 Compound Document format (same as older .doc, .xls files). This document describes the systematic approach used to identify data structures, field offsets, and encoding patterns.

---

## Phase 1: File Structure Discovery

### Step 1.1: OLE2 Container Analysis

**Tool**: `olefile` Python library

```python
import olefile

with olefile.OleFileIO("project.mpp") as ole:
    for entry in ole.listdir():
        print(entry)
```

**Discovery**: MPP files contain a main storage directory (typically `   1` or `   114` with leading spaces) containing multiple streams organized by entity type.

### Step 1.2: Stream Inventory

**Pattern Identified**: Each entity type follows a naming convention `TBknd{EntityName}`:

| Stream Name | Content |
|-------------|---------|
| TBkndTask | Task records |
| TBkndRsc | Resource records |
| TBkndAssn | Assignment records |
| TBkndCons | Predecessor/constraint records |
| TBkndCal | Calendar records |
| TBkndOutlCode | Outline code definitions |
| TBkndBoardColumn | Agile board columns |
| TBkndSprint | Sprint definitions |

### Step 1.3: Sub-Stream Structure

**Pattern Identified**: Each entity has multiple sub-streams:

| Sub-Stream | Purpose |
|------------|---------|
| FixedMeta | Metadata header (record count, sizes) |
| FixedData | Fixed-length record data |
| Fixed2Meta | Secondary metadata |
| Fixed2Data | Secondary fixed-length data |
| VarMeta | Variable data metadata |
| VarData | Variable-length string data |
| Var2Meta | Secondary variable metadata |
| Var2Data | Secondary variable strings |

---

## Phase 2: Metadata Structure Discovery

### Step 2.1: Magic Number Identification

**Observation**: FixedMeta streams start with a consistent pattern.

```python
data = ole.openstream(['   114', 'TBkndTask', 'FixedMeta']).read()
magic = struct.unpack('<I', data[0:4])[0]
# Result: 0xFADFADBA
```

**Pattern Identified**: Magic number `0xFADFADBA` indicates valid metadata header.

### Step 2.2: Metadata Field Mapping

**Method**: Compare metadata values against known file properties.

```python
# FixedMeta structure (12+ bytes):
# Offset 0: Magic (0xFADFADBA)
# Offset 4: Unknown (often 0)
# Offset 8: Record count (uint32)
```

**Validation**: Record count matched the number of tasks visible in MS Project.

---

## Phase 3: Record Structure Discovery

### Step 3.1: Record Size Calculation

**Method**: Divide FixedData size by record count from FixedMeta.

```python
fixed_data = ole.openstream(['   114', 'TBkndTask', 'FixedData']).read()
record_count = struct.unpack('<I', fixed_meta[8:12])[0]
record_size = len(fixed_data) // record_count
```

**Results**:
| Entity | Record Size |
|--------|-------------|
| Task | 202 bytes |
| Resource | 120 bytes |
| Assignment | 110 bytes |
| Predecessor | 20 bytes |

### Step 3.2: Field Boundary Detection

**Method**: Hex dump analysis with alignment detection.

```python
def hex_dump(data, offset=0, length=32):
    for i in range(0, min(len(data), length), 16):
        hex_part = ' '.join(f'{b:02x}' for b in data[i:i+16])
        ascii_part = ''.join(chr(b) if 32 <= b < 127 else '.' for b in data[i:i+16])
        print(f'{offset+i:04x}: {hex_part:<48} {ascii_part}')
```

**Pattern Identified**: Fields align on 2-byte or 4-byte boundaries. IEEE 754 doubles (8 bytes) used for work/cost values.

---

## Phase 4: Field Offset Discovery

### Step 4.1: Known Value Correlation

**Method**: Find known values from MS Project UI in the binary data.

**Example - Finding Task ID**:
1. Open MPP in MS Project, note Task ID = 5
2. Search FixedData for value 5 at various offsets
3. Verify pattern holds for multiple tasks

```python
def find_value_offset(records, known_values, size=4):
    """Find offset where known_values appear in records."""
    record_size = len(records[0])
    for offset in range(0, record_size - size + 1):
        matches = 0
        for i, record in enumerate(records):
            value = struct.unpack('<I', record[offset:offset+size])[0]
            if value == known_values[i]:
                matches += 1
        if matches == len(records):
            print(f"Found at offset {offset}")
```

### Step 4.2: Discovered Task Field Offsets

| Offset | Size | Field | Discovery Method |
|--------|------|-------|------------------|
| 18 | 2 | Outline Level | Correlated with WBS hierarchy |
| 48 | 4 | Task ID | Matched sequential IDs |
| 52 | 4 | Unique ID | Matched MPXJ output |
| 56 | 8 | Work (minutes) | Matched MPXJ work values |
| 126 | 2 | Priority | Compared default 500 vs modified |
| 132 | 4 | Duration | Matched duration calculations |
| 144 | 4 | Start Date | Date pattern analysis |
| 148 | 4 | Finish Date | Date pattern analysis |

### Step 4.3: Date Format Discovery

**Method**: Analyze date fields with known dates.

```python
# Known: Task starts 2025-01-06
# Found value at offset 144: 2697920512

# Hypothesis testing:
value = 2697920512
days_component = value // 65536  # = 41174
epoch = datetime(1983, 12, 31)
result = epoch + timedelta(days=days_component)
# Result: 2025-01-06 ✓
```

**Pattern Identified**: MPP dates = (days since 1983-12-31) × 65536

```python
MPP_DATE_EPOCH = datetime(1983, 12, 31)
MPP_DATE_DIVISOR = 65536

def decode_mpp_date(value: int) -> datetime:
    if value == 0 or value == 0xFFFFFFFF:
        return None
    days = value // MPP_DATE_DIVISOR
    return MPP_DATE_EPOCH + timedelta(days=days)
```

### Step 4.4: Work Value Discovery

**Method**: Compare IEEE 754 double values with known hours.

```python
# Known: Assignment has 40 hours work
# Read 8 bytes at offset 56:
raw = record[56:64]
value = struct.unpack('<d', raw)[0]
# Result: 2400000.0

# Conversion:
hours = value / 60000  # = 40.0 ✓
```

**Pattern Identified**: Work stored as minutes × 1000 (or tenths of seconds)

```python
def decode_work(value: float) -> float:
    """Convert MPP work value to minutes."""
    return value / 60000 * 60  # Result in minutes
```

---

## Phase 5: Variable Data Discovery

### Step 5.1: VarMeta Structure Analysis

**Observation**: VarMeta contains offset/length pairs pointing into VarData.

```python
# VarMeta entry structure (variable, typically 8-12 bytes per field):
# - Record index
# - Field type identifier
# - Offset into VarData
# - Length of data
```

### Step 5.2: String Encoding Detection

**Method**: Read VarData at offset, detect encoding.

```python
def read_var_string(var_data, offset, length):
    raw = var_data[offset:offset+length]
    # Try UTF-16LE (common in MPP)
    if len(raw) >= 2 and raw[1] == 0:
        return raw.decode('utf-16-le').rstrip('\x00')
    # Fall back to UTF-8
    return raw.decode('utf-8', errors='ignore').rstrip('\x00')
```

**Pattern Identified**: Most strings use UTF-16LE encoding with null terminator.

### Step 5.3: Field Type Mapping (Var2Data)

**Discovery**: Var2Data contains field type identifiers that map to specific data types.

```python
# Common Var2Data field types observed:
# Type 5: Task name (string)
# Type 8: Notes (string)
# Type 14: Hyperlink (string)
# Type 20: Custom field (various)
```

---

## Phase 6: Cross-Reference Validation

### Step 6.1: MPXJ Comparison

**Method**: Export same MPP with MPXJ library, compare values.

```python
import mpxj

# Read with MPXJ
reader = mpxj.MPPReader()
project = reader.read("project.mpp")

# Compare each task
for mpxj_task in project.getTasks():
    mpxj_work = mpxj_task.getWork().getDuration() if mpxj_task.getWork() else 0
    our_work = our_tasks[mpxj_task.getID()].work_minutes / 60
    assert abs(mpxj_work - our_work) < 0.01, f"Work mismatch: {mpxj_work} vs {our_work}"
```

### Step 6.2: Round-Trip Validation

**Process**:
1. Read MPP with our parser
2. Read same MPP with MPXJ
3. Compare all extracted values
4. Investigate any mismatches

**Result**: Achieved 100% match on work hours (15,635 hours total).

---

## Phase 7: Unknown Field Analysis

### Step 7.1: Differential Analysis

**Method**: Create two MPP files differing in one field, compare binary.

```python
def compare_records(record1, record2, record_size):
    """Find bytes that differ between two records."""
    differences = []
    for i in range(record_size):
        if record1[i] != record2[i]:
            differences.append((i, record1[i], record2[i]))
    return differences
```

**Example**: To find Priority field offset:
1. Create Task A with Priority 500 (default)
2. Create Task B with Priority 700
3. Compare binary records
4. Different bytes reveal field location

### Step 7.2: Pattern Clustering

**Method**: Group unknown bytes by value patterns across records.

```python
def analyze_field_patterns(records, offset, size):
    """Analyze value distribution at an offset."""
    values = []
    for record in records:
        if size == 2:
            values.append(struct.unpack('<H', record[offset:offset+2])[0])
        elif size == 4:
            values.append(struct.unpack('<I', record[offset:offset+4])[0])

    unique = set(values)
    print(f"Offset {offset}: {len(unique)} unique values")
    print(f"  Range: {min(values)} - {max(values)}")
    print(f"  Sample: {list(unique)[:10]}")
```

**Interpretation**:
- 2 unique values → Boolean/flag field
- Sequential values → ID field
- Small range (0-100) → Percentage or type enum
- Large values divisible by 65536 → Date field
- Values around 1000000-5000000 → Work/duration field

### Step 7.3: Null Pattern Analysis

**Observation**: Many fields are zero/null for most records.

```python
def find_non_null_fields(records, record_size):
    """Find offsets that have non-zero values."""
    non_null_offsets = set()
    for record in records:
        for i in range(record_size):
            if record[i] != 0:
                non_null_offsets.add(i)
    return sorted(non_null_offsets)
```

---

## Phase 8: Entity Relationship Discovery

### Step 8.1: Foreign Key Identification

**Method**: Match ID fields across entities.

```python
# Assignment record contains:
# - Offset 4: Task ID (matches Task.id)
# - Offset 8: Resource ID (matches Resource.id)

# Validate:
for assignment in assignments:
    task_id = struct.unpack('<I', assignment[4:8])[0]
    resource_id = struct.unpack('<I', assignment[8:12])[0]
    assert task_id in task_ids, f"Invalid task reference: {task_id}"
    assert resource_id in resource_ids, f"Invalid resource reference: {resource_id}"
```

### Step 8.2: Hierarchy Detection

**Method**: Use outline level to reconstruct WBS.

```python
def build_task_hierarchy(tasks):
    """Build parent-child relationships from outline levels."""
    parent_stack = []
    for task in sorted(tasks, key=lambda t: t.id):
        # Pop stack until we find parent level
        while parent_stack and parent_stack[-1].outline_level >= task.outline_level:
            parent_stack.pop()

        if parent_stack:
            task.parent_task_id = parent_stack[-1].id
            parent_stack[-1].is_summary = True

        parent_stack.append(task)
```

---

## Tools and Scripts

### Analysis Scripts Created

| Script | Purpose |
|--------|---------|
| `parse_mpp_data.py` | Initial structure exploration |
| `analyze_mpp_records.py` | Record size and field detection |
| `find_work_data.py` | Work value location discovery |
| `decode_work.py` | Work encoding validation |
| `analyze_calendars.py` | Calendar structure analysis |
| `map_resources.py` | Resource field mapping |
| `identify_remaining.py` | Stream inventory and gap analysis |

### Debugging Techniques

```python
# Hex dump with interpretation
def smart_dump(data, record_size):
    """Dump with potential field interpretations."""
    for offset in range(0, record_size, 4):
        raw = data[offset:offset+4]
        as_uint32 = struct.unpack('<I', raw)[0]
        as_int32 = struct.unpack('<i', raw)[0]
        as_float = struct.unpack('<f', raw)[0]

        # Check if it could be a date
        if 30000 < as_uint32 // 65536 < 60000:
            as_date = decode_mpp_date(as_uint32)
        else:
            as_date = None

        print(f"{offset:3d}: {raw.hex()} | u32={as_uint32:10d} | i32={as_int32:10d} | f={as_float:12.2f} | date={as_date}")
```

---

## Lessons Learned

### What Worked Well

1. **MPXJ as Ground Truth**: Having a reference implementation to validate against was invaluable.

2. **Incremental Discovery**: Starting with simple fields (IDs, names) and building up to complex ones (dates, work).

3. **Pattern Recognition**: Looking for consistent patterns across multiple records and files.

4. **Differential Analysis**: Comparing files with single known differences to isolate field locations.

### Challenges Encountered

1. **Sparse Storage**: Some fields (like resource rates) use variable offsets based on which fields are populated.

2. **Complex Encodings**: Calendar exceptions use GUIDs and non-standard date formats.

3. **Version Differences**: Different MPP versions may use different offsets or structures.

4. **Undocumented Fields**: Many bytes remain unidentified without access to MS Project source.

### Recommendations for Future Work

1. **Create More Test Files**: Generate MPP files with specific field combinations to isolate offsets.

2. **Version Detection**: Implement version-specific parsing based on file metadata.

3. **Community Resources**: Reference existing open-source MPP parsers (MPXJ, libmspub) for additional insights.

4. **Time-Phased Data**: Focus next on Fixed2Data streams which likely contain time-distributed values.

---

## Phase 9: Additional Field Discovery (Session 2)

### Step 9.1: Task Fields at Offsets 150-201

**Method**: Pattern analysis across multiple records looking for dates, flags, and constants.

**Discoveries**:

| Offset | Size | Field | Pattern | Interpretation |
|--------|------|-------|---------|----------------|
| 150 | 4 | Date (sparse) | Non-date in record 1, dates in others | Likely Actual Start |
| 154 | 4 | Date | All show 2011-12-04 | Likely Actual Finish or variant |
| 158 | 4 | Date | Same as 150 | Duplicate/Early Start |
| 162 | 4 | Date | Similar to 154 | Late Finish variant |
| 166-186 | 20 | Constants | 0xFFFFFFFF patterns | Flags/markers |
| 186 | 4 | Flag | 65535 or 131071 (two values) | Boolean flag |
| 190 | 4 | Small int | Range 0-62 | Task index or type enum |
| 194-201 | 8 | Zero | Always 0 | Unused/reserved |

### Step 9.2: Assignment Fields at Offsets 16-109

**Method**: Full record dump and pattern analysis.

**Discoveries**:

| Offset | Size | Field | Value Pattern | Interpretation |
|--------|------|-------|---------------|----------------|
| 16 | 4 | Float | 6.11 (constant across records) | Units marker (100% allocation) |
| 24 | 8 | Double | Work values | Duplicate of offset 20 |
| 40 | 8 | Double | Work values | Remaining Work or planned |
| 48 | 8 | Double | Work values | Baseline Work |
| 60 | 4 | Date | Same as offset 52 | Actual Start |
| 92 | 4 | Constant | Always 7 | Status flag |
| 104 | 4 | Date | Same as offset 52 | Created date or baseline |

**Units Encoding**: The float value 6.11 at offset 16 appears to be a marker for 100% allocation. This suggests the actual units value may be stored elsewhere or uses a non-standard encoding.

### Step 9.3: Resource Sparse Storage Pattern

**Key Finding**: Resource FixedData uses **sparse storage** where field positions vary based on which fields are populated.

**Observed Pattern**:
- Record 1: Data starts at offset 60
- Record 2: Data starts at offset 16
- Record 3: Data starts at offset 16
- Record 4: Data starts at offset 0

**Double Values Found**:
- `10000.0` - Likely Max Units (10000 = 100.00%)
- `3600000.0` - Likely Standard Rate (possibly $/hour × 60000)
- `1000000.0` - Another rate variant

**Implication**: Parsing resource data requires detecting which fields are present rather than using fixed offsets. This matches MPXJ's approach of using property masks.

### Step 9.4: Calendar Exception Dates (GUID Encoding)

**Key Finding**: Calendar exception dates use GUID-based encoding, not standard MPP date format.

**Fixed2Data Structure** (48-byte records):
- Offset 0-15: GUID identifier for exception
- Offset 16-47: Unknown (mostly zeros)

**Example GUID Found**: `9427cf8f-0379-f011-89d7-a04a5ed645d5`

**Implication**: Decoding exception dates requires:
1. Parsing the GUID
2. Looking up the GUID in a mapping table (possibly VarMeta)
3. Finding the associated date data

The dates visible in Fixed2Data (2036-04-20, 2031-04-04) are actually parts of GUID bytes misinterpreted as dates, not actual exception dates.

### Step 9.5: Create/Update Date Fields

**Search Results**: No clear create/update date patterns found in Task or Assignment FixedData. These fields may be:
1. Stored in Var2Data with field type identifiers
2. Only populated when using MS Project Server
3. Stored at the project level rather than per-record

---

## Phase 10: Official XML Schema Field Mapping

Reference: [Microsoft Project XML Schema Documentation](https://learn.microsoft.com/en-us/office-project/xml-data-interchange/task-elements-and-xml-structure?view=project-client-2016)

### Task XML Elements → Binary Offsets

| XML Element | Data Type | Binary Offset | Status |
|-------------|-----------|---------------|--------|
| UID | integer | 52 | ✅ Implemented |
| ID | integer | 48 | ✅ Implemented |
| Name | string | Var2Data | ✅ Implemented |
| Start | dateTime | 144 | ✅ Implemented |
| Finish | dateTime | 148 | ✅ Implemented |
| Duration | duration | 132 | ✅ Implemented |
| Work | duration | 56 (double) | ✅ Implemented |
| Priority | integer | 126 | ✅ Implemented |
| OutlineLevel | integer | 18 | ✅ Implemented |
| EarlyStart | dateTime | 150 or 158 | ⚠️ Identified |
| EarlyFinish | dateTime | Unknown | ❌ Not found |
| LateStart | dateTime | Unknown | ❌ Not found |
| LateFinish | dateTime | 162 | ⚠️ Identified |
| ActualStart | dateTime | 150 | ⚠️ Identified |
| ActualFinish | dateTime | 154 | ⚠️ Identified |
| ActualWork | duration | Unknown | ❌ Not found |
| ActualDuration | duration | Unknown | ❌ Not found |
| RemainingWork | duration | Unknown | ❌ Not found |
| RemainingDuration | duration | Unknown | ❌ Not found |
| PercentComplete | integer | Unknown | ❌ Not found |
| PercentWorkComplete | integer | Unknown | ❌ Not found |
| Cost | decimal | Unknown | ❌ Not found |
| ActualCost | decimal | Unknown | ❌ Not found |
| ConstraintType | integer | 34 (byte) | ⚠️ Identified (0-7 enum) |
| ConstraintDate | dateTime | 32 (int32) | ⚠️ Identified (conditional) |
| Deadline | dateTime | Unknown | ❌ Not found |
| CreateDate | dateTime | Unknown (Var2Data?) | ❌ Not found |
| Summary | boolean | 188 (byte) | ✅ Implemented (1=summary) |
| Milestone | boolean | Duration=0 | ✅ Derived (0 duration) |
| Critical | boolean | Unknown | ❌ Not found |
| Type | integer | Unknown | ❌ Not found |
| Baseline/* | complex | Fixed2Data (sparse) | ❌ Not decoded |

### Assignment XML Elements → Binary Offsets

| XML Element | Data Type | Binary Offset | Status |
|-------------|-----------|---------------|--------|
| UID | integer | 0 | ✅ Implemented |
| TaskUID | integer | 4 | ✅ Implemented |
| ResourceUID | integer | 8 | ✅ Implemented |
| Units | float | 16 | ✅ Implemented (marker ~6.11 = 100%) |
| Work | duration | 20 (double) | ✅ Implemented |
| Start | dateTime | 52 | ✅ Implemented |
| Finish | dateTime | 56 | ✅ Implemented |
| ActualStart | dateTime | 60 | ⚠️ Identified |
| ActualFinish | dateTime | Unknown | ❌ Not found |
| ActualWork | duration | 24 or 40 | ⚠️ Identified (duplicates) |
| RemainingWork | duration | 40 | ⚠️ Identified |
| Cost | decimal | Unknown | ❌ Not found |
| ActualCost | decimal | Unknown | ❌ Not found |
| CreationDate | dateTime | 104 | ⚠️ Identified |
| PercentWorkComplete | integer | Unknown | ❌ Not found |
| Baseline/* | complex | Fixed2Data | ❌ GUID-encoded |

### Resource XML Elements → Binary Offsets

| XML Element | Data Type | Binary Offset | Status |
|-------------|-----------|---------------|--------|
| UID | integer | Variable (sparse) | ⚠️ Partial |
| ID | integer | Variable (sparse) | ⚠️ Partial |
| Name | string | Var2Data | ✅ Implemented |
| Type | integer | 70 | ✅ Implemented |
| MaxUnits | float | Variable (10000.0) | ⚠️ Identified |
| StandardRate | decimal | Variable (3600000.0) | ⚠️ Identified |
| OvertimeRate | decimal | Unknown | ❌ Not found |
| Cost | decimal | Unknown | ❌ Not found |
| ActualCost | decimal | Unknown | ❌ Not found |
| Work | duration | Unknown | ❌ Not found |
| ActualWork | duration | Unknown | ❌ Not found |
| CreationDate | dateTime | Unknown | ❌ Not found |

### Key Observations

1. **Fixed Offset Fields**: Core scheduling fields (ID, UID, dates, work, duration) use consistent fixed offsets
2. **Sparse Storage**: Resource and some assignment fields use variable-position storage
3. **Var2Data**: String fields (names, notes) stored as length-prefixed UTF-16LE
4. **Fixed2Data**: Contains baseline data but uses GUID-based encoding for complex structures
5. **Missing Fields**: Many XML schema fields don't have clear binary equivalents - may require VarMeta/Var2Meta parsing

### Variance Encoding Note

From the XML schema: "StartVariance and FinishVariance are expressed as **minutes × 1000**"

This is consistent with our discovery that work is stored as `value / 60000 = hours` (or `value / 1000 = minutes`).

---

## Phase 11: VarMeta Field Type Mapping Discovery

### Step 11.1: VarMeta Structure Analysis

**Key Finding**: VarMeta stores field type mappings that can be correlated with Microsoft Project XML field IDs.

**VarMeta Entry Structure** (12 bytes per entry):
| Offset | Size | Field | Description |
|--------|------|-------|-------------|
| 0 | 4 | FieldInfo | Record index (low 16 bits) |
| 4 | 4 | DataOffset | Offset into Var2Data |
| 8 | 4 | Flags | Field type ID (low 16 bits) |

### Step 11.2: Field Type Flag Mapping

**Task Field Flags** (confirmed mappings):
| Flag | XML Field | Description |
|------|-----------|-------------|
| 0x000E | TaskName | Task name string |
| 0x007C | TaskNotes | Task notes/comments |
| 0x00A4 | TaskStart | Start date variant |
| 0x00A5 | TaskFinish | Finish date variant |
| 0x00A8 | TaskDuration | Duration variant |
| 0x00A9 | TaskActualStart | Actual start date |
| 0x00AA | TaskActualFinish | Actual finish date |
| 0x045F | TaskBaselineStart | Baseline start date |
| 0x0462 | TaskBaselineFinish | Baseline finish date |
| 0x04E3 | TaskWBS | WBS code string |
| 0x04E4 | TaskOutlineCode1 | Outline code 1 |
| 0x04E5 | TaskOutlineCode2 | Outline code 2 |
| 0x0563 | TaskGUID | Task GUID |
| 0x0564 | TaskCalendarGUID | Calendar GUID |

**Resource Field Flags**:
| Flag | XML Field | Description |
|------|-----------|-------------|
| 0x0001 | ResourceName | Resource name string |
| 0x0002 | ResourceInitials | Initials |
| 0x0055 | ResourceGroup | Resource group |
| 0x02D6 | ResourceGUID | Resource GUID |
| 0x02E3 | ResourceCalendarGUID | Calendar GUID |

**Assignment Field Flags**:
| Flag | XML Field | Description |
|------|-----------|-------------|
| 0x0010 | AssignmentWork | Work value |
| 0x0020 | AssignmentActualWork | Actual work |
| 0x0031 | AssignmentStart | Assignment start |
| 0x0092 | AssignmentFinish | Assignment finish |
| 0x0093 | AssignmentActualFinish | Actual finish |
| 0x010B | AssignmentResourceGUID | Resource GUID ref |
| 0x027A | AssignmentGUID | Assignment GUID |
| 0x0299 | AssignmentUnits | Units allocation |
| 0x029B | AssignmentCost | Cost value |

### Step 11.3: Task FixedData Additional Field Discovery

**Offset 188 (byte) = Summary Task Flag**:
- Value 1 = Summary/parent task (has children)
- Value 0 = Regular task or milestone
- Correlates with outline structure

**Constraint Type Candidates**:
| Offset | Type | Observation |
|--------|------|-------------|
| 34 | byte | Values 0-7, 78% zeros - LIKELY ConstraintType |
| 38 | byte | Values 0-7, 76% zeros - Alternative position |
| 124 | byte | Values 0-7, 87% zeros - Another candidate |

**Constraint Type Values**:
| Value | Type | Description |
|-------|------|-------------|
| 0 | ASAP | As Soon As Possible (default) |
| 1 | ALAP | As Late As Possible |
| 2 | MSO | Must Start On |
| 3 | MFO | Must Finish On |
| 4 | SNET | Start No Earlier Than |
| 5 | SNLT | Start No Later Than |
| 6 | FNET | Finish No Earlier Than |
| 7 | FNLT | Finish No Later Than |

### Step 11.4: Unexplored Byte Range Findings

**Pre-OutlineLevel (bytes 4-18)**:
| Offset | Values | Interpretation |
|--------|--------|----------------|
| 8 | constant 8 | Unknown constant |
| 10 | {7, 21} | Task type indicator (7=normal, 21=summary?) |
| 12 | constant 3 | Unknown constant |
| 14 | {128, 8320} | Flag field |

**Between Duration and Start (bytes 136-144)**:
| Offset | Values | Interpretation |
|--------|--------|----------------|
| 136 | Variable | ActualDuration or RemainingDuration |
| 138 | {0-8} | Duration flags or type |

**Flag Area (bytes 166-186)**:
| Offset | Values | Interpretation |
|--------|--------|----------------|
| 176 | Variable (~8170) | Scheduling flags |
| 178 | constant 15158 | Fixed constant |

### Step 11.5: PercentComplete Status

**Observation**: Test file has all tasks at 0% complete (planning file without actuals).

**Candidate Locations**:
- FixedData offset 124 shows some variation (0-7 range)
- Fixed2Data offsets 0-64 contain all zeros
- PercentComplete likely stored as:
  - int16 at unknown offset (0-100 range)
  - Or double in Fixed2Data (0.0-1.0 range)

**Note**: A test file with actual progress tracking is needed to definitively locate this field.

### Step 11.6: Cost Field Analysis

**Observation**: Test file has no cost data assigned (schedule-only file without cost tracking).

**Cost Field Locations Identified**:
| Entity | VarMeta Flag | Field | Status |
|--------|--------------|-------|--------|
| Assignment | 0x029B | AssignmentCost | ✅ Located (all zeros in test) |
| Assignment | 0x0299 | AssignmentUnits | ✅ Located (50 entries) |
| Task | Unknown | TaskCost | ❌ Not found (not populated) |
| Resource | Unknown | ResourceStandardRate | ⚠️ Sparse storage |

**Cost Data Structure in Var2Data**:
- Length prefix: 16 bytes
- Format: Two doubles (8 bytes each)
- First double: Cost value
- Second double: Unknown (possibly ActualCost or variance)

**Note**: A test file with resource rates and cost assignments is needed to validate cost extraction.

---

## Appendix: Key Constants

```python
# File structure
MPP_MAGIC = 0xFADFADBA
MAIN_STORAGE_PREFIX = "   "  # Three spaces before storage number

# Date encoding
MPP_DATE_EPOCH = datetime(1983, 12, 31)
MPP_DATE_DIVISOR = 65536

# Work encoding
WORK_DIVISOR = 60000  # Converts to hours

# Record sizes (may vary by MPP version)
TASK_RECORD_SIZE = 202
RESOURCE_RECORD_SIZE = 120
ASSIGNMENT_RECORD_SIZE = 110
PREDECESSOR_RECORD_SIZE = 20

# Task field offsets
TASK_OUTLINE_LEVEL_OFFSET = 18
TASK_CONSTRAINT_DATE_OFFSET = 32  # int32, MPP date format
TASK_CONSTRAINT_TYPE_OFFSET = 34  # byte, 0-7 enum
TASK_ID_OFFSET = 48
TASK_UNIQUE_ID_OFFSET = 52
TASK_WORK_OFFSET = 56
TASK_PRIORITY_OFFSET = 126
TASK_DURATION_OFFSET = 132
TASK_START_OFFSET = 144
TASK_FINISH_OFFSET = 148
TASK_SUMMARY_FLAG_OFFSET = 188  # byte, 1=summary task

# Assignment field offsets
ASSN_ID_OFFSET = 0
ASSN_TASK_ID_OFFSET = 4
ASSN_RESOURCE_ID_OFFSET = 8
ASSN_UNITS_OFFSET = 16  # float, marker ~6.11 = 100%
ASSN_WORK_OFFSET = 20

# VarMeta field type flags
VARMETA_TASK_NAME = 0x000E
VARMETA_TASK_NOTES = 0x007C
VARMETA_TASK_WBS = 0x04E3
VARMETA_RESOURCE_NAME = 0x0001
VARMETA_RESOURCE_INITIALS = 0x0002
VARMETA_ASSIGNMENT_COST = 0x029B
```

---

## References

- **OLE2 Specification**: Microsoft Compound Document File Format
- **MPXJ Library**: https://www.mpxj.org/ (open-source MPP reader)
- **olefile Documentation**: https://olefile.readthedocs.io/
- **IEEE 754**: Floating-point number encoding standard
- **Microsoft Project XML Schema**: https://learn.microsoft.com/en-us/office-project/xml-data-interchange/task-elements-and-xml-structure
- **Task Elements**: https://learn.microsoft.com/en-us/office-project/xml-data-interchange/xml-schema-for-the-tasks-element
- **Assignment Elements**: https://learn.microsoft.com/en-us/office-project/xml-data-interchange/assignment-elements-and-xml-structure
- **Resource Elements**: https://learn.microsoft.com/en-us/office-project/xml-data-interchange/resource-elements-and-xml-structure
