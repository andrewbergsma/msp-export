#!/usr/bin/env python3
"""
Extract activities and resource assignments from Primavera P6 XML using pure Python.

This parser handles the P6 XML structure where:
- External project activities appear inside <Project external="true"> with minimal data
- Main project activities appear later with full detail and <ProjectObjectId> references
"""

import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from collections import defaultdict


# P6 XML namespace
NS = {'p6': 'http://xmlns.oracle.com/Primavera/P6/V21.12/API/BusinessObjects'}


def get_text(elem, tag, ns=NS):
    """Get text content of a child element, or None if not found."""
    child = elem.find(f'p6:{tag}', ns)
    if child is not None and child.text:
        return child.text.strip()
    return None


def get_float(elem, tag, ns=NS):
    """Get float value of a child element."""
    text = get_text(elem, tag, ns)
    if text:
        try:
            return float(text)
        except ValueError:
            return None
    return None


def get_int(elem, tag, ns=NS):
    """Get integer value of a child element."""
    text = get_text(elem, tag, ns)
    if text:
        try:
            return int(text)
        except ValueError:
            return None
    return None


def parse_activity_full(elem, ns=NS):
    """Parse a full Activity element (main project) into a dict."""
    return {
        # Identification
        'object_id': get_int(elem, 'ObjectId', ns),
        'id': get_text(elem, 'Id', ns),
        'name': get_text(elem, 'Name', ns),
        'type': get_text(elem, 'Type', ns),
        'status': get_text(elem, 'Status', ns),
        'project_object_id': get_int(elem, 'ProjectObjectId', ns),
        'wbs_object_id': get_int(elem, 'WBSObjectId', ns),
        'calendar_object_id': get_int(elem, 'CalendarObjectId', ns),
        'primary_resource_object_id': get_int(elem, 'PrimaryResourceObjectId', ns),
        'guid': get_text(elem, 'GUID', ns),

        # Scheduled dates
        'start_date': get_text(elem, 'StartDate', ns),
        'finish_date': get_text(elem, 'FinishDate', ns),
        'planned_start_date': get_text(elem, 'PlannedStartDate', ns),
        'planned_finish_date': get_text(elem, 'PlannedFinishDate', ns),

        # Actual dates
        'actual_start_date': get_text(elem, 'ActualStartDate', ns),
        'actual_finish_date': get_text(elem, 'ActualFinishDate', ns),

        # Early/Late dates (CPM)
        'early_start_date': get_text(elem, 'EarlyStartDate', ns),
        'early_finish_date': get_text(elem, 'EarlyFinishDate', ns),
        'late_start_date': get_text(elem, 'LateStartDate', ns),
        'late_finish_date': get_text(elem, 'LateFinishDate', ns),

        # Remaining dates
        'remaining_early_start_date': get_text(elem, 'RemainingEarlyStartDate', ns),
        'remaining_early_finish_date': get_text(elem, 'RemainingEarlyFinishDate', ns),
        'remaining_late_start_date': get_text(elem, 'RemainingLateStartDate', ns),
        'remaining_late_finish_date': get_text(elem, 'RemainingLateFinishDate', ns),

        # Duration
        'planned_duration': get_float(elem, 'PlannedDuration', ns),
        'actual_duration': get_float(elem, 'ActualDuration', ns),
        'remaining_duration': get_float(elem, 'RemainingDuration', ns),
        'at_completion_duration': get_float(elem, 'AtCompletionDuration', ns),
        'duration_type': get_text(elem, 'DurationType', ns),

        # Labor units (hours)
        'planned_labor_units': get_float(elem, 'PlannedLaborUnits', ns),
        'actual_labor_units': get_float(elem, 'ActualLaborUnits', ns),
        'remaining_labor_units': get_float(elem, 'RemainingLaborUnits', ns),
        'at_completion_labor_units': get_float(elem, 'AtCompletionLaborUnits', ns),

        # Non-labor units
        'planned_nonlabor_units': get_float(elem, 'PlannedNonLaborUnits', ns),
        'actual_nonlabor_units': get_float(elem, 'ActualNonLaborUnits', ns),
        'remaining_nonlabor_units': get_float(elem, 'RemainingNonLaborUnits', ns),

        # Labor costs
        'planned_labor_cost': get_float(elem, 'PlannedLaborCost', ns),
        'actual_labor_cost': get_float(elem, 'ActualLaborCost', ns),
        'remaining_labor_cost': get_float(elem, 'RemainingLaborCost', ns),
        'at_completion_labor_cost': get_float(elem, 'AtCompletionLaborCost', ns),

        # Non-labor costs
        'planned_nonlabor_cost': get_float(elem, 'PlannedNonLaborCost', ns),
        'actual_nonlabor_cost': get_float(elem, 'ActualNonLaborCost', ns),
        'remaining_nonlabor_cost': get_float(elem, 'RemainingNonLaborCost', ns),

        # Expense costs
        'at_completion_expense_cost': get_float(elem, 'AtCompletionExpenseCost', ns),

        # Progress percentages
        'percent_complete': get_float(elem, 'PercentComplete', ns),
        'duration_percent_complete': get_float(elem, 'DurationPercentComplete', ns),
        'physical_percent_complete': get_float(elem, 'PhysicalPercentComplete', ns),
        'units_percent_complete': get_float(elem, 'UnitsPercentComplete', ns),
        'scope_percent_complete': get_float(elem, 'ScopePercentComplete', ns),
        'percent_complete_type': get_text(elem, 'PercentCompleteType', ns),

        # Constraints
        'primary_constraint_type': get_text(elem, 'PrimaryConstraintType', ns),
        'primary_constraint_date': get_text(elem, 'PrimaryConstraintDate', ns),
        'secondary_constraint_type': get_text(elem, 'SecondaryConstraintType', ns),
        'secondary_constraint_date': get_text(elem, 'SecondaryConstraintDate', ns),

        # Leveling
        'leveling_priority': get_text(elem, 'LevelingPriority', ns),

        # Other
        'review_status': get_text(elem, 'ReviewStatus', ns),
        'auto_compute_actuals': get_int(elem, 'AutoComputeActuals', ns) == 1,
    }


def parse_activity_minimal(elem, ns=NS):
    """Parse a minimal Activity element (external project) into a dict."""
    return {
        'object_id': get_int(elem, 'ObjectId', ns),
        'id': get_text(elem, 'Id', ns),
        'name': get_text(elem, 'Name', ns),
        'type': get_text(elem, 'Type', ns),
        'is_external': True,
    }


def parse_resource(elem, ns=NS):
    """Parse a Resource element into a dict."""
    return {
        'object_id': get_int(elem, 'ObjectId', ns),
        'id': get_text(elem, 'Id', ns),
        'name': get_text(elem, 'Name', ns),
        'resource_type': get_text(elem, 'ResourceType', ns),
        'email': get_text(elem, 'EmailAddress', ns),
        'title': get_text(elem, 'Title', ns),
        'max_units_per_time': get_float(elem, 'MaxUnitsPerTime', ns),
        'default_units_per_time': get_float(elem, 'DefaultUnitsPerTime', ns),
        'price_per_unit': get_float(elem, 'PricePerUnit', ns),
        'overtime_factor': get_float(elem, 'OvertimeFactor', ns),
        'calendar_name': get_text(elem, 'CalendarName', ns),
        'guid': get_text(elem, 'GUID', ns),
    }


def parse_resource_assignment(elem, ns=NS):
    """Parse a ResourceAssignment element into a dict."""
    return {
        'object_id': get_int(elem, 'ObjectId', ns),
        'activity_object_id': get_int(elem, 'ActivityObjectId', ns),
        'resource_object_id': get_int(elem, 'ResourceObjectId', ns),
        'role_object_id': get_int(elem, 'RoleObjectId', ns),

        # Dates
        'start_date': get_text(elem, 'StartDate', ns),
        'finish_date': get_text(elem, 'FinishDate', ns),
        'actual_start_date': get_text(elem, 'ActualStartDate', ns),
        'actual_finish_date': get_text(elem, 'ActualFinishDate', ns),
        'planned_start_date': get_text(elem, 'PlannedStartDate', ns),
        'planned_finish_date': get_text(elem, 'PlannedFinishDate', ns),

        # Units (hours)
        'planned_units': get_float(elem, 'PlannedUnits', ns),
        'actual_units': get_float(elem, 'ActualUnits', ns),
        'remaining_units': get_float(elem, 'RemainingUnits', ns),
        'at_completion_units': get_float(elem, 'AtCompletionUnits', ns),
        'actual_regular_units': get_float(elem, 'ActualRegularUnits', ns),
        'actual_overtime_units': get_float(elem, 'ActualOvertimeUnits', ns),

        # Costs
        'planned_cost': get_float(elem, 'PlannedCost', ns),
        'actual_cost': get_float(elem, 'ActualCost', ns),
        'remaining_cost': get_float(elem, 'RemainingCost', ns),
        'at_completion_cost': get_float(elem, 'AtCompletionCost', ns),
        'actual_regular_cost': get_float(elem, 'ActualRegularCost', ns),
        'actual_overtime_cost': get_float(elem, 'ActualOvertimeCost', ns),

        # Progress
        'percent_complete': get_float(elem, 'PercentComplete', ns),
        'assignment_percent_complete': get_float(elem, 'AssignmentPercentComplete', ns),
        'duration_percent_complete': get_float(elem, 'DurationPercentComplete', ns),

        # Flags
        'is_primary_resource': get_text(elem, 'IsPrimaryResource', ns) == '1',
        'is_cost_units_linked': get_text(elem, 'IsCostUnitsLinked', ns) == '1',

        # Names (may be included in export)
        'resource_name': get_text(elem, 'ResourceName', ns),
        'activity_name': get_text(elem, 'ActivityName', ns),
        'guid': get_text(elem, 'GUID', ns),
    }


def parse_wbs(elem, ns=NS):
    """Parse a WBS element into a dict."""
    return {
        'object_id': get_int(elem, 'ObjectId', ns),
        'code': get_text(elem, 'Code', ns),
        'name': get_text(elem, 'Name', ns),
        'parent_object_id': get_int(elem, 'ParentObjectId', ns),
        'project_object_id': get_int(elem, 'ProjectObjectId', ns),
        'sequence_number': get_int(elem, 'SequenceNumber', ns),
        'guid': get_text(elem, 'GUID', ns),
    }


def is_full_activity(elem, ns=NS):
    """Check if this is a full activity element (has ProjectObjectId)."""
    return elem.find(f'p6:ProjectObjectId', ns) is not None


def main():
    if len(sys.argv) < 2:
        print("Usage: python extract_p6_xml.py <input.xml> [output.json] [--include-external]")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = None
    include_external = '--include-external' in sys.argv

    for arg in sys.argv[2:]:
        if not arg.startswith('--') and output_path is None:
            output_path = Path(arg)

    print(f"Reading: {input_path}")
    if not include_external:
        print("Note: Excluding external project activities (use --include-external to include)")

    # Containers
    activities = []
    external_activities = []
    resources = []
    assignments = []
    wbs_elements = []
    projects = []
    main_project_id = None

    # Track context for external project detection
    in_external_project = False
    current_project_id = None

    print("Parsing XML (streaming)...")

    # Track counts for progress
    counts = defaultdict(int)

    # Stream parse the file
    context = ET.iterparse(str(input_path), events=['start', 'end'])

    for event, elem in context:
        # Handle namespace prefix
        tag = elem.tag
        if '}' in tag:
            tag = tag.split('}')[1]

        if event == 'start':
            if tag == 'Project':
                external = elem.get('external')
                in_external_project = external == 'true'

        elif event == 'end':
            if tag == 'Project':
                # Check if this is the main project (not external, has full details)
                if not in_external_project:
                    obj_id = get_int(elem, 'ObjectId', NS)
                    if obj_id and get_text(elem, 'ActivityDefaultActivityType', NS):
                        # This is the main project element with full details
                        main_project_id = obj_id
                        projects.append({
                            'object_id': obj_id,
                            'id': get_text(elem, 'Id', NS),
                            'name': get_text(elem, 'Name', NS),
                            'planned_start_date': get_text(elem, 'PlannedStartDate', NS),
                            'scheduled_finish_date': get_text(elem, 'ScheduledFinishDate', NS),
                            'status': get_text(elem, 'Status', NS),
                        })
                in_external_project = False

            elif tag == 'Activity':
                counts['activities'] += 1
                if counts['activities'] % 5000 == 0:
                    print(f"  Parsed {counts['activities']} activities...")

                # Check if full activity (has ProjectObjectId) or minimal (external)
                if is_full_activity(elem, NS):
                    activity = parse_activity_full(elem, NS)
                    activities.append(activity)
                else:
                    # Minimal activity from external project
                    activity = parse_activity_minimal(elem, NS)
                    external_activities.append(activity)

                elem.clear()

            elif tag == 'Resource':
                resources.append(parse_resource(elem, NS))
                counts['resources'] += 1
                elem.clear()

            elif tag == 'ResourceAssignment':
                assignments.append(parse_resource_assignment(elem, NS))
                counts['assignments'] += 1
                if counts['assignments'] % 5000 == 0:
                    print(f"  Parsed {counts['assignments']} assignments...")
                elem.clear()

            elif tag == 'WBS':
                wbs_elements.append(parse_wbs(elem, NS))
                counts['wbs'] += 1
                elem.clear()

    print(f"\nExtracted:")
    print(f"  {len(activities):,} main project activities")
    print(f"  {len(external_activities):,} external project activities")
    print(f"  {len(resources):,} resources")
    print(f"  {len(assignments):,} resource assignments")
    print(f"  {len(wbs_elements):,} WBS elements")

    # Build lookup tables
    activity_lookup = {a['object_id']: a for a in activities if a['object_id']}
    resource_lookup = {r['object_id']: r for r in resources if r['object_id']}
    wbs_lookup = {w['object_id']: w for w in wbs_elements if w['object_id']}

    # Enrich assignments with activity and resource names
    for assignment in assignments:
        activity_id = assignment.get('activity_object_id')
        resource_id = assignment.get('resource_object_id')

        if activity_id and activity_id in activity_lookup:
            act = activity_lookup[activity_id]
            assignment['activity_id'] = act.get('id')
            if not assignment.get('activity_name'):
                assignment['activity_name'] = act.get('name')

        if resource_id and resource_id in resource_lookup:
            res = resource_lookup[resource_id]
            assignment['resource_id'] = res.get('id')
            if not assignment.get('resource_name'):
                assignment['resource_name'] = res.get('name')

    # Enrich activities with WBS info
    for activity in activities:
        wbs_id = activity.get('wbs_object_id')
        if wbs_id and wbs_id in wbs_lookup:
            wbs = wbs_lookup[wbs_id]
            activity['wbs_code'] = wbs.get('code')
            activity['wbs_name'] = wbs.get('name')

        # Add primary resource name
        res_id = activity.get('primary_resource_object_id')
        if res_id and res_id in resource_lookup:
            activity['primary_resource_name'] = resource_lookup[res_id].get('name')

    # Build output
    output = {
        'project': projects[0] if projects else {'name': 'Unknown'},
        'summary': {
            'main_project_activity_count': len(activities),
            'external_activity_count': len(external_activities),
            'resource_count': len(resources),
            'assignment_count': len(assignments),
            'wbs_count': len(wbs_elements),
        },
        'activities': activities,
        'resources': resources,
        'resource_assignments': assignments,
        'wbs': wbs_elements,
    }

    if include_external:
        output['external_activities'] = external_activities

    # Output
    if output_path:
        print(f"\nWriting to: {output_path}")
        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2)
        print(f"Done! File size: {output_path.stat().st_size / 1024 / 1024:.1f} MB")
    else:
        print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
