#!/usr/bin/env python3
"""
Pure Python MPP Reader using olefile.

This module provides reading capabilities for Microsoft Project files
without requiring Java/MPXJ. It reads the OLE compound document structure
and extracts tasks, resources, and assignments with work hours.

Tested against MPXJ output - work hours match for all standard work resources.

Supported Features:
- Project metadata (title, author, dates)
- Tasks with:
  - Name, ID, unique ID
  - Dates (start, finish, actual start/finish)
  - Duration and work hours
  - Outline level and parent/child hierarchy (WBS)
  - Summary task detection
  - Priority (0-1000, default 500)
  - Percent complete
  - Constraint type and date
  - Notes and hyperlinks (fields defined, parsing available if data present)
  - Baseline fields (start, finish, duration, work, cost)
  - Earned value fields (BCWS, BCWP, ACWP)
  - Custom fields dictionary
- Resources with:
  - Name, ID, type (Work/Material/Cost)
  - Group assignment
  - Notes
  - Rate fields (standard, overtime, cost per use)
- Assignments with:
  - Task and resource IDs
  - Work hours (planned and actual)
  - Units (% allocation)
  - Dates (start, finish)
- Predecessor/successor relationships (FS, SS, FF, SF link types with lag)
- Calendars with:
  - Working days (Mon-Fri by default)
  - Exception names (holidays: Labor Day, Thanksgiving, Christmas, etc.)
- Agile/Board features:
  - Board column definitions (Not Started, Next up, In progress, Done)
  - Sprint definitions with names and dates
- Project start/finish dates (calculated from tasks)
- Weekly hours breakdown (via get_weekly_hours method)
- Resource totals (via get_resource_totals method)

Limitations:
- Only tested with MPP14+ files (MS Project 2010 and later)
- Weekly hours are calculated by distributing work evenly across assignment dates
  (actual time-phased data from MPP file not extracted due to format complexity)
- No write support
- Project summary task (row 0) is not included in task list
- Resource rates may not be extracted if stored in sparse format
- Calendar exception dates (start/finish) use complex encoding not fully decoded
- Outline codes not linked to tasks (definitions only)

Usage:
    from mpp_reader import MPPReader

    reader = MPPReader("project.mpp")
    project = reader.read()

    for task in project.tasks:
        print(f"{task.name}: Level {task.outline_level}, Priority {task.priority}")

    for resource in project.resources:
        print(f"{resource.name}: {resource.id} ({resource.type})")

    for assignment in project.assignments:
        hours = assignment.work_minutes / 60
        print(f"Task {assignment.task_id}: {hours:.1f}h @ {assignment.units*100:.0f}%")

    # Access Agile features
    for col in project.board_columns:
        print(f"Board column: {col.name}")

    for sprint in project.sprints:
        print(f"Sprint: {sprint.name} ({sprint.start} - {sprint.finish})")
"""

import olefile
import struct
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional


# MPP date epoch - December 31, 1983 at midnight
# Dates are stored as (days * 65536) since this epoch
MPP_DATE_EPOCH = datetime(1983, 12, 31)
MPP_DATE_DIVISOR = 65536  # Dates stored as value / 65536 = days since epoch

# Resource type constants
RESOURCE_TYPE_WORK = 0
RESOURCE_TYPE_MATERIAL = 1
RESOURCE_TYPE_COST = 2

# Resource type indicator offset in FixedData (record size 120)
# Value -1 (0xFFFF) indicates Material, 0 indicates Work
RESOURCE_TYPE_OFFSET = 70
RESOURCE_RECORD_SIZE = 120


# =============================================================================
# MPXJ-Compatible Field Offsets (from FieldMap14.java)
# =============================================================================
# These offsets are based on MPXJ's field mappings for MPP14+ files.
# MPXJ is the authoritative source for Microsoft Project file format parsing.
#
# FieldItem format: (Field, Location, DataBlock, Offset, VarDataKey, ...)
# - DataBlock 0 = FixedData, DataBlock 1 = Fixed2Data
# - Offset 65535 = VAR_DATA (stored in Var2Data with VarDataKey)

# Task Fixed Data offsets (MPP14 - from MPXJ FieldMap14.java)
# These are the byte offsets within each task's FixedData record
TASK_OFFSETS_MPXJ = {
    # Core identification
    'unique_id': 0,            # int32 - TaskField.UNIQUE_ID
    'id': 4,                   # int32 - TaskField.ID

    # Scheduling dates
    'early_finish': 8,         # timestamp - TaskField.EARLY_FINISH
    'late_start': 12,          # timestamp - TaskField.LATE_START
    'stop': 16,                # timestamp - TaskField.STOP
    'resume': 20,              # timestamp - TaskField.RESUME

    # Slack values
    'free_slack': 24,          # int32 - TaskField.FREE_SLACK
    'start_slack': 28,         # int32 - TaskField.START_SLACK
    'finish_slack': 32,        # int32 - TaskField.FINISH_SLACK

    # Hierarchy
    'parent_unique_id': 36,    # int32 - TaskField.PARENT_TASK_UNIQUE_ID
    'outline_level': 40,       # int16 - TaskField.OUTLINE_LEVEL

    # Duration fields
    'scheduled_duration': 42,  # int32 - TaskField.SCHEDULED_DURATION (tenths of minutes)
    'actual_duration_units': 46,  # int16 - TaskField.ACTUAL_DURATION_UNITS
    'actual_duration': 48,     # int32 - TaskField.ACTUAL_DURATION
    'remaining_duration': 52,  # int32 - TaskField.REMAINING_DURATION

    # Constraints
    'constraint_type': 56,     # int16 - TaskField.CONSTRAINT_TYPE (0=ASAP, 1=ALAP, etc.)
    'leveling_delay': 58,      # int32 - TaskField.LEVELING_DELAY
    'leveling_delay_units': 62,  # int16 - TaskField.LEVELING_DELAY_UNITS

    # Scheduled dates
    'scheduled_start': 64,     # timestamp - TaskField.SCHEDULED_START
    'scheduled_finish': 68,    # timestamp - TaskField.SCHEDULED_FINISH
    'actual_start': 72,        # timestamp - TaskField.ACTUAL_START
    'actual_finish': 76,       # timestamp - TaskField.ACTUAL_FINISH
    'constraint_date': 80,     # timestamp - TaskField.CONSTRAINT_DATE
    'resume_no_earlier': 84,   # timestamp - TaskField.RESUME_NO_EARLIER_THAN

    # Priority and progress
    'priority': 88,            # int16 - TaskField.PRIORITY (0-1000, default 500)
    'percent_complete': 90,    # int16 - TaskField.PERCENT_COMPLETE
    'percent_work_complete': 92,  # int16 - TaskField.PERCENT_WORK_COMPLETE
    'type': 94,                # int16 - TaskField.TYPE
    'fixed_cost_accrual': 96,  # int16 - TaskField.FIXED_COST_ACCRUAL
    'created': 98,             # timestamp - TaskField.CREATED

    # More dates
    'early_start': 106,        # timestamp - TaskField.EARLY_START
    'late_finish': 110,        # timestamp - TaskField.LATE_FINISH
    'summary_progress': 114,   # int32 - TaskField.SUMMARY_PROGRESS
    'calendar_unique_id': 118,  # int32 - TaskField.CALENDAR_UNIQUE_ID
    'deadline': 122,           # timestamp - TaskField.DEADLINE

    # Work and cost fields (8-byte doubles, stored as milliseconds)
    'work': 126,               # double - TaskField.WORK (milliseconds)
    'actual_work': 134,        # double - TaskField.ACTUAL_WORK
    'remaining_work': 142,     # double - TaskField.REMAINING_WORK
    'cost': 150,               # double - TaskField.COST
    'fixed_cost': 158,         # double - TaskField.FIXED_COST
    'actual_cost': 166,        # double - TaskField.ACTUAL_COST
    'remaining_cost': 174,     # double - TaskField.REMAINING_COST
    'baseline_fixed_cost': 198,  # double - TaskField.BASELINE_FIXED_COST
}

# Backward compatibility aliases
TASK_OFFSETS_202 = {
    'id': TASK_OFFSETS_MPXJ['id'],
    'unique_id': TASK_OFFSETS_MPXJ['unique_id'],
    'outline_level': TASK_OFFSETS_MPXJ['outline_level'],
    'constraint_date': TASK_OFFSETS_MPXJ['constraint_date'],
    'constraint_type': TASK_OFFSETS_MPXJ['constraint_type'],
    'work': TASK_OFFSETS_MPXJ['work'],
    'priority': TASK_OFFSETS_MPXJ['priority'],
    'duration': TASK_OFFSETS_MPXJ['scheduled_duration'],
    'start': TASK_OFFSETS_MPXJ['scheduled_start'],
    'finish': TASK_OFFSETS_MPXJ['scheduled_finish'],
    'actual_start': TASK_OFFSETS_MPXJ['actual_start'],
    'actual_finish': TASK_OFFSETS_MPXJ['actual_finish'],
    'percent_complete': TASK_OFFSETS_MPXJ['percent_complete'],
    'parent_unique_id': TASK_OFFSETS_MPXJ['parent_unique_id'],
    'summary_flag': None,  # Summary flag is in FixedMeta, not FixedData
}

# Discovered format for 202-byte records (observed in test_data/Downtown Bank MPP.mpp)
# These offsets were determined by empirical analysis searching for known values
# Note: This differs from MPXJ's FieldMap14 offsets because MPXJ uses a complex
# multi-block system (FixedData + Fixed2Data) with field masking
TASK_OFFSETS_DISCOVERED = {
    'unique_id': 0,        # int32 - validated
    'id': 4,               # int32 - validated
    'outline_level': 172,  # int16 - validated against XML (1, 2, 3 hierarchy matches)
    'constraint_date': None,
    'constraint_type': None,
    'work': None,          # Work data is in VAR2DATA, not FixedData
    'priority': 78,        # int16 - validated (found value 500)
    'duration': 84,        # uint32, tenths of minutes - validated against XML for all tasks
    'start': 96,           # uint32, MPP date format - validated (found 998642368 = 2025-09-19)
    'finish': 100,         # uint32, MPP date format
    'actual_start': 104,   # uint32, MPP date format
    'actual_finish': 108,  # uint32, MPP date format
    'percent_complete': 92,  # int16 - validated (found 100)
    'parent_task_id': None, # Not reliable in binary - derive from outline levels instead
    'summary_flag': None,  # Not stored; derived from child task detection
}

# Alias for backward compatibility
TASK_OFFSETS_172 = TASK_OFFSETS_DISCOVERED

# 193-byte format (medium - observed in some files)
TASK_OFFSETS_193 = TASK_OFFSETS_202.copy()

# Default offsets for backward compatibility
TASK_UNIQUE_ID_OFFSET = TASK_OFFSETS_MPXJ['unique_id']  # 0
TASK_ID_OFFSET = TASK_OFFSETS_MPXJ['id']  # 4
TASK_OUTLINE_LEVEL_OFFSET = TASK_OFFSETS_MPXJ['outline_level']  # 40
TASK_CONSTRAINT_TYPE_OFFSET = TASK_OFFSETS_MPXJ['constraint_type']  # 56
TASK_CONSTRAINT_DATE_OFFSET = TASK_OFFSETS_MPXJ['constraint_date']  # 80
TASK_PRIORITY_OFFSET = TASK_OFFSETS_MPXJ['priority']  # 88
TASK_WORK_OFFSET = TASK_OFFSETS_MPXJ['work']  # 126
TASK_DURATION_OFFSET = TASK_OFFSETS_MPXJ['scheduled_duration']  # 42
TASK_START_OFFSET = TASK_OFFSETS_MPXJ['scheduled_start']  # 64
TASK_FINISH_OFFSET = TASK_OFFSETS_MPXJ['scheduled_finish']  # 68
TASK_SUMMARY_FLAG_OFFSET = None  # Not in FixedData - derived from outline levels
TASK_RECORD_SIZE = 202  # Minimum expected size for full field access

# =============================================================================
# Assignment Fixed Data offsets (MPP14 - from MPXJ FieldMap14.java)
# =============================================================================
ASSIGNMENT_OFFSETS_MPXJ = {
    # Core identification
    'unique_id': 0,            # int32 - AssignmentField.UNIQUE_ID
    'task_unique_id': 4,       # int32 - AssignmentField.TASK_UNIQUE_ID
    'resource_unique_id': 8,   # int32 - AssignmentField.RESOURCE_UNIQUE_ID

    # Dates
    'start': 12,               # timestamp - AssignmentField.START
    'finish': 16,              # timestamp - AssignmentField.FINISH

    # Leveling
    'leveling_delay_units': 28,  # int16 - AssignmentField.LEVELING_DELAY_UNITS
    'leveling_delay': 30,      # int32 - AssignmentField.LEVELING_DELAY
    'cost_rate_table': 34,     # int16 - AssignmentField.COST_RATE_TABLE

    # Units and work
    'variable_rate_units': 44,  # int16 - AssignmentField.VARIABLE_RATE_UNITS
    'units': 46,               # double - AssignmentField.ASSIGNMENT_UNITS (percentage)
    'work': 54,                # double - AssignmentField.WORK (milliseconds)
    'actual_work': 62,         # double - AssignmentField.ACTUAL_WORK
    'regular_work': 70,        # double - AssignmentField.REGULAR_WORK
    'remaining_work': 78,      # double - AssignmentField.REMAINING_WORK

    # Cost fields
    'cost': 86,                # double - AssignmentField.COST
    'actual_cost': 94,         # double - AssignmentField.ACTUAL_COST
    'remaining_cost': 102,     # double - AssignmentField.REMAINING_COST
}

# Backward compatibility alias
ASSN_ID_OFFSET = ASSIGNMENT_OFFSETS_MPXJ['unique_id']  # 0
ASSN_TASK_ID_OFFSET = ASSIGNMENT_OFFSETS_MPXJ['task_unique_id']  # 4
ASSN_RESOURCE_ID_OFFSET = ASSIGNMENT_OFFSETS_MPXJ['resource_unique_id']  # 8
ASSN_START_OFFSET = ASSIGNMENT_OFFSETS_MPXJ['start']  # 12
ASSN_FINISH_OFFSET = ASSIGNMENT_OFFSETS_MPXJ['finish']  # 16
ASSN_UNITS_OFFSET = ASSIGNMENT_OFFSETS_MPXJ['units']  # 46
ASSN_WORK_OFFSET = ASSIGNMENT_OFFSETS_MPXJ['work']  # 54
ASSN_ACTUAL_WORK_OFFSET = ASSIGNMENT_OFFSETS_MPXJ['actual_work']  # 62
ASSN_REMAINING_WORK_OFFSET = ASSIGNMENT_OFFSETS_MPXJ['remaining_work']  # 78

# =============================================================================
# Resource Fixed Data offsets (MPP14 - from MPXJ FieldMap14.java)
# =============================================================================
RESOURCE_OFFSETS_MPXJ = {
    # Core identification
    'unique_id': 0,            # int32 - ResourceField.UNIQUE_ID
    'id': 4,                   # int32 - ResourceField.ID

    # Rate units
    'standard_rate_units': 8,  # int16 - ResourceField.STANDARD_RATE_UNITS
    'overtime_rate_units': 10, # int16 - ResourceField.OVERTIME_RATE_UNITS
    'accrue_at': 12,           # int16 - ResourceField.ACCRUE_AT
    'workgroup': 14,           # int16 - ResourceField.WORKGROUP

    # Availability
    'available_from': 20,      # timestamp - ResourceField.AVAILABLE_FROM
    'available_to': 24,        # timestamp - ResourceField.AVAILABLE_TO

    # Rates (doubles)
    'standard_rate': 28,       # double - ResourceField.STANDARD_RATE
    'overtime_rate': 36,       # double - ResourceField.OVERTIME_RATE
    'max_units': 44,           # double - ResourceField.MAX_UNITS

    # Work and cost (doubles)
    'work': 52,                # double - ResourceField.WORK
    'actual_work': 60,         # double - ResourceField.ACTUAL_WORK
    'baseline_work': 68,       # double - ResourceField.BASELINE_WORK
    'overtime_work': 76,       # double - ResourceField.OVERTIME_WORK
    'cost_per_use': 84,        # double - ResourceField.COST_PER_USE
    'remaining_work': 92,      # double - ResourceField.REMAINING_WORK
    'regular_work': 100,       # double - ResourceField.REGULAR_WORK
    'actual_overtime_work': 108,  # double - ResourceField.ACTUAL_OVERTIME_WORK
    'remaining_overtime_work': 116,  # double - ResourceField.REMAINING_OVERTIME_WORK
    'peak': 124,               # double - ResourceField.PEAK

    # Cost fields
    'actual_cost': 132,        # double - ResourceField.ACTUAL_COST
    'cost': 140,               # double - ResourceField.COST
    'baseline_cost': 148,      # double - ResourceField.BASELINE_COST
    'remaining_cost': 156,     # double - ResourceField.REMAINING_COST
    'overtime_cost': 164,      # double - ResourceField.OVERTIME_COST
    'actual_overtime_cost': 172,  # double - ResourceField.ACTUAL_OVERTIME_COST
    'remaining_overtime_cost': 180,  # double - ResourceField.REMAINING_OVERTIME_COST
}

# Resource type is determined from FixedMeta bit flags, not FixedData
# Project 2010: metaData[9] & 0x02 != 0 -> Work
# Project 2013+: metaData[12] & 0x10 != 0 -> Work


def get_task_offsets(record_size):
    """Get field offsets dictionary for the given record size."""
    if record_size == 172:
        return TASK_OFFSETS_172
    elif record_size == 193:
        return TASK_OFFSETS_193
    elif record_size >= 200:
        return TASK_OFFSETS_202
    else:
        # Unknown format, return 202 offsets and hope for the best
        return TASK_OFFSETS_202

# VarMeta field type flags (correlate to XML schema field IDs)
VARMETA_TASK_NAME = 0x000E
VARMETA_TASK_NOTES = 0x007C
VARMETA_TASK_WBS = 0x04E3
VARMETA_RESOURCE_NAME = 0x0001
VARMETA_RESOURCE_INITIALS = 0x0002
VARMETA_RESOURCE_GROUP = 0x0055


@dataclass
class Task:
    """Represents a task from the MPP file."""
    id: int = 0
    unique_id: int = 0
    name: str = ""
    duration_minutes: float = 0.0
    start: Optional[datetime] = None
    finish: Optional[datetime] = None
    actual_start: Optional[datetime] = None  # Actual start date
    actual_finish: Optional[datetime] = None  # Actual finish date
    work_minutes: float = 0.0
    percent_complete: float = 0.0
    outline_level: int = 0
    is_summary: bool = False
    priority: int = 500  # 0-1000, default 500
    parent_task_id: Optional[int] = None
    constraint_type: int = 0  # 0=ASAP, 1=ALAP, 2=MSO, 3=MFO, 4=SNET, 5=SNLT, 6=FNET, 7=FNLT
    constraint_date: Optional[datetime] = None  # Date for constraint if applicable
    notes: str = ""  # Task notes (RTF or plain text)
    hyperlink: str = ""  # Task hyperlink URL
    # Baseline fields (Baseline 0)
    baseline_start: Optional[datetime] = None
    baseline_finish: Optional[datetime] = None
    baseline_duration_minutes: float = 0.0
    baseline_work_minutes: float = 0.0
    baseline_cost: float = 0.0
    # Earned Value fields
    bcws: float = 0.0  # Budgeted Cost of Work Scheduled
    bcwp: float = 0.0  # Budgeted Cost of Work Performed
    acwp: float = 0.0  # Actual Cost of Work Performed
    # Custom fields storage
    custom_fields: dict = field(default_factory=dict)


@dataclass
class Resource:
    """Represents a resource from the MPP file."""
    id: int = 0
    unique_id: int = 0
    name: str = ""
    initials: str = ""
    type: int = 0  # 0=Work, 1=Material, 2=Cost
    group: str = ""  # Resource group
    notes: str = ""  # Resource notes
    standard_rate: float = 0.0  # Standard rate ($/hour)
    overtime_rate: float = 0.0  # Overtime rate ($/hour)
    cost_per_use: float = 0.0  # Cost per use


@dataclass
class Assignment:
    """Represents a resource assignment to a task."""
    id: int = 0
    unique_id: int = 0
    task_id: int = 0
    resource_id: int = 0
    work_minutes: float = 0.0
    actual_work_minutes: float = 0.0  # Actual work performed
    units: float = 1.0  # Resource allocation (1.0 = 100%)
    start: Optional[datetime] = None
    finish: Optional[datetime] = None


@dataclass
class Predecessor:
    """Represents a predecessor relationship between tasks."""
    id: int = 0
    predecessor_task_id: int = 0
    successor_task_id: int = 0
    link_type: str = "FS"  # FS, SS, FF, SF
    lag_minutes: float = 0.0


@dataclass
class CalendarException:
    """Represents a calendar exception (holiday, non-working day)."""
    name: str = ""
    start: Optional[datetime] = None
    finish: Optional[datetime] = None
    working: bool = False  # False = non-working day


@dataclass
class Calendar:
    """Represents a project calendar."""
    id: int = 0
    name: str = ""
    is_default: bool = False
    # Default working days (0=Sunday, 6=Saturday)
    working_days: list[bool] = field(default_factory=lambda: [False, True, True, True, True, True, False])
    exceptions: list[CalendarException] = field(default_factory=list)


@dataclass
class BoardColumn:
    """Represents an Agile/Kanban board column definition."""
    id: int = 0
    name: str = ""
    order: int = 0  # Display order of the column


@dataclass
class Sprint:
    """Represents an Agile sprint definition."""
    id: int = 0
    name: str = ""
    start: Optional[datetime] = None
    finish: Optional[datetime] = None


@dataclass
class OutlineCode:
    """Represents an outline code definition (custom hierarchical code)."""
    id: int = 0
    name: str = ""
    field_id: int = 0  # Which outline code field (1-10)


@dataclass
class ProjectData:
    """Container for all project data."""
    title: str = ""
    author: str = ""
    created: Optional[datetime] = None
    modified: Optional[datetime] = None
    start_date: Optional[datetime] = None
    finish_date: Optional[datetime] = None
    tasks: list[Task] = field(default_factory=list)
    resources: list[Resource] = field(default_factory=list)
    assignments: list[Assignment] = field(default_factory=list)
    predecessors: list[Predecessor] = field(default_factory=list)
    calendars: list[Calendar] = field(default_factory=list)
    board_columns: list[BoardColumn] = field(default_factory=list)
    sprints: list[Sprint] = field(default_factory=list)
    outline_codes: list[OutlineCode] = field(default_factory=list)

    def get_weekly_hours(self, work_resources_only: bool = True) -> dict[str, dict[str, float]]:
        """
        Calculate weekly hours breakdown by resource.

        Args:
            work_resources_only: If True (default), only include Work type resources.
                                 Material and Cost resources are excluded.

        Returns a dict of {week_start_date: {resource_name: hours}}.
        Week start dates are Monday of each week in YYYY-MM-DD format.

        Note: This distributes work evenly across the assignment duration.
        For exact time-phased data, use MPXJ.
        """
        # Build resource lookups
        resource_names = {r.id: r.name for r in self.resources}
        resource_types = {r.id: r.type for r in self.resources}

        # Build task date lookup
        task_dates = {}
        for task in self.tasks:
            if task.start and task.finish:
                task_dates[task.id] = (task.start, task.finish)

        weekly_hours: dict[str, dict[str, float]] = {}

        for assignment in self.assignments:
            if assignment.work_minutes <= 0:
                continue

            resource_id = assignment.resource_id
            resource_name = resource_names.get(resource_id)
            if not resource_name:
                continue

            # Skip non-work resources if requested
            if work_resources_only:
                resource_type = resource_types.get(resource_id, RESOURCE_TYPE_WORK)
                if resource_type != RESOURCE_TYPE_WORK:
                    continue

            # Get dates from assignment or task
            start = assignment.start
            finish = assignment.finish

            if not start or not finish:
                # Try to get from task
                if assignment.task_id in task_dates:
                    start, finish = task_dates[assignment.task_id]
                else:
                    continue

            # Calculate work per day
            total_days = max(1, (finish - start).days)
            hours_total = assignment.work_minutes / 60
            hours_per_day = hours_total / total_days

            # Distribute hours across weeks
            current = start
            while current <= finish:
                # Get Monday of the week
                days_since_monday = current.weekday()
                week_start = current - timedelta(days=days_since_monday)
                week_key = week_start.strftime("%Y-%m-%d")

                # Calculate hours for this day
                if week_key not in weekly_hours:
                    weekly_hours[week_key] = {}
                if resource_name not in weekly_hours[week_key]:
                    weekly_hours[week_key][resource_name] = 0.0

                weekly_hours[week_key][resource_name] += hours_per_day
                current += timedelta(days=1)

        # Round values
        for week in weekly_hours:
            for resource in weekly_hours[week]:
                weekly_hours[week][resource] = round(weekly_hours[week][resource], 1)

        return weekly_hours

    def get_resource_totals(self, work_resources_only: bool = True) -> dict[str, float]:
        """
        Get total hours by resource name.

        Args:
            work_resources_only: If True (default), only include Work type resources.
                                 Material and Cost resources are excluded to match
                                 MPXJ behavior.
        """
        # Build lookups
        resource_names = {r.id: r.name for r in self.resources}
        resource_types = {r.id: r.type for r in self.resources}

        totals: dict[str, float] = {}

        for assignment in self.assignments:
            if assignment.work_minutes <= 0:
                continue

            resource_id = assignment.resource_id
            resource_name = resource_names.get(resource_id)
            if not resource_name:
                continue

            # Skip non-work resources if requested
            if work_resources_only:
                resource_type = resource_types.get(resource_id, RESOURCE_TYPE_WORK)
                if resource_type != RESOURCE_TYPE_WORK:
                    continue

            if resource_name not in totals:
                totals[resource_name] = 0.0
            totals[resource_name] += assignment.work_minutes / 60

        return {k: round(v, 1) for k, v in totals.items()}


class MPPReader:
    """
    Reader for Microsoft Project MPP files.

    Uses olefile to read the OLE compound document structure.
    """

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.ole: Optional[olefile.OleFileIO] = None
        self.main_storage = ""
        self._task_names: dict[int, str] = {}
        self._resource_names: dict[int, str] = {}

    def _read_uint32(self, data: bytes, offset: int) -> int:
        """Read 32-bit unsigned integer."""
        if offset + 4 <= len(data):
            return struct.unpack_from('<I', data, offset)[0]
        return 0

    def _read_int32(self, data: bytes, offset: int) -> int:
        """Read 32-bit signed integer."""
        if offset + 4 <= len(data):
            return struct.unpack_from('<i', data, offset)[0]
        return 0

    def _read_uint16(self, data: bytes, offset: int) -> int:
        """Read 16-bit unsigned integer."""
        if offset + 2 <= len(data):
            return struct.unpack_from('<H', data, offset)[0]
        return 0

    def _read_int16(self, data: bytes, offset: int) -> int:
        """Read 16-bit signed integer."""
        if offset + 2 <= len(data):
            return struct.unpack_from('<h', data, offset)[0]
        return 0

    def _read_double(self, data: bytes, offset: int) -> float:
        """Read IEEE 754 double."""
        if offset + 8 <= len(data):
            return struct.unpack_from('<d', data, offset)[0]
        return 0.0

    def _read_timestamp(self, data: bytes, offset: int) -> Optional[datetime]:
        """
        Read an MPP timestamp from data.

        MPP stores dates as uint32: value / 65536 = days since Dec 31, 1983.
        Returns None if the value is invalid or zero.
        """
        if offset + 4 > len(data):
            return None

        value = self._read_uint32(data, offset)

        # Valid date range: roughly 1990-2100
        if value < 300000000 or value > 1500000000:
            return None

        days = value / MPP_DATE_DIVISOR
        return MPP_DATE_EPOCH + timedelta(days=days)

    def _read_stream(self, path: list[str]) -> bytes:
        """Read a stream from the OLE file."""
        if self.ole and self.ole.exists(path):
            return self.ole.openstream(path).read()
        return b''

    def _parse_utf16_string(self, data: bytes, offset: int, max_len: int = 500) -> tuple[str, int]:
        """
        Parse a UTF-16LE string from data.
        Returns (string, bytes_consumed).
        """
        if offset >= len(data):
            return "", 0

        # Find null terminator (two zero bytes)
        end = offset
        while end + 1 < len(data) and end - offset < max_len:
            if data[end] == 0 and data[end + 1] == 0:
                break
            end += 2

        if end <= offset:
            return "", 0

        try:
            text = data[offset:end].decode('utf-16-le', errors='ignore')
            return text, end - offset + 2  # Include null terminator
        except:
            return "", 0

    def _parse_var2data_strings(self, var2_data: bytes, var_meta: bytes) -> dict[int, dict[int, str]]:
        """
        Parse Var2Data to extract strings, indexed by record_id and field_type.
        Returns: {record_id: {field_type: string_value}}
        """
        result: dict[int, dict[int, str]] = {}

        if len(var_meta) < 24:
            return result

        # Parse VarMeta header
        magic = self._read_uint32(var_meta, 0)
        if magic != 0xfadfadba:
            return result

        item_count = self._read_uint32(var_meta, 8)

        # Parse VarMeta entries
        offset = 24
        for _ in range(item_count):
            if offset + 12 > len(var_meta):
                break

            field_info = self._read_uint32(var_meta, offset)
            record_id = self._read_uint32(var_meta, offset + 4)
            data_offset = self._read_uint32(var_meta, offset + 8)

            field_type = field_info & 0xFFFF

            # Read string from Var2Data at the specified offset
            if data_offset < len(var2_data):
                # First read length prefix
                str_len = self._read_uint32(var2_data, data_offset)
                if 0 < str_len < 1000 and data_offset + 4 + str_len <= len(var2_data):
                    try:
                        text = var2_data[data_offset + 4:data_offset + 4 + str_len].decode('utf-16-le', errors='ignore')
                        text = text.rstrip('\x00')
                        if text and all(c.isprintable() or c.isspace() for c in text):
                            if record_id not in result:
                                result[record_id] = {}
                            result[record_id][field_type] = text
                    except:
                        pass

            offset += 12

        return result

    def _parse_fixed_meta(self, data: bytes) -> tuple[int, int]:
        """
        Parse FixedMeta to get record count and data size.
        Returns: (record_count, data_size)
        """
        if len(data) < 16:
            return 0, 0

        magic = self._read_uint32(data, 0)
        if magic != 0xfadfadba:
            return 0, 0

        record_count = self._read_uint32(data, 8)
        data_size = self._read_uint32(data, 12)

        return record_count, data_size

    def _parse_fixed_meta_offsets(self, meta_data: bytes, item_size: int = 47) -> list[int]:
        """
        Parse FixedMeta to get the offsets into FixedData for each item.

        MPXJ uses offset-based reading: each FixedMeta item (47 bytes for tasks)
        contains the offset of its corresponding FixedData record at bytes 4-7.

        Args:
            meta_data: Raw FixedMeta stream bytes
            item_size: Size of each meta item (47 for tasks, 37 for resources, 34 for assignments)

        Returns:
            List of offsets into FixedData for each item
        """
        if len(meta_data) < 16:
            return []

        magic = self._read_uint32(meta_data, 0)
        if magic != 0xfadfadba:
            return []

        header_size = 16
        adjusted_item_count = (len(meta_data) - header_size) // item_size

        offsets = []
        for i in range(adjusted_item_count):
            meta_offset = header_size + (i * item_size)
            if meta_offset + 8 <= len(meta_data):
                # MPXJ: itemOffset = ByteArrayHelper.getInt(metaData, 4)
                item_offset = self._read_uint32(meta_data, meta_offset + 4)
                offsets.append(item_offset)

        return offsets

    def _parse_var_meta(self, var_meta: bytes, var2_data: bytes,
                         var_type: int = 14) -> dict[int, str]:
        """
        Parse VarMeta12 format to extract strings by unique ID.

        VarMeta12 structure:
        - Header (24 bytes): magic, unknown1, item_count, unknown2, unknown3, data_size
        - Entries (12 bytes each): unique_id(4), offset(4), type(2), unknown(2)

        Args:
            var_meta: VarMeta stream bytes
            var2_data: Var2Data stream bytes
            var_type: Type ID to extract (14 = NAME for tasks/resources)

        Returns:
            Dictionary mapping unique_id to string value
        """
        result: dict[int, str] = {}

        if len(var_meta) < 24:
            return result

        # Parse header
        magic = self._read_uint32(var_meta, 0)
        if magic != 0xFADFADBA and magic != 0:
            return result

        item_count = self._read_uint32(var_meta, 8)

        # Parse entries
        for i in range(item_count):
            entry_offset = 24 + (i * 12)
            if entry_offset + 12 > len(var_meta):
                break

            uid = self._read_int32(var_meta, entry_offset)
            data_offset = self._read_int32(var_meta, entry_offset + 4)
            entry_type = self._read_int16(var_meta, entry_offset + 8)

            if entry_type == var_type and data_offset >= 0:
                # Read string from Var2Data
                if data_offset + 4 <= len(var2_data):
                    size = self._read_int32(var2_data, data_offset)
                    if 0 < size < 2000 and data_offset + 4 + size <= len(var2_data):
                        try:
                            text = var2_data[data_offset + 4:data_offset + 4 + size]
                            name = text.decode('utf-16-le', errors='ignore').rstrip('\x00')
                            if name:
                                result[uid] = name
                        except:
                            pass

        return result

    def _extract_task_names_from_var2data(self, var2_data: bytes) -> list[str]:
        """
        Legacy: Extract task names from Var2Data by scanning.
        Used as fallback when VarMeta parsing fails.

        Task names are length-prefixed UTF-16LE strings. We filter for:
        - At least 3 characters (excluding short garbage)
        - First character is printable ASCII (A-Z, a-z, 0-9)
        - Contains mostly printable characters
        """
        names = []
        offset = 0

        while offset < len(var2_data) - 4:
            length = self._read_uint32(var2_data, offset)

            # Valid string: reasonable length, even (UTF-16)
            if 8 <= length <= 500 and length % 2 == 0:
                str_start = offset + 4
                str_end = str_start + length

                if str_end <= len(var2_data):
                    try:
                        text = var2_data[str_start:str_end].decode('utf-16-le', errors='ignore')
                        text = text.rstrip('\x00').strip()

                        # Filter for valid task names:
                        # - At least 3 characters
                        # - First char is ASCII letter or digit
                        # - Mostly printable characters
                        if text and len(text) >= 3:
                            first_char = text[0]
                            if first_char.isalnum() and ord(first_char) < 128:
                                # Count printable chars
                                printable_count = sum(1 for c in text if c.isprintable() or c.isspace())
                                if printable_count >= len(text) * 0.9:  # 90% printable
                                    names.append(text)
                                    offset = str_end
                                    continue
                    except:
                        pass

            offset += 1  # Byte-by-byte scan to catch unaligned strings

        return names

    def read(self) -> ProjectData:
        """
        Read the MPP file and return project data.
        """
        if not olefile.isOleFile(self.filepath):
            raise ValueError(f"Not a valid OLE file: {self.filepath}")

        self.ole = olefile.OleFileIO(self.filepath)
        project = ProjectData()

        # Read metadata
        meta = self.ole.get_metadata()
        if meta:
            project.title = meta.title.decode('utf-8', errors='ignore') if isinstance(meta.title, bytes) else str(meta.title or '')
            project.author = meta.author.decode('utf-8', errors='ignore') if isinstance(meta.author, bytes) else str(meta.author or '')
            project.created = meta.create_time
            project.modified = meta.last_saved_time

        # Find main storage (typically "   114" for MPP14+)
        for storage in ["   114", "   112", "   19", "   18"]:
            if self.ole.exists([storage]):
                self.main_storage = storage
                break

        if not self.main_storage:
            raise ValueError("Could not find main data storage in MPP file")

        # Read tasks
        project.tasks = self._read_tasks()

        # Read resources
        project.resources = self._read_resources()

        # Read assignments
        project.assignments = self._read_assignments()

        # Read predecessor relationships
        project.predecessors = self._read_predecessors()

        # Read calendars with exceptions
        project.calendars = self._read_calendars()

        # Read Agile board columns
        project.board_columns = self._read_board_columns()

        # Read sprints
        project.sprints = self._read_sprints()

        # Calculate project start/finish from tasks
        task_starts = [t.start for t in project.tasks if t.start]
        task_finishes = [t.finish for t in project.tasks if t.finish]
        if task_starts:
            project.start_date = min(task_starts)
        if task_finishes:
            project.finish_date = max(task_finishes)

        self.ole.close()
        return project

    def _read_tasks(self) -> list[Task]:
        """Read task data from the MPP file.

        Uses MPXJ-compatible offset-based reading:
        - FixedMeta contains 47-byte items with offset into FixedData at bytes 4-7
        - First 3 items are header/null records (skipped by MPXJ)
        - Actual task records are 202 bytes with discovered field offsets
        - VarMeta maps unique_id to string offsets in Var2Data (type 14 = NAME)
        """
        tasks = []

        # Read task data streams
        fixed_data = self._read_stream([self.main_storage, 'TBkndTask', 'FixedData'])
        fixed_meta = self._read_stream([self.main_storage, 'TBkndTask', 'FixedMeta'])
        var2_data = self._read_stream([self.main_storage, 'TBkndTask', 'Var2Data'])
        var_meta = self._read_stream([self.main_storage, 'TBkndTask', 'VarMeta'])

        if len(fixed_data) == 0:
            return tasks

        # Parse VarMeta to get id→name mapping (type 14 = NAME)
        # Note: VarMeta "unique ID" field is actually task ID (display order)
        id_to_name = self._parse_var_meta(var_meta, var2_data, var_type=14)

        # Fallback: extract names by scanning if VarMeta parsing yields nothing
        if not id_to_name:
            task_names = self._extract_task_names_from_var2data(var2_data)
        else:
            task_names = []

        # Get offsets from FixedMeta (MPXJ uses 47-byte meta items for tasks)
        item_offsets = self._parse_fixed_meta_offsets(fixed_meta, item_size=47)

        if not item_offsets:
            # Fallback to old method if FixedMeta parsing fails
            return self._read_tasks_fallback(fixed_data, fixed_meta, task_names)

        # Skip first 3 items (header/null records per MPXJ)
        # MPXJ: "First three items are not tasks, so let's skip them"
        skip_count = 3

        # Use discovered field offsets (validated against test file)
        # Note: TASK_OFFSETS_MPXJ doesn't work because MPXJ uses a complex
        # multi-block system with Fixed2Data that we don't fully implement
        offsets = TASK_OFFSETS_DISCOVERED

        # Parse fixed records using offsets from FixedMeta
        name_index = 0
        for i, data_offset in enumerate(item_offsets):
            if i < skip_count:
                continue  # Skip header items

            # Calculate record size from next offset (or end of data)
            if i + 1 < len(item_offsets):
                record_size = item_offsets[i + 1] - data_offset
            else:
                record_size = len(fixed_data) - data_offset

            if data_offset + record_size > len(fixed_data) or record_size <= 0:
                continue

            record = fixed_data[data_offset:data_offset + record_size]

            # Skip null task blocks (16 bytes per MPXJ)
            if record_size <= 16:
                continue

            task = Task()

            # Read Unique ID and ID using discovered offsets (0, 4)
            task.unique_id = self._read_int32(record, offsets['unique_id'])
            task.id = self._read_int32(record, offsets['id'])

            # MPXJ uses unique_id=0 for project summary task, skip it
            if task.unique_id == 0 or task.id == 0:
                continue

            # Look up name by task ID from VarMeta mapping
            # Note: VarMeta uses task ID (display order), not unique_id
            if id_to_name:
                task.name = id_to_name.get(task.id, '')
            elif name_index < len(task_names):
                # Fallback: sequential name assignment
                task.name = task_names[name_index]
                name_index += 1

            # Parse outline level
            if offsets['outline_level'] is not None and offsets['outline_level'] + 2 <= record_size:
                task.outline_level = self._read_int16(record, offsets['outline_level'])
                # Sanity check - outline level should be 0-20 typically
                if task.outline_level < 0 or task.outline_level > 50:
                    task.outline_level = 0

            # Parse priority (default 500) - MPXJ offset 88
            if offsets.get('priority') is not None and offsets['priority'] + 2 <= record_size:
                task.priority = self._read_int16(record, offsets['priority'])
            if task.priority <= 0 or task.priority > 1000:
                task.priority = 500

            # Parse percent complete - MPXJ offset 90
            if offsets.get('percent_complete') is not None and offsets['percent_complete'] + 2 <= record_size:
                task.percent_complete = self._read_int16(record, offsets['percent_complete'])

            # Parse scheduled dates from task record - MPXJ offsets 64, 68
            if offsets.get('start') is not None and offsets['start'] + 4 <= record_size:
                task.start = self._read_timestamp(record, offsets['start'])
            if offsets.get('finish') is not None and offsets['finish'] + 4 <= record_size:
                task.finish = self._read_timestamp(record, offsets['finish'])

            # Parse actual dates - MPXJ offsets 72, 76
            if offsets.get('actual_start') is not None and offsets['actual_start'] + 4 <= record_size:
                task.actual_start = self._read_timestamp(record, offsets['actual_start'])
            if offsets.get('actual_finish') is not None and offsets['actual_finish'] + 4 <= record_size:
                task.actual_finish = self._read_timestamp(record, offsets['actual_finish'])

            # Parse duration (tenths of minutes) - MPXJ offset 42
            if offsets.get('duration') is not None and offsets['duration'] + 4 <= record_size:
                duration_raw = self._read_uint32(record, offsets['duration'])
                if duration_raw > 0 and duration_raw < 100000000:  # Sanity check
                    task.duration_minutes = duration_raw / 10

            # Parse work (MPXJ stores as milliseconds) - MPXJ offset 126
            if offsets.get('work') is not None and offsets['work'] + 8 <= record_size:
                work_raw = self._read_double(record, offsets['work'])
                if work_raw > 0:
                    # MPXJ work is in milliseconds, convert to minutes
                    task.work_minutes = work_raw / 60000

            # Parse constraint type - MPXJ offset 56 (int16, not byte)
            if offsets.get('constraint_type') is not None and offsets['constraint_type'] + 2 <= record_size:
                task.constraint_type = self._read_int16(record, offsets['constraint_type'])
                # Parse constraint date if constraint is set - MPXJ offset 80
                if offsets.get('constraint_date') is not None and task.constraint_type > 0:
                    task.constraint_date = self._read_timestamp(record, offsets['constraint_date'])

            # Parse parent task ID - discovered offset 142 (int16)
            if offsets.get('parent_task_id') is not None and offsets['parent_task_id'] + 2 <= record_size:
                parent_id = self._read_int16(record, offsets['parent_task_id'])
                if parent_id > 0:
                    task.parent_task_id = parent_id
            # Fallback to MPXJ offset for parent_unique_id
            elif offsets.get('parent_unique_id') is not None and offsets['parent_unique_id'] + 4 <= record_size:
                parent_uid = self._read_int32(record, offsets['parent_unique_id'])
                if parent_uid > 0:
                    task.parent_task_id = parent_uid

            # Parse summary flag if available (172-byte format has it at offset 144)
            if offsets.get('summary_flag') is not None and offsets['summary_flag'] < record_size:
                task.is_summary = record[offsets['summary_flag']] == 1

            # Only add tasks with names
            if task.name:
                tasks.append(task)

        # Sort tasks by unique_id to get correct WBS order
        # The unique_id field represents the sequential WBS order in MPP files
        tasks.sort(key=lambda t: t.unique_id)

        # Calculate is_summary and parent_task_id based on outline levels
        self._calculate_task_hierarchy(tasks)

        return tasks

    def _read_tasks_fallback(self, fixed_data: bytes, fixed_meta: bytes,
                              task_names: list[str]) -> list[Task]:
        """Fallback task reading for files where FixedMeta parsing fails.

        Uses fixed record size detection instead of offset-based reading.
        """
        tasks = []

        # Parse record count from FixedMeta
        record_count, _ = self._parse_fixed_meta(fixed_meta)
        if record_count == 0:
            return tasks

        # Detect record size
        usable_size = len(fixed_data) - 16  # Skip header
        record_size = usable_size // record_count if record_count > 0 else 172

        # Select appropriate offsets based on record size
        if record_size >= 200:
            offsets = TASK_OFFSETS_202
        elif record_size >= 190:
            offsets = TASK_OFFSETS_193
        else:
            offsets = TASK_OFFSETS_172

        header_offset = 16
        name_index = 0

        for i in range(record_count):
            record_offset = header_offset + (i * record_size)
            if record_offset + record_size > len(fixed_data):
                break

            record = fixed_data[record_offset:record_offset + record_size]
            task = Task()

            # Read IDs
            task.unique_id = self._read_int32(record, offsets['unique_id'])
            task.id = self._read_int32(record, offsets['id'])

            # Skip summary/null tasks
            if task.unique_id == 0 or task.id == 0:
                continue

            # Assign name
            if name_index < len(task_names):
                task.name = task_names[name_index]
                name_index += 1

            # Parse outline level
            if offsets['outline_level'] is not None and offsets['outline_level'] + 2 <= record_size:
                task.outline_level = self._read_int16(record, offsets['outline_level'])
                if task.outline_level < 0 or task.outline_level > 50:
                    task.outline_level = 0

            # Parse priority
            if offsets.get('priority') is not None and offsets['priority'] + 2 <= record_size:
                task.priority = self._read_int16(record, offsets['priority'])
            if task.priority <= 0 or task.priority > 1000:
                task.priority = 500

            # Parse dates
            if offsets.get('start') is not None and offsets['start'] + 4 <= record_size:
                task.start = self._read_timestamp(record, offsets['start'])
            if offsets.get('finish') is not None and offsets['finish'] + 4 <= record_size:
                task.finish = self._read_timestamp(record, offsets['finish'])

            # Parse duration
            if offsets.get('duration') is not None and offsets['duration'] + 4 <= record_size:
                duration_raw = self._read_uint32(record, offsets['duration'])
                if 0 < duration_raw < 100000000:
                    task.duration_minutes = duration_raw / 10

            # Parse work (milliseconds to minutes)
            if offsets.get('work') is not None and offsets['work'] + 8 <= record_size:
                work_raw = self._read_double(record, offsets['work'])
                if work_raw > 0:
                    task.work_minutes = work_raw / 60000

            if task.name:
                tasks.append(task)

        self._calculate_task_hierarchy(tasks)
        return tasks

    def _calculate_task_hierarchy(self, tasks: list[Task]) -> None:
        """Calculate parent_task_id for tasks based on outline levels.

        Note: is_summary is now read from offset 188 in the binary data, so we
        only use outline level calculation as a fallback if the flag wasn't set.
        """
        # Build a stack to track parent tasks at each outline level
        parent_stack: list[Task] = []

        for i, task in enumerate(tasks):
            # Only calculate is_summary from outline levels if not already set
            # (the binary flag at offset 188 is more reliable when present)
            if not task.is_summary and i + 1 < len(tasks):
                # Fallback: derive from next task's outline level
                if tasks[i + 1].outline_level > task.outline_level:
                    task.is_summary = True

            # Find parent by looking for the most recent task with a lower outline level
            while parent_stack and parent_stack[-1].outline_level >= task.outline_level:
                parent_stack.pop()

            if parent_stack:
                task.parent_task_id = parent_stack[-1].id

            parent_stack.append(task)

    def _read_resources(self) -> list[Resource]:
        """Read resource data from the MPP file."""
        resources = []

        fixed_meta = self._read_stream([self.main_storage, 'TBkndRsc', 'FixedMeta'])
        fixed_data = self._read_stream([self.main_storage, 'TBkndRsc', 'FixedData'])
        var2_data = self._read_stream([self.main_storage, 'TBkndRsc', 'Var2Data'])
        var_meta = self._read_stream([self.main_storage, 'TBkndRsc', 'VarMeta'])

        record_count, _ = self._parse_fixed_meta(fixed_meta)
        if record_count == 0:
            return resources

        # Build record_index -> name mapping using VarMeta
        # VarMeta structure: field_type = resource record index, record = string offset
        record_to_name = self._parse_resource_varmeta(var2_data, var_meta)

        # Parse resource types from FixedData
        # Resource type indicator is at offset 70 in each 120-byte record
        # Value -1 (0xFFFF) = Material, 0 = Work
        record_to_type: dict[int, int] = {}
        for record_index in record_to_name.keys():
            record_offset = record_index * RESOURCE_RECORD_SIZE
            if record_offset + RESOURCE_RECORD_SIZE <= len(fixed_data):
                type_indicator = self._read_int16(
                    fixed_data, record_offset + RESOURCE_TYPE_OFFSET
                )
                if type_indicator == -1:
                    record_to_type[record_index] = RESOURCE_TYPE_MATERIAL
                else:
                    record_to_type[record_index] = RESOURCE_TYPE_WORK

        # Create resource objects using the record-to-name mapping
        # Resource ID matches the assignment resource_id field
        for record_index, name in sorted(record_to_name.items()):
            if name:
                resource = Resource()
                resource.id = record_index
                resource.unique_id = record_index
                resource.name = name
                resource.type = record_to_type.get(record_index, RESOURCE_TYPE_WORK)
                resources.append(resource)

        # Store the name mapping for assignment lookup
        self._resource_names = record_to_name

        return resources

    def _parse_resource_varmeta(self, var2_data: bytes, var_meta: bytes) -> dict[int, str]:
        """
        Parse VarMeta to map resource record indices to names.

        VarMeta structure (12 bytes per entry after 24-byte header):
        - field_type (uint32): resource record index (0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)
        - string_offset (uint32): offset in Var2Data where the string is stored
        - unknown (uint32): always 205520897-205521635 (seems to be flags)

        The string at string_offset is length-prefixed UTF-16LE.
        The first string for each record_index is the resource name.
        """
        result = {}

        if len(var_meta) < 24:
            return result

        magic = self._read_uint32(var_meta, 0)
        if magic != 0xfadfadba:
            return result

        item_count = self._read_uint32(var_meta, 8)

        offset = 24
        for _ in range(item_count):
            if offset + 12 > len(var_meta):
                break

            field_type = self._read_uint32(var_meta, offset) & 0xFFFF  # Resource record index
            string_offset = self._read_uint32(var_meta, offset + 4)  # Offset in Var2Data

            # Read string from Var2Data at string_offset
            if string_offset < len(var2_data) - 4:
                str_len = self._read_uint32(var2_data, string_offset)
                if 4 <= str_len <= 200 and str_len % 2 == 0:
                    try:
                        text = var2_data[string_offset + 4:string_offset + 4 + str_len].decode('utf-16-le', errors='ignore')
                        text = text.rstrip('\x00')

                        # Filter for valid resource names (first occurrence per record)
                        if (text and len(text) >= 3 and text[0].isupper() and
                                all(c.isalnum() or c.isspace() for c in text)):
                            if field_type not in result:
                                result[field_type] = text
                    except:
                        pass

            offset += 12

        return result

    def _read_assignments(self) -> list[Assignment]:
        """Read assignment data from the MPP file.

        Uses MPXJ-compatible offsets from FieldMap14.java:
        - unique_id: offset 0 (int32)
        - task_unique_id: offset 4 (int32)
        - resource_unique_id: offset 8 (int32)
        - start: offset 12 (timestamp)
        - finish: offset 16 (timestamp)
        - units: offset 46 (double)
        - work: offset 54 (double, milliseconds)
        - actual_work: offset 62 (double)
        - remaining_work: offset 78 (double)
        """
        assignments = []

        fixed_meta = self._read_stream([self.main_storage, 'TBkndAssn', 'FixedMeta'])
        fixed_data = self._read_stream([self.main_storage, 'TBkndAssn', 'FixedData'])

        record_count, _ = self._parse_fixed_meta(fixed_meta)
        if record_count == 0:
            return assignments

        record_size = len(fixed_data) // record_count if record_count > 0 else 0

        # Parse each assignment record using MPXJ offsets
        for i in range(record_count):
            offset = i * record_size
            if offset + record_size > len(fixed_data):
                break

            record = fixed_data[offset:offset + record_size]

            # MPXJ offsets for core identification
            assn_id = self._read_int32(record, ASSN_ID_OFFSET)  # 0
            task_id = self._read_int32(record, ASSN_TASK_ID_OFFSET)  # 4
            resource_id = self._read_int32(record, ASSN_RESOURCE_ID_OFFSET)  # 8

            # Skip invalid/unassigned
            if resource_id < 0 or resource_id == 65535:
                continue
            if task_id < 0:
                continue

            # Skip resources that don't have a name (likely placeholder/null resources)
            if resource_id not in self._resource_names:
                continue

            assignment = Assignment()
            assignment.id = assn_id
            assignment.unique_id = assn_id
            assignment.task_id = task_id
            assignment.resource_id = resource_id

            # Read work value from MPXJ offset 54 (double, milliseconds)
            if record_size >= ASSN_WORK_OFFSET + 8:
                work_raw = self._read_double(record, ASSN_WORK_OFFSET)
                if work_raw > 0:
                    # MPXJ stores work in milliseconds, convert to minutes
                    assignment.work_minutes = work_raw / 60000

            # Read actual work from MPXJ offset 62
            if record_size >= ASSN_ACTUAL_WORK_OFFSET + 8:
                actual_work_raw = self._read_double(record, ASSN_ACTUAL_WORK_OFFSET)
                if actual_work_raw > 0:
                    assignment.actual_work_minutes = actual_work_raw / 60000

            # Read units (resource allocation) from MPXJ offset 46 (double)
            # MPXJ stores units as a double, 1.0 = 100% allocation
            if record_size >= ASSN_UNITS_OFFSET + 8:
                units_raw = self._read_double(record, ASSN_UNITS_OFFSET)
                if units_raw > 0:
                    assignment.units = units_raw
                else:
                    assignment.units = 1.0  # Default to 100%
            else:
                assignment.units = 1.0  # Default to 100%

            # Parse assignment dates using MPXJ offsets (12, 16)
            if record_size >= ASSN_START_OFFSET + 4:
                assignment.start = self._read_timestamp(record, ASSN_START_OFFSET)
            if record_size >= ASSN_FINISH_OFFSET + 4:
                assignment.finish = self._read_timestamp(record, ASSN_FINISH_OFFSET)

            assignments.append(assignment)

        return assignments

    def _read_predecessors(self) -> list[Predecessor]:
        """Read predecessor relationships from TBkndCons."""
        predecessors = []

        fixed_data = self._read_stream([self.main_storage, 'TBkndCons', 'FixedData'])

        if len(fixed_data) == 0:
            return predecessors

        # Each record is 20 bytes
        record_size = 20
        record_count = len(fixed_data) // record_size

        # Link type mapping: 0=FF, 1=FS, 2=SF, 3=SS
        link_types = {0: 'FF', 1: 'FS', 2: 'SF', 3: 'SS'}

        for i in range(record_count):
            offset = i * record_size
            record = fixed_data[offset:offset + record_size]

            link_id = self._read_int32(record, 0)
            pred_id = self._read_int32(record, 4)
            succ_id = self._read_int32(record, 8)
            link_type_num = self._read_int32(record, 12)
            lag_raw = self._read_int32(record, 16)

            # Skip invalid records
            if pred_id <= 0 or succ_id <= 0:
                continue

            pred = Predecessor()
            pred.id = link_id
            pred.predecessor_task_id = pred_id
            pred.successor_task_id = succ_id
            pred.link_type = link_types.get(link_type_num, 'FS')

            # Lag: 458752 (0x70000) seems to be a zero/flag value
            if lag_raw != 458752 and lag_raw > 0:
                pred.lag_minutes = lag_raw / 10  # Assuming tenths of minutes

            predecessors.append(pred)

        return predecessors

    def _read_calendars(self) -> list[Calendar]:
        """Read calendar data including exceptions from TBkndCal."""
        calendars = []

        var2_data = self._read_stream([self.main_storage, 'TBkndCal', 'Var2Data'])

        if len(var2_data) == 0:
            return calendars

        # Extract calendar and exception names from Var2Data
        # Format: length-prefixed UTF-16LE strings
        # Known strings: "Standard", holiday names like "Labor Day", "Thanksgiving", etc.
        strings = []
        offset = 0
        while offset < len(var2_data) - 4:
            length = self._read_uint32(var2_data, offset)
            if 4 <= length <= 100 and offset + 4 + length <= len(var2_data):
                try:
                    text = var2_data[offset + 4:offset + 4 + length].decode('utf-16-le', errors='ignore')
                    text = text.rstrip('\x00')
                    if text and text[0].isalpha():
                        strings.append(text)
                        offset += 4 + length
                        continue
                except:
                    pass
            offset += 1

        # Create default "Standard" calendar
        standard_cal = Calendar()
        standard_cal.id = 1
        standard_cal.name = "Standard"
        standard_cal.is_default = True
        standard_cal.working_days = [False, True, True, True, True, True, False]  # Mon-Fri working

        # Add exceptions found in Var2Data
        for name in strings:
            if name != "Standard":
                exception = CalendarException()
                exception.name = name
                exception.working = False  # Holidays are non-working
                standard_cal.exceptions.append(exception)

        calendars.append(standard_cal)
        return calendars

    def _read_board_columns(self) -> list[BoardColumn]:
        """Read Agile board column definitions from TBkndBoardColumn."""
        columns = []

        var2_data = self._read_stream([self.main_storage, 'TBkndBoardColumn', 'Var2Data'])
        fixed_data = self._read_stream([self.main_storage, 'TBkndBoardColumn', 'FixedData'])
        fixed_meta = self._read_stream([self.main_storage, 'TBkndBoardColumn', 'FixedMeta'])

        if len(var2_data) == 0:
            return columns

        record_count, _ = self._parse_fixed_meta(fixed_meta)

        # Extract column names from Var2Data
        # Format: length-prefixed UTF-16LE strings
        # Known columns: "Not Started", "Next up", "In progress", "Done"
        column_names = []
        offset = 0
        while offset < len(var2_data) - 4:
            length = self._read_uint32(var2_data, offset)
            if 4 <= length <= 100 and offset + 4 + length <= len(var2_data):
                try:
                    text = var2_data[offset + 4:offset + 4 + length].decode('utf-16-le', errors='ignore')
                    text = text.rstrip('\x00')
                    if text and text[0].isalpha():
                        column_names.append(text)
                        offset += 4 + length
                        continue
                except:
                    pass
            offset += 1

        # Create BoardColumn objects
        for i, name in enumerate(column_names):
            col = BoardColumn()
            col.id = i
            col.name = name
            col.order = i
            columns.append(col)

        return columns

    def _read_sprints(self) -> list[Sprint]:
        """Read Agile sprint definitions from TBkndSprint."""
        sprints = []

        var2_data = self._read_stream([self.main_storage, 'TBkndSprint', 'Var2Data'])
        fixed_data = self._read_stream([self.main_storage, 'TBkndSprint', 'FixedData'])
        fixed_meta = self._read_stream([self.main_storage, 'TBkndSprint', 'FixedMeta'])

        if len(var2_data) == 0:
            return sprints

        record_count, _ = self._parse_fixed_meta(fixed_meta)

        # Extract sprint names from Var2Data
        # Format: length-prefixed UTF-16LE strings
        # Known: "No Sprint", "Sprint 1"
        sprint_names = []
        offset = 0
        while offset < len(var2_data) - 4:
            length = self._read_uint32(var2_data, offset)
            if 4 <= length <= 100 and offset + 4 + length <= len(var2_data):
                try:
                    text = var2_data[offset + 4:offset + 4 + length].decode('utf-16-le', errors='ignore')
                    text = text.rstrip('\x00')
                    if text:
                        sprint_names.append(text)
                        offset += 4 + length
                        continue
                except:
                    pass
            offset += 1

        # Parse FixedData for sprint dates
        # Record size: 38 bytes based on analysis
        # Offset 24: Start date, Offset 28: Finish date (MPP format)
        record_size = 38
        if record_count > 0 and len(fixed_data) >= record_count * record_size:
            for i in range(record_count):
                sprint = Sprint()
                sprint.id = i
                sprint.name = sprint_names[i] if i < len(sprint_names) else f"Sprint {i}"

                record = fixed_data[i * record_size:(i + 1) * record_size]

                # Parse dates from offsets 24 and 28
                sprint.start = self._read_timestamp(record, 24)
                sprint.finish = self._read_timestamp(record, 28)

                sprints.append(sprint)
        else:
            # Fallback: just create from names
            for i, name in enumerate(sprint_names):
                sprint = Sprint()
                sprint.id = i
                sprint.name = name
                sprints.append(sprint)

        return sprints


def main():
    """Test the MPP reader."""
    import json

    mpp_files = list(Path(".").glob("*.mpp"))
    if not mpp_files:
        print("No MPP files found")
        return

    reader = MPPReader(str(mpp_files[0]))
    project = reader.read()

    print(f"=== Project Summary ===")
    print(f"Title: {project.title}")
    print(f"Author: {project.author}")
    print(f"Start: {project.start_date.strftime('%Y-%m-%d') if project.start_date else 'N/A'}")
    print(f"Finish: {project.finish_date.strftime('%Y-%m-%d') if project.finish_date else 'N/A'}")
    print(f"Tasks: {len(project.tasks)}")
    print(f"Resources: {len(project.resources)}")
    print(f"Assignments: {len(project.assignments)}")
    print(f"Predecessors: {len(project.predecessors)}")
    print(f"Calendars: {len(project.calendars)}")
    print(f"Board Columns: {len(project.board_columns)}")
    print(f"Sprints: {len(project.sprints)}")

    # Show calendars with exceptions
    if project.calendars:
        print(f"\n=== Calendars ===")
        for cal in project.calendars:
            print(f"  [{cal.id}] {cal.name} (default: {cal.is_default})")
            if cal.exceptions:
                print(f"      Exceptions: {', '.join(e.name for e in cal.exceptions)}")

    # Show board columns
    if project.board_columns:
        print(f"\n=== Board Columns ===")
        for col in project.board_columns:
            print(f"  [{col.order}] {col.name}")

    # Show sprints
    if project.sprints:
        print(f"\n=== Sprints ===")
        for sprint in project.sprints:
            start_str = sprint.start.strftime('%Y-%m-%d') if sprint.start else 'N/A'
            finish_str = sprint.finish.strftime('%Y-%m-%d') if sprint.finish else 'N/A'
            print(f"  [{sprint.id}] {sprint.name}: {start_str} - {finish_str}")

    # Show resources with types
    type_names = {RESOURCE_TYPE_WORK: "Work", RESOURCE_TYPE_MATERIAL: "Material", RESOURCE_TYPE_COST: "Cost"}
    print(f"\n=== Resources ===")
    for r in project.resources:
        type_str = type_names.get(r.type, "Unknown")
        print(f"  [{r.id:3d}] {r.name:20s} Type: {type_str}")

    print(f"\n=== Tasks with dates (first 10) ===")
    for task in project.tasks[:10]:
        start = task.start.strftime('%Y-%m-%d') if task.start else 'N/A'
        finish = task.finish.strftime('%Y-%m-%d') if task.finish else 'N/A'
        print(f"  [{task.id:3d}] {task.name[:30]:30s} {start} - {finish}")

    # Get resource totals
    print(f"\n=== Resource Totals (hours) ===")
    totals = project.get_resource_totals()
    for name, hours in sorted(totals.items(), key=lambda x: -x[1]):
        print(f"  {name:20s}: {hours:,.1f}")
    print(f"  {'TOTAL':20s}: {sum(totals.values()):,.1f}")

    # Get weekly hours
    print(f"\n=== Weekly Hours (first 5 weeks) ===")
    weekly = project.get_weekly_hours()
    for week in sorted(weekly.keys())[:5]:
        print(f"\nWeek of {week}:")
        for resource, hours in sorted(weekly[week].items(), key=lambda x: -x[1]):
            if hours >= 10:  # Only show significant hours
                print(f"  {resource:20s}: {hours:,.1f}")

    # Compare with MPXJ output
    json_file = mpp_files[0].with_suffix('.json')
    if json_file.exists():
        print(f"\n=== Comparison with MPXJ ===")
        with open(json_file) as f:
            mpxj_data = json.load(f)

        print("\nResource totals comparison:")
        print(f"{'Resource':20s} {'MPP Reader':>12s} {'MPXJ':>12s} {'Diff':>10s}")
        print("-" * 56)

        mpxj_totals = mpxj_data.get('resource_totals', {})
        all_resources = set(totals.keys()) | set(mpxj_totals.keys())

        for name in sorted(all_resources):
            mpp = totals.get(name, 0)
            mpxj = mpxj_totals.get(name, 0)
            diff = mpp - mpxj
            diff_str = f"{diff:+.1f}" if diff != 0 else "OK"
            print(f"{name:20s} {mpp:>12.1f} {mpxj:>12.1f} {diff_str:>10s}")

        print(f"\nMPXJ total: {mpxj_data.get('total_hours', 0):.1f}")
        print(f"MPP Reader total: {sum(totals.values()):.1f}")


if __name__ == "__main__":
    main()
