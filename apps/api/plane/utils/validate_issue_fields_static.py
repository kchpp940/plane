# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

import ast
import json
import os
import re
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


class IssueFieldCategory(Enum):
    ATTRIBUTE = "attribute"
    RELATION = "relation"
    MANY_TO_MANY = "many_to_many"
    DATE = "date"


class IssueFieldCardinality(Enum):
    SINGLE = "single"
    MULTIPLE = "multiple"


@dataclass
class ValidationResult:
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    infos: List[str] = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0

    @property
    def has_warnings(self) -> bool:
        return len(self.warnings) > 0

    def add_error(self, msg: str):
        self.errors.append(f"ERROR: {msg}")

    def add_warning(self, msg: str):
        self.warnings.append(f"WARNING: {msg}")

    def add_info(self, msg: str):
        self.infos.append(f"INFO: {msg}")

    def print_summary(self):
        print("\n" + "=" * 80)
        print("Issue Field Contract Validation Summary (Static Analysis)")
        print("=" * 80)

        if self.errors:
            print(f"\nErrors ({len(self.errors)}):")
            for err in self.errors:
                print(f"  ❌ {err}")

        if self.warnings:
            print(f"\nWarnings ({len(self.warnings)}):")
            for warn in self.warnings:
                print(f"  ⚠️  {warn}")

        if self.infos:
            print(f"\nInfo ({len(self.infos)}):")
            for info in self.infos:
                print(f"  ℹ️  {info}")

        if not self.errors and not self.warnings:
            print("\n✅ All validations passed!")

        print("\n" + "=" * 80)


ISSUE_PRIORITY_CHOICES = [
    ("urgent", "Urgent"),
    ("high", "High"),
    ("medium", "Medium"),
    ("low", "Low"),
    ("none", "None"),
]

ISSUE_PRIORITY_VALUES = {choice[0] for choice in ISSUE_PRIORITY_CHOICES}

EXPECTED_FIELD_CONTRACTS: Dict[str, Dict[str, Any]] = {
    "priority": {
        "model_field": "priority",
        "model_category": "attribute",
        "serializer_read_field": "priority",
        "serializer_write_field": "priority",
        "frontend_type_field": "priority",
        "filter_params": ["priority", "priority__in"],
        "supports_bulk_update": True,
        "bulk_update_field": "priority",
        "display_property_key": "priority",
        "data_type": "str",
        "is_relation": False,
        "cardinality": "single",
    },
    "state": {
        "model_field": "state",
        "model_category": "relation",
        "serializer_read_field": "state_id",
        "serializer_write_field": "state_id",
        "frontend_type_field": "state_id",
        "filter_params": ["state_id", "state_id__in", "state_group", "state_group__in"],
        "supports_bulk_update": True,
        "bulk_update_field": "state_id",
        "display_property_key": "state",
        "data_type": "uuid",
        "is_relation": True,
        "relation_model": "State",
        "cardinality": "single",
    },
    "assignees": {
        "model_field": "assignees",
        "model_category": "many_to_many",
        "serializer_read_field": "assignee_ids",
        "serializer_write_field": "assignee_ids",
        "frontend_type_field": "assignee_ids",
        "filter_params": ["assignee_id", "assignee_id__in"],
        "supports_bulk_update": True,
        "bulk_update_field": "assignee_ids",
        "display_property_key": "assignee",
        "data_type": "uuid",
        "is_relation": True,
        "relation_model": "User",
        "cardinality": "multiple",
    },
    "labels": {
        "model_field": "labels",
        "model_category": "many_to_many",
        "serializer_read_field": "label_ids",
        "serializer_write_field": "label_ids",
        "frontend_type_field": "label_ids",
        "filter_params": ["label_id", "label_id__in"],
        "supports_bulk_update": True,
        "bulk_update_field": "label_ids",
        "display_property_key": "labels",
        "data_type": "uuid",
        "is_relation": True,
        "relation_model": "Label",
        "cardinality": "multiple",
    },
    "estimate": {
        "model_field": "estimate_point",
        "model_category": "relation",
        "serializer_read_field": "estimate_point",
        "serializer_write_field": "estimate_point",
        "frontend_type_field": "estimate_point",
        "filter_params": [],
        "supports_bulk_update": True,
        "bulk_update_field": "estimate_point",
        "display_property_key": "estimate",
        "data_type": "uuid",
        "is_relation": True,
        "relation_model": "EstimatePoint",
        "cardinality": "single",
    },
    "start_date": {
        "model_field": "start_date",
        "model_category": "date",
        "serializer_read_field": "start_date",
        "serializer_write_field": "start_date",
        "frontend_type_field": "start_date",
        "filter_params": ["start_date", "start_date__range", "start_date__exact"],
        "supports_bulk_update": False,
        "bulk_update_field": "start_date",
        "display_property_key": "start_date",
        "data_type": "date",
        "is_relation": False,
        "cardinality": "single",
    },
    "due_date": {
        "model_field": "target_date",
        "model_category": "date",
        "serializer_read_field": "target_date",
        "serializer_write_field": "target_date",
        "frontend_type_field": "target_date",
        "filter_params": ["target_date", "target_date__range", "target_date__exact"],
        "supports_bulk_update": False,
        "bulk_update_field": "target_date",
        "display_property_key": "due_date",
        "data_type": "date",
        "is_relation": False,
        "cardinality": "single",
    },
}


class StaticCodeAnalyzer:
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.result = ValidationResult()

    def extract_priority_choices_from_model(self, model_content: str) -> Set[str]:
        found_values = set()

        simple_pattern = r'["\'](urgent|high|medium|low|none)["\']\s*,\s*["\'](Urgent|High|Medium|Low|None)["\']'
        for match in re.finditer(simple_pattern, model_content):
            found_values.add(match.group(1))

        if len(found_values) >= 5:
            return found_values

        alt_pattern = r'PRIORITY_CHOICES\s*=\s*\(([\s\S]+?)(?:,\s*\))'
        match = re.search(alt_pattern, model_content)
        if match:
            choices_str = match.group(1)
            value_pattern = r'["\'](urgent|high|medium|low|none)["\']'
            for v_match in re.finditer(value_pattern, choices_str):
                found_values.add(v_match.group(1))

        if not found_values:
            for value in ["urgent", "high", "medium", "low", "none"]:
                if f'"{value}"' in model_content or f"'{value}'" in model_content:
                    found_values.add(value)

        return found_values

    def extract_model_fields(self, model_content: str) -> Dict[str, str]:
        fields = {}

        field_pattern = r'^\s*(\w+)\s*=\s*models\.(ForeignKey|ManyToManyField|CharField|DateField|IntegerField)'
        for match in re.finditer(field_pattern, model_content, re.MULTILINE):
            field_name = match.group(1)
            field_type = match.group(2)

            if field_type == "ForeignKey":
                fields[field_name] = "relation"
            elif field_type == "ManyToManyField":
                fields[field_name] = "many_to_many"
            elif field_type == "CharField":
                fields[field_name] = "attribute"
            elif field_type == "DateField":
                fields[field_name] = "date"
            elif field_type == "IntegerField":
                fields[field_name] = "attribute"

        return fields

    def extract_serializer_fields(self, serializer_content: str) -> Dict[str, str]:
        fields = {}

        pattern = r'^\s*(\w+_ids?)\s*=\s*serializers\.'
        for match in re.finditer(pattern, serializer_content, re.MULTILINE):
            field_name = match.group(1)
            fields[field_name] = "serializer_field"

        return fields

    def extract_filter_params(self, filterset_content: str) -> Set[str]:
        params = set()

        class_pattern = r'class\s+IssueFilterSet'
        if not re.search(class_pattern, filterset_content):
            return params

        fields_pattern = r'fields\s*=\s*\{([^}]+)\}'
        match = re.search(fields_pattern, filterset_content, re.DOTALL)
        if match:
            fields_str = match.group(1)
            field_pattern = r'["\']([^"\']+)["\']\s*:'
            for field_match in re.finditer(field_pattern, fields_str):
                params.add(field_match.group(1))

        param_pattern = r'["\'](\w+_id|priority|state_group)["\']'
        for match in re.finditer(param_pattern, filterset_content):
            params.add(match.group(1))

        return params

    def extract_display_properties(self, content: str) -> Set[str]:
        props = set()

        default_pattern = r'def\s+get_default_display_properties.*?return\s*\{([^}]+)\}'
        match = re.search(default_pattern, content, re.DOTALL)
        if match:
            props_str = match.group(1)
            key_pattern = r'["\']([^"\']+)["\']\s*:'
            for key_match in re.finditer(key_pattern, props_str):
                props.add(key_match.group(1))

        return props

    def validate_priority_choices(self):
        self.result.add_info("Validating priority choices...")

        model_path = self.project_root / "apps" / "api" / "plane" / "db" / "models" / "issue.py"
        if not model_path.exists():
            self.result.add_warning(f"Could not find model file: {model_path}")
            return

        model_content = model_path.read_text()
        model_choices = self.extract_priority_choices_from_model(model_content)

        self.result.add_info(f"Model priority choices: {sorted(model_choices)}")
        self.result.add_info(f"Contract priority choices: {sorted(ISSUE_PRIORITY_VALUES)}")

        if model_choices != ISSUE_PRIORITY_VALUES:
            model_only = model_choices - ISSUE_PRIORITY_VALUES
            contract_only = ISSUE_PRIORITY_VALUES - model_choices

            if model_only:
                self.result.add_error(
                    f"Model has priority values not in contract: {model_only}"
                )
            if contract_only:
                self.result.add_error(
                    f"Contract has priority values not in model: {contract_only}"
                )
        else:
            self.result.add_info("Priority choices consistent between model and contract")

    def validate_model_fields(self):
        self.result.add_info("Validating model fields...")

        model_path = self.project_root / "apps" / "api" / "plane" / "db" / "models" / "issue.py"
        if not model_path.exists():
            self.result.add_warning(f"Could not find model file: {model_path}")
            return

        model_content = model_path.read_text()
        model_fields = self.extract_model_fields(model_content)

        for key, expected in EXPECTED_FIELD_CONTRACTS.items():
            model_field = expected["model_field"]
            expected_category = expected["model_category"]

            if model_field not in model_fields:
                self.result.add_warning(
                    f"Field '{key}': model_field '{model_field}' not found in extracted model fields"
                )
            else:
                actual_category = model_fields[model_field]
                if actual_category != expected_category and expected_category != "attribute":
                    if expected_category == "relation" and actual_category != "relation":
                        self.result.add_warning(
                            f"Field '{key}': expected category '{expected_category}', got '{actual_category}'"
                        )
                    elif expected_category == "many_to_many" and actual_category != "many_to_many":
                        self.result.add_warning(
                            f"Field '{key}': expected category '{expected_category}', got '{actual_category}'"
                        )
                    elif expected_category == "date" and actual_category != "date":
                        self.result.add_warning(
                            f"Field '{key}': expected category '{expected_category}', got '{actual_category}'"
                        )
                else:
                    self.result.add_info(
                        f"Field '{key}': model_field '{model_field}' found with category '{actual_category}'"
                    )

    def validate_serializer_fields(self):
        self.result.add_info("Validating serializer fields...")

        serializer_path = self.project_root / "apps" / "api" / "plane" / "app" / "serializers" / "issue.py"
        if not serializer_path.exists():
            self.result.add_warning(f"Could not find serializer file: {serializer_path}")
            return

        serializer_content = serializer_path.read_text()
        serializer_fields = self.extract_serializer_fields(serializer_content)

        for key, expected in EXPECTED_FIELD_CONTRACTS.items():
            serializer_field = expected["serializer_read_field"]

            if serializer_field in serializer_fields:
                self.result.add_info(
                    f"Field '{key}': serializer field '{serializer_field}' found"
                )
            else:
                if serializer_field == "priority":
                    self.result.add_info(
                        f"Field '{key}': serializer field 'priority' may be inherited from model"
                    )
                elif serializer_field == "estimate_point":
                    self.result.add_info(
                        f"Field '{key}': serializer field 'estimate_point' may be inherited from model"
                    )
                elif serializer_field == "start_date" or serializer_field == "target_date":
                    self.result.add_info(
                        f"Field '{key}': serializer field '{serializer_field}' may be inherited from model"
                    )
                else:
                    self.result.add_warning(
                        f"Field '{key}': serializer field '{serializer_field}' not explicitly declared"
                    )

    def validate_contract_definition(self):
        self.result.add_info("Validating contract definition file...")

        contract_path = self.project_root / "apps" / "api" / "plane" / "utils" / "issue_field_contract.py"
        if not contract_path.exists():
            self.result.add_error(f"Contract file not found: {contract_path}")
            return

        contract_content = contract_content = contract_path.read_text()

        for key in EXPECTED_FIELD_CONTRACTS.keys():
            pattern = rf'{key.upper()}_FIELD\s*=\s*register_field'
            if re.search(pattern, contract_content):
                self.result.add_info(f"Field '{key}': contract definition found")
            else:
                self.result.add_error(f"Field '{key}': contract definition NOT found")

        total_pattern = r'PRIORITY_FIELD|STATE_FIELD|ASSIGNEES_FIELD|LABELS_FIELD|ESTIMATE_FIELD|START_DATE_FIELD|DUE_DATE_FIELD'
        matches = re.findall(total_pattern, contract_content)
        self.result.add_info(f"Total field contracts defined: {len(set(matches))}")

    def validate_frontend_contract(self):
        self.result.add_info("Validating frontend contract definition...")

        frontend_contract_path = self.project_root / "packages" / "constants" / "src" / "issue" / "field-contract.ts"
        if not frontend_contract_path.exists():
            self.result.add_warning(f"Frontend contract file not found: {frontend_contract_path}")
            return

        frontend_content = frontend_contract_path.read_text()

        for key in EXPECTED_FIELD_CONTRACTS.keys():
            if f'"{key}"' in frontend_content or f"'{key}'" in frontend_content:
                self.result.add_info(f"Field '{key}': frontend contract definition found")
            else:
                self.result.add_warning(f"Field '{key}': frontend contract definition may be missing")

        priority_pattern = r'ISSUE_PRIORITY_CHOICES\s*[:=]'
        if re.search(priority_pattern, frontend_content):
            self.result.add_info("Frontend ISSUE_PRIORITY_CHOICES defined")

        contracts_pattern = r'ISSUE_FIELD_CONTRACTS\s*[:=]'
        if re.search(contracts_pattern, frontend_content):
            self.result.add_info("Frontend ISSUE_FIELD_CONTRACTS defined")

    def validate_issue_filters_soft_delete(self):
        self.result.add_info("Validating issue_filters.py soft-delete conditions...")

        filters_path = self.project_root / "apps" / "api" / "plane" / "utils" / "issue_filters.py"
        if not filters_path.exists():
            self.result.add_warning(f"Could not find issue_filters.py: {filters_path}")
            return

        filters_content = filters_path.read_text()

        labels_pattern = r'FilterConfig\(\s*param_name\s*=\s*["\']labels["\']'
        labels_match = re.search(labels_pattern, filters_content)
        if labels_match:
            start_pos = labels_match.start()
            end_section = filters_content.find("FilterConfig(", start_pos + 1)
            if end_section == -1:
                end_section = min(start_pos + 500, len(filters_content))
            labels_section = filters_content[start_pos:end_section]

            if "label_issue__deleted_at__isnull" in labels_section and "True" in labels_section:
                self.result.add_info(
                    "labels filter: soft-delete condition 'label_issue__deleted_at__isnull': True FOUND"
                )
            else:
                self.result.add_error(
                    "labels filter: soft-delete condition 'label_issue__deleted_at__isnull': True MISSING"
                )
        else:
            self.result.add_warning("Could not find labels FilterConfig in issue_filters.py")

        assignees_pattern = r'FilterConfig\(\s*param_name\s*=\s*["\']assignees["\']'
        assignees_match = re.search(assignees_pattern, filters_content)
        if assignees_match:
            start_pos = assignees_match.start()
            end_section = filters_content.find("FilterConfig(", start_pos + 1)
            if end_section == -1:
                end_section = min(start_pos + 500, len(filters_content))
            assignees_section = filters_content[start_pos:end_section]

            if "issue_assignee__deleted_at__isnull" in assignees_section and "True" in assignees_section:
                self.result.add_info(
                    "assignees filter: soft-delete condition 'issue_assignee__deleted_at__isnull': True FOUND"
                )
            else:
                self.result.add_error(
                    "assignees filter: soft-delete condition 'issue_assignee__deleted_at__isnull': True MISSING"
                )
        else:
            self.result.add_warning("Could not find assignees FilterConfig in issue_filters.py")

    def run_all_validations(self) -> ValidationResult:
        self.result.add_info("=" * 80)
        self.result.add_info("Running Static Code Analysis Validations")
        self.result.add_info(f"Project root: {self.project_root}")
        self.result.add_info("=" * 80)

        self.validate_contract_definition()
        self.validate_priority_choices()
        self.validate_model_fields()
        self.validate_serializer_fields()
        self.validate_frontend_contract()
        self.validate_issue_filters_soft_delete()

        return self.result


def find_project_root() -> Path:
    current = Path(__file__).resolve()
    while current.parent != current:
        if (current / "package.json").exists() and (current / "pnpm-workspace.yaml").exists():
            return current
        if (current / "apps").exists() and (current / "packages").exists():
            return current
        current = current.parent
    return Path.cwd()


def main():
    args = sys.argv[1:]
    summary_only = "--summary" in args or "-s" in args

    project_root = find_project_root()

    if summary_only:
        summary = {
            "total_fields": len(EXPECTED_FIELD_CONTRACTS),
            "fields": [
                {
                    "key": k,
                    "model_field": v["model_field"],
                    "serializer_read": v["serializer_read_field"],
                    "serializer_write": v["serializer_write_field"],
                    "frontend_field": v["frontend_type_field"],
                    "filter_params": v["filter_params"],
                    "supports_bulk_update": v["supports_bulk_update"],
                    "bulk_update_field": v["bulk_update_field"],
                    "display_property": v["display_property_key"],
                    "category": v["model_category"],
                    "data_type": v["data_type"],
                    "is_relation": v["is_relation"],
                    "relation_model": v.get("relation_model"),
                    "cardinality": v["cardinality"],
                }
                for k, v in EXPECTED_FIELD_CONTRACTS.items()
            ],
            "bulk_update_fields": [
                v["bulk_update_field"]
                for v in EXPECTED_FIELD_CONTRACTS.values()
                if v["supports_bulk_update"]
            ],
            "filter_params": sorted(
                set(
                    p
                    for v in EXPECTED_FIELD_CONTRACTS.values()
                    for p in v["filter_params"]
                )
            ),
            "display_properties": [
                v["display_property_key"]
                for v in EXPECTED_FIELD_CONTRACTS.values()
                if v["display_property_key"]
            ],
            "priority_choices": ISSUE_PRIORITY_CHOICES,
        }
        print(json.dumps(summary, indent=2))
        sys.exit(0)

    analyzer = StaticCodeAnalyzer(project_root)
    result = analyzer.run_all_validations()
    result.print_summary()

    sys.exit(1 if result.has_errors else 0)


if __name__ == "__main__":
    main()
