#!/usr/bin/env python3
"""
Static validation script for Issue Field Link Consistency in frontend code.
No dependencies on npm/pnpm/tsx - uses Python regex for static analysis.
"""

import re
import sys
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional, Any


@dataclass
class ValidationResult:
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    info: List[str] = field(default_factory=list)

    def add_error(self, msg: str):
        self.errors.append(msg)
        print(f"  \u274c ERROR: {msg}")

    def add_warning(self, msg: str):
        self.warnings.append(msg)
        print(f"  \u26a0\ufe0f  WARNING: {msg}")

    def add_info(self, msg: str):
        self.info.append(msg)
        print(f"  \u2139\ufe0f  INFO: {msg}")

    def has_errors(self) -> bool:
        return len(self.errors) > 0


FIELD_CONTRACTS_EXPECTED = {
    "priority": {
        "frontendTypeField": "priority",
        "filterParams": ["priority", "priority__in"],
        "supportsBulkUpdate": True,
        "bulkUpdateField": "priority",
        "displayPropertyKey": "priority",
    },
    "state": {
        "frontendTypeField": "state_id",
        "filterParams": ["state_id", "state_id__in", "state_group", "state_group__in"],
        "supportsBulkUpdate": True,
        "bulkUpdateField": "state_id",
        "displayPropertyKey": "state",
    },
    "assignees": {
        "frontendTypeField": "assignee_ids",
        "filterParams": ["assignee_id", "assignee_id__in"],
        "supportsBulkUpdate": True,
        "bulkUpdateField": "assignee_ids",
        "displayPropertyKey": "assignee",
    },
    "labels": {
        "frontendTypeField": "label_ids",
        "filterParams": ["label_id", "label_id__in"],
        "supportsBulkUpdate": True,
        "bulkUpdateField": "label_ids",
        "displayPropertyKey": "labels",
    },
    "estimate": {
        "frontendTypeField": "estimate_point",
        "filterParams": [],
        "supportsBulkUpdate": True,
        "bulkUpdateField": "estimate_point",
        "displayPropertyKey": "estimate",
    },
}

EXPECTED_BULK_UPDATE_FIELDS = [
    "state_id",
    "priority",
    "label_ids",
    "assignee_ids",
    "estimate_point",
]

EXPECTED_GROUP_BY_MAPPINGS = {
    "state": "state_id",
    "priority": "priority",
    "labels": "label_ids",
    "assignees": "assignee_ids",
}

EXPECTED_ORDERBY_MAPPINGS = {
    "priority": "priority",
    "state__name": "state_id",
    "-state__name": "state_id",
    "assignees__first_name": "assignee_ids",
    "-assignees__first_name": "assignee_ids",
    "labels__name": "label_ids",
    "-labels__name": "label_ids",
    "estimate_point__key": "estimate_point",
    "-estimate_point__key": "estimate_point",
}

EXPECTED_DISPLAY_PROPERTIES = [
    "state",
    "priority",
    "start_date",
    "due_date",
    "assignee",
    "labels",
    "estimate",
]


class FrontendStaticValidator:
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.result = ValidationResult()

    def read_file(self, relative_path: str) -> str:
        file_path = self.project_root / relative_path
        if not file_path.exists():
            self.result.add_error(f"File not found: {relative_path}")
            return ""
        try:
            return file_path.read_text(encoding="utf-8")
        except Exception as e:
            self.result.add_error(f"Failed to read {relative_path}: {e}")
            return ""

    def extract_field_contracts(self, content: str) -> Dict[str, Any]:
        contracts = {}

        for field_name in FIELD_CONTRACTS_EXPECTED.keys():
            pattern = rf'{field_name}:\s*\{{([^}}]+?)\}}'
            match = re.search(pattern, content, re.DOTALL)
            if match:
                field_content = match.group(1)

                frontend_type_pattern = r'frontendTypeField:\s*["\']([^"\']+)["\']'
                ft_match = re.search(frontend_type_pattern, field_content)
                frontend_type = ft_match.group(1) if ft_match else None

                bulk_update_pattern = r'supportsBulkUpdate:\s*(\w+)'
                bu_match = re.search(bulk_update_pattern, field_content)
                supports_bulk = bu_match.group(1).lower() == "true" if bu_match else None

                bulk_field_pattern = r'bulkUpdateField:\s*["\']([^"\']+)["\']'
                bf_match = re.search(bulk_field_pattern, field_content)
                bulk_field = bf_match.group(1) if bf_match else None

                display_pattern = r'displayPropertyKey:\s*["\']([^"\']+)["\']'
                dp_match = re.search(display_pattern, field_content)
                display_key = dp_match.group(1) if dp_match else None

                contracts[field_name] = {
                    "frontendTypeField": frontend_type,
                    "supportsBulkUpdate": supports_bulk,
                    "bulkUpdateField": bulk_field,
                    "displayPropertyKey": display_key,
                }

        return contracts

    def extract_bulk_update_properties(self, content: str) -> Set[str]:
        fields = set()

        pattern = r'type TBulkIssueProperties = Pick<\s*TIssue,\s*\|([^>]+)>'
        match = re.search(pattern, content, re.DOTALL)
        if match:
            fields_str = match.group(1)
            field_pattern = r'["\']?([\w_]+)["\']?'
            for fm in re.finditer(field_pattern, fields_str):
                field = fm.group(1).strip()
                if field and field != "|" and not field.startswith("//"):
                    fields.add(field)

        return fields

    def extract_group_by_key(self, content: str) -> Dict[str, str]:
        mappings = {}

        pattern = r'export const ISSUE_GROUP_BY_KEY:.*?=\s*\{([^}]+?)\}'
        match = re.search(pattern, content, re.DOTALL)
        if match:
            mapping_str = match.group(1)
            entry_pattern = r'["\']?([\w_\.]+)["\']?\s*:\s*["\']([\w_]+)["\']'
            for em in re.finditer(entry_pattern, mapping_str):
                mappings[em.group(1)] = em.group(2)

        return mappings

    def extract_orderby_key(self, content: str) -> Dict[str, str]:
        mappings = {}

        pattern = r'(?:export\s+)?(?:const|let)\s+ISSUE_ORDERBY_KEY:.*?=\s*\{([^}]+?)\}'
        match = re.search(pattern, content, re.DOTALL)
        if match:
            mapping_str = match.group(1)
            entry_pattern = r'["\']?([-\w_]+)["\']?\s*:\s*["\']([\w_]+)["\']'
            for em in re.finditer(entry_pattern, mapping_str):
                mappings[em.group(1)] = em.group(2)

        return mappings

    def extract_display_properties(self, content: str) -> Set[str]:
        properties = set()

        pattern = r'displayPropertyKey\s*=\s*["\']([^"\']+)["\']'
        for match in re.finditer(pattern, content):
            properties.add(match.group(1))

        hof_pattern = r'WithDisplayPropertiesHOC.*?displayPropertyKey\s*=\s*\{([^}]+)\}'
        for match in re.finditer(hof_pattern, content, re.DOTALL):
            inner = match.group(1)
            string_pattern = r'["\']([\w_]+)["\']'
            for sm in re.finditer(string_pattern, inner):
                properties.add(sm.group(1))

        return properties

    def check_optimistic_update_pattern(self, content: str) -> Dict[str, bool]:
        results = {
            "clone_before_update": False,
            "optimistic_update": False,
            "api_call": False,
            "rollback": False,
        }

        clone_pattern = r'issueBeforeUpdate\s*=\s*clone\([^)]*getIssueById'
        if re.search(clone_pattern, content):
            results["clone_before_update"] = True

        optimistic_pattern = r'updateIssue\s*\([^)]*issueId[^)]*,\s*data[^)]*\)'
        if re.search(optimistic_pattern, content):
            results["optimistic_update"] = True

        api_pattern = r'patchIssue\s*\([^)]*workspaceSlug[^)]*projectId[^)]*issueId[^)]*data[^)]*\)'
        if re.search(api_pattern, content) or re.search(r'issueService\.patchIssue', content):
            results["api_call"] = True

        rollback_pattern = r'updateIssue\s*\([^)]*issueId[^)]*,\s*issueBeforeUpdate[^)]*\)'
        if re.search(rollback_pattern, content):
            results["rollback"] = True

        return results

    def validate(self):
        print("=" * 80)
        print("Issue Field Link Consistency Validation (Frontend Static Analysis)")
        print("=" * 80)

        print("\n" + "-" * 60)
        print("1. Validating field-contract.ts (Field Contracts Definition)")
        print("-" * 60)

        field_contract_content = self.read_file("packages/constants/src/issue/field-contract.ts")
        if field_contract_content:
            contracts = self.extract_field_contracts(field_contract_content)

            for field_name, expected in FIELD_CONTRACTS_EXPECTED.items():
                if field_name not in contracts:
                    self.result.add_warning(f"Field contract '{field_name}' not found in parsed data")
                    continue

                actual = contracts[field_name]
                self.result.add_info(f"Field '{field_name}': contract definition found")

                if actual.get("frontendTypeField") != expected["frontendTypeField"]:
                    self.result.add_error(
                        f"Field '{field_name}': frontendTypeField mismatch. "
                        f"Expected: {expected['frontendTypeField']}, "
                        f"Actual: {actual.get('frontendTypeField')}"
                    )

                if actual.get("supportsBulkUpdate") != expected["supportsBulkUpdate"]:
                    self.result.add_error(
                        f"Field '{field_name}': supportsBulkUpdate mismatch. "
                        f"Expected: {expected['supportsBulkUpdate']}, "
                        f"Actual: {actual.get('supportsBulkUpdate')}"
                    )

                if actual.get("bulkUpdateField") != expected["bulkUpdateField"]:
                    self.result.add_error(
                        f"Field '{field_name}': bulkUpdateField mismatch. "
                        f"Expected: {expected['bulkUpdateField']}, "
                        f"Actual: {actual.get('bulkUpdateField')}"
                    )

            priority_pattern = r'ISSUE_PRIORITY_CHOICES.*?=\s*\[([^\]]+)\]'
            pr_match = re.search(priority_pattern, field_contract_content, re.DOTALL)
            if pr_match:
                priority_choices = pr_match.group(1)
                for value in ["urgent", "high", "medium", "low", "none"]:
                    if f'key: "{value}"' not in priority_choices and f"key: '{value}'" not in priority_choices:
                        self.result.add_warning(f"Priority value '{value}' not found in ISSUE_PRIORITY_CHOICES")
                self.result.add_info("ISSUE_PRIORITY_CHOICES defined")

        print("\n" + "-" * 60)
        print("2. Validating TBulkIssueProperties (issue.ts)")
        print("-" * 60)

        issue_type_content = self.read_file("packages/types/src/issues/issue.ts")
        if issue_type_content:
            bulk_fields = self.extract_bulk_update_properties(issue_type_content)
            self.result.add_info(f"TBulkIssueProperties fields found: {sorted(bulk_fields)}")

            for expected_field in EXPECTED_BULK_UPDATE_FIELDS:
                if expected_field not in bulk_fields:
                    self.result.add_error(
                        f"TBulkIssueProperties missing field: {expected_field}"
                    )

        print("\n" + "-" * 60)
        print("3. Validating ISSUE_GROUP_BY_KEY (base-issues.store.ts)")
        print("-" * 60)

        store_content = self.read_file("apps/web/core/store/issue/helpers/base-issues.store.ts")
        if store_content:
            group_by_map = self.extract_group_by_key(store_content)
            self.result.add_info(f"ISSUE_GROUP_BY_KEY mappings found: {len(group_by_map)} entries")
            self.result.add_info(f"Mappings: {group_by_map}")

            for key, expected_value in EXPECTED_GROUP_BY_MAPPINGS.items():
                if key not in group_by_map:
                    self.result.add_warning(f"ISSUE_GROUP_BY_KEY missing key: {key}")
                elif group_by_map[key] != expected_value:
                    self.result.add_error(
                        f"ISSUE_GROUP_BY_KEY['{key}'] mismatch. "
                        f"Expected: {expected_value}, Actual: {group_by_map[key]}"
                    )

        print("\n" + "-" * 60)
        print("4. Validating ISSUE_ORDERBY_KEY (base-issues.store.ts)")
        print("-" * 60)

        if store_content:
            orderby_map = self.extract_orderby_key(store_content)
            self.result.add_info(f"ISSUE_ORDERBY_KEY mappings found: {len(orderby_map)} entries")
            self.result.add_info(f"Relevant mappings: {orderby_map}")

            for key, expected_value in EXPECTED_ORDERBY_MAPPINGS.items():
                if key in orderby_map and orderby_map[key] != expected_value:
                    self.result.add_error(
                        f"ISSUE_ORDERBY_KEY['{key}'] mismatch. "
                        f"Expected: {expected_value}, Actual: {orderby_map[key]}"
                    )

        print("\n" + "-" * 60)
        print("5. Validating all-properties.tsx (Display Properties)")
        print("-" * 60)

        all_properties_content = self.read_file(
            "apps/web/core/components/issues/issue-layouts/properties/all-properties.tsx"
        )
        if all_properties_content:
            display_props = self.extract_display_properties(all_properties_content)
            self.result.add_info(f"DisplayPropertyKey usages found: {sorted(display_props)}")

            for expected_prop in EXPECTED_DISPLAY_PROPERTIES:
                if expected_prop not in display_props:
                    self.result.add_warning(
                        f"Display property '{expected_prop}' not found in all-properties.tsx"
                    )

        print("\n" + "-" * 60)
        print("6. Validating optimistic update/rollback pattern (issueUpdate)")
        print("-" * 60)

        if store_content:
            opt_patterns = self.check_optimistic_update_pattern(store_content)

            all_passed = all(opt_patterns.values())
            if all_passed:
                self.result.add_info("Optimistic update/rollback pattern fully verified in issueUpdate")
            else:
                missing = [k for k, v in opt_patterns.items() if not v]
                if missing:
                    self.result.add_warning(
                        f"Optimistic update pattern missing: {missing}"
                    )

            self.result.add_info(f"  - clone_before_update: {'PRESENT' if opt_patterns['clone_before_update'] else 'MISSING'}")
            self.result.add_info(f"  - optimistic_update: {'PRESENT' if opt_patterns['optimistic_update'] else 'MISSING'}")
            self.result.add_info(f"  - api_call: {'PRESENT' if opt_patterns['api_call'] else 'MISSING'}")
            self.result.add_info(f"  - rollback: {'PRESENT' if opt_patterns['rollback'] else 'MISSING'}")

        print("\n" + "-" * 60)
        print("7. Validating issue.service.ts (API layer)")
        print("-" * 60)

        service_content = self.read_file("apps/web/core/services/issue/issue.service.ts")
        if service_content:
            bulk_ops_pattern = r'bulkOperations.*?post.*?bulk-operation-issues'
            if re.search(bulk_ops_pattern, service_content, re.DOTALL):
                self.result.add_info("bulkOperations API call found")

            patch_pattern = r'patchIssue|async patch.*?issue'
            if re.search(patch_pattern, service_content, re.IGNORECASE):
                self.result.add_info("patchIssue API method found")

        print("\n" + "=" * 80)
        print("Validation Summary")
        print("=" * 80)

        if self.result.has_errors():
            print(f"\nErrors ({len(self.result.errors)}):")
            for err in self.result.errors:
                print(f"  \u274c {err}")
            print("\n\U0001f534 Validation FAILED")
            return False
        else:
            print(f"\n\u2705 All critical validations passed!")
            print(f"   - Info messages: {len(self.result.info)}")
            print(f"   - Warnings (non-critical): {len(self.result.warnings)}")
            return True


def find_project_root() -> Path:
    current = Path(__file__).resolve()
    for _ in range(15):
        if (current / "pnpm-workspace.yaml").exists():
            return current
        if (current / "apps").is_dir() and (current / "packages").is_dir():
            return current
        current = current.parent

    cwd = Path.cwd()
    for _ in range(10):
        if (cwd / "pnpm-workspace.yaml").exists():
            return cwd
        if (cwd / "apps").is_dir() and (cwd / "packages").is_dir():
            return cwd
        cwd = cwd.parent

    raise RuntimeError("Could not find project root (looking for pnpm-workspace.yaml or apps/ + packages/ dirs)")


def main():
    project_root = find_project_root()
    print(f"Project root: {project_root}")

    validator = FrontendStaticValidator(project_root)
    success = validator.validate()

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
