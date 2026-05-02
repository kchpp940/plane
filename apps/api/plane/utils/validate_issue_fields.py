# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

import json
import os
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import django

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "plane.settings.test")
django.setup()

from plane.utils.issue_field_contract import (
    ISSUE_FIELD_CONTRACTS,
    ISSUE_PRIORITY_CHOICES,
    ISSUE_PRIORITY_VALUES,
    IssueFieldContract,
    get_bulk_update_fields,
    get_display_property_keys,
    get_filter_params,
    get_issue_field_contract_summary,
)


class ValidationResult:
    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.infos: List[str] = []

    def add_error(self, msg: str):
        self.errors.append(f"ERROR: {msg}")

    def add_warning(self, msg: str):
        self.warnings.append(f"WARNING: {msg}")

    def add_info(self, msg: str):
        self.infos.append(f"INFO: {msg}")

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0

    @property
    def has_warnings(self) -> bool:
        return len(self.warnings) > 0

    def print_summary(self):
        print("\n" + "=" * 80)
        print("Issue Field Contract Validation Summary")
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


class IssueFieldContractValidator:
    def __init__(self):
        self.result = ValidationResult()
        self._loaded_model: Optional[Any] = None
        self._loaded_serializer: Optional[Any] = None
        self._loaded_filterset: Optional[Any] = None

    def _load_issue_model(self) -> Any:
        if self._loaded_model is None:
            from plane.db.models import Issue

            self._loaded_model = Issue
        return self._loaded_model

    def _load_serializer(self) -> Any:
        if self._loaded_serializer is None:
            from plane.app.serializers import IssueCreateSerializer, IssueSerializer

            self._loaded_serializer = {
                "read": IssueSerializer,
                "write": IssueCreateSerializer,
            }
        return self._loaded_serializer

    def _load_filterset(self) -> Any:
        if self._loaded_filterset is None:
            from plane.utils.filters.filterset import IssueFilterSet

            self._loaded_filterset = IssueFilterSet
        return self._loaded_filterset

    def validate_priority_choices_consistency(self):
        self.result.add_info("Validating priority choices consistency...")

        issue_model = self._load_issue_model()
        model_priority_choices = dict(issue_model.PRIORITY_CHOICES)
        model_priority_values = set(model_priority_choices.keys())

        contract_priority_values = ISSUE_PRIORITY_VALUES

        if model_priority_values != contract_priority_values:
            model_only = model_priority_values - contract_priority_values
            contract_only = contract_priority_values - model_priority_values
            if model_only:
                self.result.add_error(
                    f"Model has priority values not in contract: {model_only}"
                )
            if contract_only:
                self.result.add_error(
                    f"Contract has priority values not in model: {contract_only}"
                )
        else:
            self.result.add_info(
                f"Priority choices consistent: {sorted(model_priority_values)}"
            )

    def validate_model_fields(self):
        self.result.add_info("Validating model field definitions...")

        issue_model = self._load_issue_model()
        model_fields = {f.name for f in issue_model._meta.get_fields()}

        for key, contract in ISSUE_FIELD_CONTRACTS.items():
            if contract.model_field not in model_fields:
                self.result.add_error(
                    f"Field '{key}': model_field '{contract.model_field}' not found in Issue model"
                )
            else:
                self.result.add_info(
                    f"Field '{key}': model_field '{contract.model_field}' exists"
                )

    def validate_serializer_fields(self):
        self.result.add_info("Validating serializer field consistency...")

        serializers = self._load_serializer()
        read_serializer = serializers["read"]
        write_serializer = serializers["write"]

        read_fields = set()
        if hasattr(read_serializer, "_declared_fields"):
            read_fields = set(read_serializer._declared_fields.keys())
        if hasattr(read_serializer, "Meta") and hasattr(read_serializer.Meta, "fields"):
            meta_fields = read_serializer.Meta.fields
            if meta_fields == "__all__":
                pass
            else:
                read_fields.update(set(meta_fields))

        write_fields = set()
        if hasattr(write_serializer, "_declared_fields"):
            write_fields = set(write_serializer._declared_fields.keys())

        for key, contract in ISSUE_FIELD_CONTRACTS.items():
            if contract.serializer_read_field:
                read_has_field = (
                    contract.serializer_read_field in read_fields
                    or contract.serializer_read_field in write_fields
                )
                if not read_has_field:
                    self.result.add_warning(
                        f"Field '{key}': serializer_read_field '{contract.serializer_read_field}' not found in declared serializer fields"
                    )
                else:
                    self.result.add_info(
                        f"Field '{key}': serializer_read_field '{contract.serializer_read_field}' found"
                    )

            if contract.serializer_write_field and contract.serializer_write_field != contract.serializer_read_field:
                if contract.serializer_write_field not in write_fields:
                    self.result.add_warning(
                        f"Field '{key}': serializer_write_field '{contract.serializer_write_field}' not found in write serializer declared fields"
                    )
                else:
                    self.result.add_info(
                        f"Field '{key}': serializer_write_field '{contract.serializer_write_field}' found"
                    )

    def validate_filter_params(self):
        self.result.add_info("Validating filter parameter consistency...")

        filterset = self._load_filterset()
        filterset_filters = set()

        if hasattr(filterset, "get_filters"):
            try:
                declared_filters = filterset.get_filters()
                filterset_filters = set(declared_filters.keys())
            except Exception:
                pass

        if hasattr(filterset, "Meta") and hasattr(filterset.Meta, "fields"):
            meta_fields = filterset.Meta.fields
            if isinstance(meta_fields, dict):
                for field, lookups in meta_fields.items():
                    filterset_filters.add(field)
                    for lookup in lookups:
                        filterset_filters.add(f"{field}__{lookup}")

        contract_filter_params = get_filter_params()

        for param in sorted(contract_filter_params):
            if param in filterset_filters:
                self.result.add_info(f"Filter param '{param}' found in IssueFilterSet")
            else:
                self.result.add_warning(
                    f"Filter param '{param}' defined in contract but not found in IssueFilterSet declared filters"
                )

    def validate_bulk_update_fields(self):
        self.result.add_info("Validating bulk update fields...")

        bulk_fields = get_bulk_update_fields()
        self.result.add_info(f"Contract bulk update fields: {bulk_fields}")

        for key, contract in ISSUE_FIELD_CONTRACTS.items():
            if contract.supports_bulk_update:
                self.result.add_info(
                    f"Field '{key}' supports bulk update via: {contract.bulk_update_field}"
                )

    def validate_display_properties(self):
        self.result.add_info("Validating display properties...")

        display_props = get_display_property_keys()
        self.result.add_info(f"Contract display properties: {display_props}")

    def validate_field_naming_consistency(self):
        self.result.add_info("Validating field naming consistency across layers...")

        naming_issues = []

        for key, contract in ISSUE_FIELD_CONTRACTS.items():
            model_field = contract.model_field
            serializer_read = contract.serializer_read_field
            frontend_field = contract.frontend_type_field

            if contract.is_relation:
                expected_serializer_suffix = "_id"
                if contract.cardinality.value == "multiple":
                    expected_serializer_suffix = "_ids"

                if not serializer_read.endswith(expected_serializer_suffix):
                    naming_issues.append(
                        f"Field '{key}': relation field serializer_read '{serializer_read}' should end with '{expected_serializer_suffix}'"
                    )

                if frontend_field and not frontend_field.endswith(expected_serializer_suffix):
                    naming_issues.append(
                        f"Field '{key}': relation field frontend_type_field '{frontend_field}' should end with '{expected_serializer_suffix}'"
                    )

            if serializer_read and frontend_field and serializer_read != frontend_field:
                self.result.add_warning(
                    f"Field '{key}': serializer_read '{serializer_read}' differs from frontend_type_field '{frontend_field}'"
                )

        for issue in naming_issues:
            self.result.add_warning(issue)

    def generate_contract_export(self, output_format: str = "json") -> str:
        summary = get_issue_field_contract_summary()

        if output_format == "json":
            return json.dumps(summary, indent=2, default=str)
        elif output_format == "python":
            lines = [
                "# Auto-generated Issue Field Contract Constants",
                "# This file is generated from the source of truth in issue_field_contract.py",
                "",
            ]

            lines.append(f"ISSUE_FIELD_COUNT = {summary['total_fields']}")
            lines.append("")

            lines.append("# Priority choices")
            lines.append(f"ISSUE_PRIORITY_CHOICES = {summary['priority_choices']}")
            lines.append("")

            lines.append("# Bulk update fields")
            lines.append(f"ISSUE_BULK_UPDATE_FIELDS = {summary['bulk_update_fields']}")
            lines.append("")

            lines.append("# Filter parameters")
            lines.append(f"ISSUE_FILTER_PARAMS = {summary['filter_params']}")
            lines.append("")

            lines.append("# Display properties")
            lines.append(f"ISSUE_DISPLAY_PROPERTIES = {summary['display_properties']}")
            lines.append("")

            lines.append("# Field contracts by key")
            lines.append("ISSUE_FIELD_CONTRACTS = {")
            for field in summary["fields"]:
                key = field["key"]
                lines.append(f'    "{key}": {{')
                lines.append(f'        "model_field": "{field["model_field"]}",')
                lines.append(f'        "serializer_read": "{field["serializer_read"]}",')
                lines.append(f'        "serializer_write": "{field["serializer_write"]}",')
                lines.append(f'        "frontend_field": "{field["frontend_field"]}",')
                lines.append(f'        "filter_params": {field["filter_params"]},')
                lines.append(f'        "supports_bulk_update": {field["supports_bulk_update"]},')
                lines.append(f'        "bulk_update_field": "{field["bulk_update_field"]}",')
                lines.append(f'        "display_property": "{field["display_property"]}",')
                lines.append(f'        "category": "{field["category"]}",')
                lines.append(f'        "data_type": "{field["data_type"]}",')
                lines.append(f'        "is_relation": {field["is_relation"]},')
                lines.append(f'        "relation_model": "{field["relation_model"]}",')
                lines.append(f'        "cardinality": "{field["cardinality"]}",')
                lines.append("    },")
            lines.append("}")

            return "\n".join(lines)
        else:
            raise ValueError(f"Unknown output format: {output_format}")

    def run_all_validations(self) -> ValidationResult:
        self.result.add_info("=" * 80)
        self.result.add_info("Running Issue Field Contract Validations")
        self.result.add_info(f"Total fields defined in contract: {len(ISSUE_FIELD_CONTRACTS)}")
        self.result.add_info("=" * 80)

        self.validate_priority_choices_consistency()
        self.validate_model_fields()
        self.validate_serializer_fields()
        self.validate_filter_params()
        self.validate_bulk_update_fields()
        self.validate_display_properties()
        self.validate_field_naming_consistency()

        return self.result


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Validate Issue Field Contract consistency across the codebase"
    )
    parser.add_argument(
        "--export",
        choices=["json", "python"],
        help="Export contract to specified format instead of validating",
    )
    parser.add_argument(
        "--output",
        "-o",
        help="Output file path for export",
    )
    parser.add_argument(
        "--summary",
        "-s",
        action="store_true",
        help="Print summary without running full Django-based validations",
    )

    args = parser.parse_args()

    if args.summary:
        print("Issue Field Contract Summary:")
        print(json.dumps(get_issue_field_contract_summary(), indent=2, default=str))
        return 0

    validator = IssueFieldContractValidator()

    if args.export:
        export_content = validator.generate_contract_export(args.export)
        if args.output:
            with open(args.output, "w") as f:
                f.write(export_content)
            print(f"Contract exported to: {args.output}")
        else:
            print(export_content)
        return 0

    result = validator.run_all_validations()
    result.print_summary()

    return 1 if result.has_errors else 0


if __name__ == "__main__":
    sys.exit(main())
