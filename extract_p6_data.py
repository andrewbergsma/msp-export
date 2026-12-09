#!/usr/bin/env python3
"""
Extract activities and resource assignments from Primavera P6 XML using MPXJ.

MPXJ is a Java library with Python bindings (via JPype) that can read various
project formats including Primavera P6 XML, XER, MS Project MPP/XML, and many others.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

# Initialize MPXJ (starts JVM and loads Java classes)
import mpxj

# Access the Java reader classes via JPype
from net.sf.mpxj.reader import UniversalProjectReader


def serialize_value(val):
    """Convert MPXJ Java objects to Python-serializable types."""
    if val is None:
        return None

    # Handle Python primitives
    if isinstance(val, (str, int, float, bool)):
        return val

    # Handle Java Number types
    if hasattr(val, 'doubleValue'):
        return val.doubleValue()
    if hasattr(val, 'intValue'):
        return val.intValue()

    # Handle Java Date/LocalDateTime
    if hasattr(val, 'getTime'):  # java.util.Date
        return datetime.fromtimestamp(val.getTime() / 1000).isoformat()
    if hasattr(val, 'toEpochSecond'):  # LocalDateTime
        return str(val)

    # Handle Duration objects
    if hasattr(val, 'getDuration') and hasattr(val, 'getUnits'):
        duration = val.getDuration()
        units = val.getUnits()
        return {
            'duration': float(duration) if duration else 0,
            'units': str(units) if units else None
        }

    # Handle Rate objects (cost per time)
    if hasattr(val, 'getAmount') and hasattr(val, 'getUnits'):
        return {
            'amount': float(val.getAmount()) if val.getAmount() else 0,
            'units': str(val.getUnits()) if val.getUnits() else None
        }

    # Handle percentage (Number type)
    if hasattr(val, 'floatValue'):
        return val.floatValue()

    # Try string conversion as fallback
    return str(val)


def extract_task_fields(task):
    """Extract all available fields from a task/activity."""
    data = {}

    # Core identification
    data['id'] = serialize_value(task.getID())
    data['unique_id'] = serialize_value(task.getUniqueID())
    data['activity_id'] = task.getActivityID()  # P6 activity code
    data['name'] = task.getName()
    data['wbs'] = task.getWBS()

    # Dates
    data['start'] = serialize_value(task.getStart())
    data['finish'] = serialize_value(task.getFinish())
    data['actual_start'] = serialize_value(task.getActualStart())
    data['actual_finish'] = serialize_value(task.getActualFinish())
    data['baseline_start'] = serialize_value(task.getBaselineStart())
    data['baseline_finish'] = serialize_value(task.getBaselineFinish())
    data['early_start'] = serialize_value(task.getEarlyStart())
    data['early_finish'] = serialize_value(task.getEarlyFinish())
    data['late_start'] = serialize_value(task.getLateStart())
    data['late_finish'] = serialize_value(task.getLateFinish())

    # Duration and work
    data['duration'] = serialize_value(task.getDuration())
    data['actual_duration'] = serialize_value(task.getActualDuration())
    data['remaining_duration'] = serialize_value(task.getRemainingDuration())
    data['work'] = serialize_value(task.getWork())
    data['actual_work'] = serialize_value(task.getActualWork())
    data['remaining_work'] = serialize_value(task.getRemainingWork())

    # Progress
    data['percent_complete'] = serialize_value(task.getPercentageComplete())
    data['physical_percent_complete'] = serialize_value(task.getPhysicalPercentComplete())

    # Costs
    data['cost'] = serialize_value(task.getCost())
    data['actual_cost'] = serialize_value(task.getActualCost())
    data['remaining_cost'] = serialize_value(task.getRemainingCost())
    data['baseline_cost'] = serialize_value(task.getBaselineCost())

    # Float/slack
    data['total_slack'] = serialize_value(task.getTotalSlack())
    data['free_slack'] = serialize_value(task.getFreeSlack())
    data['critical'] = task.getCritical()

    # Type and status
    data['milestone'] = task.getMilestone()
    data['summary'] = task.getSummary()
    data['active'] = task.getActive()

    # Hierarchy
    data['outline_level'] = serialize_value(task.getOutlineLevel())
    data['outline_number'] = task.getOutlineNumber()
    parent = task.getParentTask()
    data['parent_task_unique_id'] = serialize_value(parent.getUniqueID()) if parent else None

    # Constraints
    constraint_type = task.getConstraintType()
    data['constraint_type'] = str(constraint_type) if constraint_type else None
    data['constraint_date'] = serialize_value(task.getConstraintDate())

    # Priority
    priority = task.getPriority()
    data['priority'] = serialize_value(priority.getValue()) if priority else None

    # Notes
    data['notes'] = task.getNotes()

    # Calendar
    calendar = task.getCalendar()
    data['calendar_name'] = calendar.getName() if calendar else None

    return data


def extract_resource_fields(resource):
    """Extract all available fields from a resource."""
    data = {}

    data['id'] = serialize_value(resource.getID())
    data['unique_id'] = serialize_value(resource.getUniqueID())
    data['name'] = resource.getName()
    data['initials'] = resource.getInitials()

    # Type (Work, Material, Cost)
    resource_type = resource.getType()
    data['type'] = str(resource_type) if resource_type else None

    # Capacity and rates
    data['max_units'] = serialize_value(resource.getMaxUnits())
    data['standard_rate'] = serialize_value(resource.getStandardRate())
    data['overtime_rate'] = serialize_value(resource.getOvertimeRate())
    data['cost_per_use'] = serialize_value(resource.getCostPerUse())

    # Email/contact
    data['email'] = resource.getEmailAddress()

    # Calendar
    calendar = resource.getCalendar()
    data['calendar_name'] = calendar.getName() if calendar else None

    return data


def extract_assignment_fields(assignment):
    """Extract all available fields from a resource assignment."""
    data = {}

    data['unique_id'] = serialize_value(assignment.getUniqueID())

    # Task reference
    task = assignment.getTask()
    if task:
        data['task_unique_id'] = serialize_value(task.getUniqueID())
        data['task_id'] = serialize_value(task.getID())
        data['task_activity_id'] = task.getActivityID()
        data['task_name'] = task.getName()

    # Resource reference
    resource = assignment.getResource()
    if resource:
        data['resource_unique_id'] = serialize_value(resource.getUniqueID())
        data['resource_id'] = serialize_value(resource.getID())
        data['resource_name'] = resource.getName()

    # Dates
    data['start'] = serialize_value(assignment.getStart())
    data['finish'] = serialize_value(assignment.getFinish())
    data['actual_start'] = serialize_value(assignment.getActualStart())
    data['actual_finish'] = serialize_value(assignment.getActualFinish())

    # Work/units
    data['work'] = serialize_value(assignment.getWork())
    data['actual_work'] = serialize_value(assignment.getActualWork())
    data['remaining_work'] = serialize_value(assignment.getRemainingWork())
    data['units'] = serialize_value(assignment.getUnits())

    # Costs
    data['cost'] = serialize_value(assignment.getCost())
    data['actual_cost'] = serialize_value(assignment.getActualCost())
    data['remaining_cost'] = serialize_value(assignment.getRemainingCost())

    # Progress
    data['percent_work_complete'] = serialize_value(assignment.getPercentageWorkComplete())

    return data


def main():
    if len(sys.argv) < 2:
        print("Usage: python extract_p6_data.py <input.xml> [output.json]")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    print(f"Reading: {input_path}")

    # Use UniversalProjectReader - it auto-detects file format
    reader = UniversalProjectReader()
    project = reader.read(str(input_path))

    props = project.getProjectProperties()
    print(f"Project: {props.getName()}")

    # Extract tasks/activities
    tasks = []
    task_count = 0
    for task in project.getTasks():
        task_count += 1
        if task.getID() is not None:  # Skip null tasks
            tasks.append(extract_task_fields(task))
        if task_count % 5000 == 0:
            print(f"  Processed {task_count} tasks...")

    print(f"Extracted {len(tasks)} activities")

    # Extract resources
    resources = []
    for resource in project.getResources():
        if resource.getID() is not None:
            resources.append(extract_resource_fields(resource))

    print(f"Extracted {len(resources)} resources")

    # Extract resource assignments
    assignments = []
    assign_count = 0
    for assignment in project.getResourceAssignments():
        assign_count += 1
        assignments.append(extract_assignment_fields(assignment))
        if assign_count % 5000 == 0:
            print(f"  Processed {assign_count} assignments...")

    print(f"Extracted {len(assignments)} resource assignments")

    # Build output structure
    output = {
        'project': {
            'name': props.getName(),
            'start_date': serialize_value(props.getStartDate()),
            'finish_date': serialize_value(props.getFinishDate()),
        },
        'summary': {
            'activity_count': len(tasks),
            'resource_count': len(resources),
            'assignment_count': len(assignments),
        },
        'activities': tasks,
        'resources': resources,
        'resource_assignments': assignments,
    }

    # Output
    if output_path:
        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2)
        print(f"Written to: {output_path}")
    else:
        print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
