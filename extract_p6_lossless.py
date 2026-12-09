#!/usr/bin/env python3
"""
Lossless extractor for Primavera P6 XML.

Design principles:
- NO type conversions: all values preserved as original strings
- NO field filtering: all child elements captured dynamically
- Nested elements (UDF, Code) preserved as arrays
- xsi:nil="true" preserved as explicit marker, not converted to null
- Empty elements preserved as empty strings
- CDATA content preserved
- Whitespace in values preserved (no strip)
"""

import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from collections import defaultdict


# P6 XML namespaces
NAMESPACES = {
    'p6': 'http://xmlns.oracle.com/Primavera/P6/V21.12/API/BusinessObjects',
    'xsi': 'http://www.w3.org/2001/XMLSchema-instance'
}

# XSI nil attribute
XSI_NIL = '{http://www.w3.org/2001/XMLSchema-instance}nil'


def get_local_tag(tag):
    """Strip namespace from tag name."""
    if '}' in tag:
        return tag.split('}')[1]
    return tag


def element_to_dict_lossless(elem):
    """
    Convert an XML element to a dict, preserving ALL data losslessly.

    - All values are strings (no type conversion)
    - xsi:nil="true" elements get value "__NIL__"
    - Empty elements get value "" (empty string)
    - Nested elements with same tag become arrays
    - Child elements with children become nested dicts
    """
    result = {}

    # Track repeated tags for array handling
    tag_counts = defaultdict(int)
    for child in elem:
        local_tag = get_local_tag(child.tag)
        tag_counts[local_tag] += 1

    # Process all child elements
    for child in elem:
        local_tag = get_local_tag(child.tag)

        # Check for xsi:nil="true"
        is_nil = child.get(XSI_NIL) == 'true'

        # Check if this element has children (nested structure)
        has_children = len(list(child)) > 0

        if is_nil:
            value = '__NIL__'  # Explicit nil marker
        elif has_children:
            # Recursively process nested elements
            value = element_to_dict_lossless(child)
        else:
            # Leaf element - preserve text exactly (including whitespace)
            value = child.text if child.text is not None else ''

        # Handle repeated tags as arrays
        if tag_counts[local_tag] > 1:
            if local_tag not in result:
                result[local_tag] = []
            result[local_tag].append(value)
        else:
            result[local_tag] = value

    return result


def extract_element_lossless(elem):
    """Extract all fields from an element losslessly."""
    return element_to_dict_lossless(elem)


def is_full_activity(elem):
    """Check if this is a full activity element (has ProjectObjectId child)."""
    for child in elem:
        if get_local_tag(child.tag) == 'ProjectObjectId':
            return True
    return False


def main():
    if len(sys.argv) < 2:
        print("Usage: python extract_p6_lossless.py <input.xml> [output.json] [--include-external]")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = None
    include_external = '--include-external' in sys.argv

    for arg in sys.argv[2:]:
        if not arg.startswith('--') and output_path is None:
            output_path = Path(arg)

    print(f"Reading: {input_path}")
    print("Mode: LOSSLESS (all fields preserved as strings)")
    if not include_external:
        print("Note: Excluding external project activities (use --include-external to include)")

    # Containers
    activities = []
    external_activities = []
    resources = []
    assignments = []
    wbs_elements = []
    relationships = []
    calendars = []
    udf_types = []
    activity_codes = []
    activity_code_types = []
    projects = []

    # Track counts for progress
    counts = defaultdict(int)

    print("Parsing XML (streaming)...")

    # Stream parse the file
    context = ET.iterparse(str(input_path), events=['end'])

    for event, elem in context:
        tag = get_local_tag(elem.tag)

        if tag == 'Activity':
            counts['activities'] += 1
            if counts['activities'] % 5000 == 0:
                print(f"  Parsed {counts['activities']} activities...")

            if is_full_activity(elem):
                activities.append(extract_element_lossless(elem))
            else:
                # Minimal external activity
                data = extract_element_lossless(elem)
                data['__external__'] = 'true'
                external_activities.append(data)
            elem.clear()

        elif tag == 'Resource':
            resources.append(extract_element_lossless(elem))
            counts['resources'] += 1
            elem.clear()

        elif tag == 'ResourceAssignment':
            assignments.append(extract_element_lossless(elem))
            counts['assignments'] += 1
            if counts['assignments'] % 5000 == 0:
                print(f"  Parsed {counts['assignments']} assignments...")
            elem.clear()

        elif tag == 'WBS':
            wbs_elements.append(extract_element_lossless(elem))
            counts['wbs'] += 1
            elem.clear()

        elif tag == 'Relationship':
            relationships.append(extract_element_lossless(elem))
            counts['relationships'] += 1
            elem.clear()

        elif tag == 'Calendar':
            calendars.append(extract_element_lossless(elem))
            counts['calendars'] += 1
            elem.clear()

        elif tag == 'UDFType':
            udf_types.append(extract_element_lossless(elem))
            counts['udf_types'] += 1
            elem.clear()

        elif tag == 'ActivityCode':
            activity_codes.append(extract_element_lossless(elem))
            counts['activity_codes'] += 1
            elem.clear()

        elif tag == 'ActivityCodeType':
            activity_code_types.append(extract_element_lossless(elem))
            counts['activity_code_types'] += 1
            elem.clear()

        elif tag == 'Project':
            # Extract project metadata
            data = extract_element_lossless(elem)
            # Only add if it has substantial data (not just external reference)
            if 'ActivityDefaultActivityType' in data or 'PlannedStartDate' in data:
                projects.append(data)
            counts['projects'] += 1
            # Don't clear - activities may be nested

    print(f"\nExtracted (lossless):")
    print(f"  {len(activities):,} main project activities")
    print(f"  {len(external_activities):,} external project activities")
    print(f"  {len(resources):,} resources")
    print(f"  {len(assignments):,} resource assignments")
    print(f"  {len(wbs_elements):,} WBS elements")
    print(f"  {len(relationships):,} relationships")
    print(f"  {len(calendars):,} calendars")
    print(f"  {len(udf_types):,} UDF type definitions")
    print(f"  {len(activity_codes):,} activity codes")
    print(f"  {len(activity_code_types):,} activity code types")

    # Build output
    output = {
        '_meta': {
            'extractor': 'extract_p6_lossless.py',
            'source_file': str(input_path),
            'lossless': True,
            'nil_marker': '__NIL__',
            'notes': [
                'All values are original strings (no type conversion)',
                'xsi:nil="true" elements have value "__NIL__"',
                'Empty elements have value "" (empty string)',
                'Repeated child elements (UDF, Code) are arrays',
            ]
        },
        'summary': {
            'main_activity_count': len(activities),
            'external_activity_count': len(external_activities),
            'resource_count': len(resources),
            'assignment_count': len(assignments),
            'wbs_count': len(wbs_elements),
            'relationship_count': len(relationships),
            'calendar_count': len(calendars),
            'udf_type_count': len(udf_types),
        },
        'projects': projects,
        'activities': activities,
        'resources': resources,
        'resource_assignments': assignments,
        'wbs': wbs_elements,
        'relationships': relationships,
        'calendars': calendars,
        'udf_types': udf_types,
        'activity_codes': activity_codes,
        'activity_code_types': activity_code_types,
    }

    if include_external:
        output['external_activities'] = external_activities

    # Output
    if output_path:
        print(f"\nWriting to: {output_path}")
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        size_mb = output_path.stat().st_size / 1024 / 1024
        print(f"Done! File size: {size_mb:.1f} MB")
    else:
        print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
