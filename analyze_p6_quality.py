#!/usr/bin/env python3
"""
Data quality analysis for lossless P6 JSON extraction.

Analyzes every field to determine:
- Integer/Float: min, max, decimal places distribution
- Date: min date, max date
- Text: min length, max length, sample values
- Null rates and empty rates
"""

import json
import sys
import re
from pathlib import Path
from collections import defaultdict
from datetime import datetime


# ISO date pattern (P6 format: 2026-03-24T16:00:00)
DATE_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$')

# Integer pattern (whole numbers, possibly negative)
INT_PATTERN = re.compile(r'^-?\d+$')

# Float pattern (has decimal point)
FLOAT_PATTERN = re.compile(r'^-?\d+\.\d+$')


class FieldStats:
    """Track statistics for a single field."""

    def __init__(self, field_name):
        self.field_name = field_name
        self.count = 0
        self.nil_count = 0  # __NIL__ values
        self.empty_count = 0  # "" values
        self.value_count = 0  # actual values

        # Type detection
        self.types_seen = defaultdict(int)

        # Unique value tracking
        self.unique_values = set()

        # Numeric stats
        self.numeric_values = []
        self.decimal_places = defaultdict(int)

        # Date stats
        self.date_values = []

        # Text stats
        self.text_lengths = []
        self.sample_values = set()

    def add_value(self, value):
        self.count += 1

        if value == '__NIL__':
            self.nil_count += 1
            self.types_seen['nil'] += 1
            return

        if value == '':
            self.empty_count += 1
            self.types_seen['empty'] += 1
            return

        self.value_count += 1

        # Track unique values (limit storage for very high cardinality fields)
        if len(self.unique_values) < 100000:
            self.unique_values.add(value)

        # Type detection and stats collection
        if DATE_PATTERN.match(value):
            self.types_seen['date'] += 1
            try:
                dt = datetime.fromisoformat(value)
                self.date_values.append(dt)
            except ValueError:
                pass

        elif FLOAT_PATTERN.match(value):
            self.types_seen['float'] += 1
            try:
                num = float(value)
                self.numeric_values.append(num)
                # Count decimal places
                if '.' in value:
                    decimals = len(value.split('.')[1])
                    self.decimal_places[decimals] += 1
            except ValueError:
                pass

        elif INT_PATTERN.match(value):
            self.types_seen['integer'] += 1
            try:
                num = int(value)
                self.numeric_values.append(num)
                self.decimal_places[0] += 1
            except ValueError:
                pass

        else:
            self.types_seen['text'] += 1
            self.text_lengths.append(len(value))
            if len(self.sample_values) < 5:
                # Store truncated samples
                sample = value[:50] + '...' if len(value) > 50 else value
                self.sample_values.add(sample)

    def get_dominant_type(self):
        """Return the most common non-null type."""
        type_counts = {k: v for k, v in self.types_seen.items()
                       if k not in ('nil', 'empty')}
        if not type_counts:
            return 'null_only'
        return max(type_counts, key=type_counts.get)

    def get_report(self):
        """Generate statistics report for this field."""
        unique_count = len(self.unique_values)
        unique_truncated = unique_count >= 100000

        report = {
            'field': self.field_name,
            'total_count': self.count,
            'nil_count': self.nil_count,
            'empty_count': self.empty_count,
            'value_count': self.value_count,
            'unique_count': unique_count,
            'unique_truncated': unique_truncated,
            'nil_rate': f"{(self.nil_count / self.count * 100):.1f}%" if self.count else "N/A",
            'dominant_type': self.get_dominant_type(),
        }

        dom_type = self.get_dominant_type()

        if dom_type in ('integer', 'float') and self.numeric_values:
            report['min'] = min(self.numeric_values)
            report['max'] = max(self.numeric_values)
            report['decimal_places'] = dict(self.decimal_places)

            # Check if all values are same
            unique_vals = set(self.numeric_values)
            if len(unique_vals) == 1:
                report['note'] = f'All values are {list(unique_vals)[0]}'
            elif len(unique_vals) <= 10:
                report['unique_values'] = sorted(unique_vals)

        elif dom_type == 'date' and self.date_values:
            report['min_date'] = min(self.date_values).isoformat()
            report['max_date'] = max(self.date_values).isoformat()

        elif dom_type == 'text' and self.text_lengths:
            report['min_length'] = min(self.text_lengths)
            report['max_length'] = max(self.text_lengths)
            report['sample_values'] = list(self.sample_values)[:5]

        return report


def analyze_entity(entities, entity_name):
    """Analyze all fields in a list of entity dicts."""
    if not entities:
        return {}

    field_stats = defaultdict(lambda: None)

    for entity in entities:
        analyze_dict(entity, '', field_stats)

    return {name: stats.get_report() for name, stats in field_stats.items() if stats}


def analyze_dict(d, prefix, field_stats):
    """Recursively analyze a dict, tracking field paths."""
    if not isinstance(d, dict):
        return

    for key, value in d.items():
        field_path = f"{prefix}.{key}" if prefix else key

        if isinstance(value, list):
            # Handle arrays (like UDF, Code)
            for i, item in enumerate(value):
                if isinstance(item, dict):
                    analyze_dict(item, f"{field_path}[]", field_stats)
                else:
                    # Array of primitives
                    if field_stats[f"{field_path}[]"] is None:
                        field_stats[f"{field_path}[]"] = FieldStats(f"{field_path}[]")
                    field_stats[f"{field_path}[]"].add_value(str(item))

        elif isinstance(value, dict):
            analyze_dict(value, field_path, field_stats)

        else:
            # Primitive value
            if field_stats[field_path] is None:
                field_stats[field_path] = FieldStats(field_path)
            field_stats[field_path].add_value(str(value) if value is not None else '__NIL__')


def format_report(entity_name, field_reports):
    """Format field reports for display."""
    lines = []
    lines.append(f"\n{'='*80}")
    lines.append(f" {entity_name.upper()}")
    lines.append(f"{'='*80}")

    # Group by type
    by_type = defaultdict(list)
    for report in field_reports.values():
        by_type[report['dominant_type']].append(report)

    type_order = ['integer', 'float', 'date', 'text', 'nil_only', 'empty', 'null_only']

    for dtype in type_order:
        if dtype not in by_type:
            continue

        lines.append(f"\n--- {dtype.upper()} FIELDS ---")

        for r in sorted(by_type[dtype], key=lambda x: x['field']):
            lines.append(f"\n  {r['field']}")
            unique_str = f"{r['unique_count']:,}" + ("+" if r.get('unique_truncated') else "")
            lines.append(f"    Count: {r['value_count']:,} values, {r['nil_count']:,} nil, {r['empty_count']:,} empty | Unique: {unique_str}")

            if dtype in ('integer', 'float'):
                if 'min' in r:
                    lines.append(f"    Range: {r['min']} to {r['max']}")
                if 'decimal_places' in r:
                    dp = r['decimal_places']
                    dp_str = ', '.join(f"{k}dp:{v}" for k, v in sorted(dp.items()))
                    lines.append(f"    Decimals: {dp_str}")
                if 'note' in r:
                    lines.append(f"    Note: {r['note']}")
                if 'unique_values' in r:
                    lines.append(f"    Values: {r['unique_values']}")

            elif dtype == 'date':
                if 'min_date' in r:
                    lines.append(f"    Range: {r['min_date']} to {r['max_date']}")

            elif dtype == 'text':
                if 'min_length' in r:
                    lines.append(f"    Length: {r['min_length']} to {r['max_length']} chars")
                if 'sample_values' in r:
                    samples = r['sample_values'][:3]
                    lines.append(f"    Samples: {samples}")

    return '\n'.join(lines)


def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze_p6_quality.py <lossless.json> [output.txt]")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    print(f"Loading: {input_path}")
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print("Analyzing data quality...")

    # Entities to analyze
    entities_to_analyze = [
        ('activities', 'Activities'),
        ('resources', 'Resources'),
        ('resource_assignments', 'Resource Assignments'),
        ('wbs', 'WBS'),
        ('relationships', 'Relationships'),
        ('calendars', 'Calendars'),
        ('udf_types', 'UDF Types'),
        ('activity_codes', 'Activity Codes'),
        ('activity_code_types', 'Activity Code Types'),
    ]

    all_reports = []
    json_output = {}

    for key, name in entities_to_analyze:
        if key in data and data[key]:
            print(f"  Analyzing {name}...")
            reports = analyze_entity(data[key], name)
            json_output[key] = reports
            all_reports.append(format_report(name, reports))

    # Combine all reports
    full_report = '\n'.join(all_reports)

    # Summary statistics
    summary_lines = []
    summary_lines.append("\n" + "="*80)
    summary_lines.append(" SUMMARY")
    summary_lines.append("="*80)

    for key, name in entities_to_analyze:
        if key in json_output:
            field_count = len(json_output[key])
            summary_lines.append(f"  {name}: {field_count} fields analyzed")

    full_report = '\n'.join(summary_lines) + full_report

    # Output
    if output_path:
        # Write text report
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(full_report)
        print(f"\nText report written to: {output_path}")

        # Write JSON report
        json_path = output_path.with_suffix('.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(json_output, f, indent=2, default=str)
        print(f"JSON report written to: {json_path}")
    else:
        print(full_report)


if __name__ == '__main__':
    main()
