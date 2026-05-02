# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


class IssueFieldCategory(Enum):
    ATTRIBUTE = "attribute"
    RELATION = "relation"
    MANY_TO_MANY = "many_to_many"
    DATE = "date"


class IssueFieldCardinality(Enum):
    SINGLE = "single"
    MULTIPLE = "multiple"


@dataclass
class IssueFieldContract:
    field_key: str

    model_field: str
    model_category: IssueFieldCategory

    serializer_read_field: str
    serializer_write_field: Optional[str] = None

    frontend_type_field: str = ""

    filter_params: List[str] = field(default_factory=list)

    supports_bulk_update: bool = False
    bulk_update_field: Optional[str] = None

    display_property_key: Optional[str] = None

    data_type: str = "str"
    is_nullable: bool = True
    default_value: Any = None

    choices: Optional[List[Tuple[str, str]]] = None
    choices_values: Optional[Set[str]] = None

    is_relation: bool = False
    relation_model: Optional[str] = None
    cardinality: IssueFieldCardinality = IssueFieldCardinality.SINGLE

    validation_hook: Optional[Callable[[Any], bool]] = None
    transform_hook: Optional[Callable[[Any], Any]] = None

    def __post_init__(self):
        if self.serializer_write_field is None:
            self.serializer_write_field = self.serializer_read_field
        if self.bulk_update_field is None:
            self.bulk_update_field = self.frontend_type_field or self.serializer_read_field
        if self.choices and not self.choices_values:
            self.choices_values = {choice[0] for choice in self.choices}
        if self.model_category in [IssueFieldCategory.RELATION, IssueFieldCategory.MANY_TO_MANY]:
            self.is_relation = True


ISSUE_PRIORITY_CHOICES = [
    ("urgent", "Urgent"),
    ("high", "High"),
    ("medium", "Medium"),
    ("low", "Low"),
    ("none", "None"),
]

ISSUE_PRIORITY_VALUES = {choice[0] for choice in ISSUE_PRIORITY_CHOICES}

ISSUE_FIELD_CONTRACTS: Dict[str, IssueFieldContract] = {}


def register_field(contract: IssueFieldContract) -> IssueFieldContract:
    ISSUE_FIELD_CONTRACTS[contract.field_key] = contract
    return contract


PRIORITY_FIELD = register_field(
    IssueFieldContract(
        field_key="priority",
        model_field="priority",
        model_category=IssueFieldCategory.ATTRIBUTE,
        serializer_read_field="priority",
        frontend_type_field="priority",
        filter_params=["priority", "priority__in"],
        supports_bulk_update=True,
        display_property_key="priority",
        data_type="str",
        is_nullable=True,
        default_value="none",
        choices=ISSUE_PRIORITY_CHOICES,
        choices_values=ISSUE_PRIORITY_VALUES,
    )
)

STATE_FIELD = register_field(
    IssueFieldContract(
        field_key="state",
        model_field="state",
        model_category=IssueFieldCategory.RELATION,
        serializer_read_field="state_id",
        serializer_write_field="state_id",
        frontend_type_field="state_id",
        filter_params=["state_id", "state_id__in", "state_group", "state_group__in"],
        supports_bulk_update=True,
        display_property_key="state",
        data_type="uuid",
        is_nullable=True,
        is_relation=True,
        relation_model="State",
        cardinality=IssueFieldCardinality.SINGLE,
    )
)

ASSIGNEES_FIELD = register_field(
    IssueFieldContract(
        field_key="assignees",
        model_field="assignees",
        model_category=IssueFieldCategory.MANY_TO_MANY,
        serializer_read_field="assignee_ids",
        serializer_write_field="assignee_ids",
        frontend_type_field="assignee_ids",
        filter_params=["assignee_id", "assignee_id__in"],
        supports_bulk_update=True,
        display_property_key="assignee",
        data_type="uuid",
        is_nullable=False,
        is_relation=True,
        relation_model="User",
        cardinality=IssueFieldCardinality.MULTIPLE,
    )
)

LABELS_FIELD = register_field(
    IssueFieldContract(
        field_key="labels",
        model_field="labels",
        model_category=IssueFieldCategory.MANY_TO_MANY,
        serializer_read_field="label_ids",
        serializer_write_field="label_ids",
        frontend_type_field="label_ids",
        filter_params=["label_id", "label_id__in"],
        supports_bulk_update=True,
        display_property_key="labels",
        data_type="uuid",
        is_nullable=False,
        is_relation=True,
        relation_model="Label",
        cardinality=IssueFieldCardinality.MULTIPLE,
    )
)

ESTIMATE_FIELD = register_field(
    IssueFieldContract(
        field_key="estimate",
        model_field="estimate_point",
        model_category=IssueFieldCategory.RELATION,
        serializer_read_field="estimate_point",
        frontend_type_field="estimate_point",
        filter_params=[],
        supports_bulk_update=True,
        display_property_key="estimate",
        data_type="uuid",
        is_nullable=True,
        is_relation=True,
        relation_model="EstimatePoint",
        cardinality=IssueFieldCardinality.SINGLE,
    )
)

START_DATE_FIELD = register_field(
    IssueFieldContract(
        field_key="start_date",
        model_field="start_date",
        model_category=IssueFieldCategory.DATE,
        serializer_read_field="start_date",
        frontend_type_field="start_date",
        filter_params=["start_date", "start_date__range", "start_date__exact"],
        supports_bulk_update=False,
        display_property_key="start_date",
        data_type="date",
        is_nullable=True,
    )
)

DUE_DATE_FIELD = register_field(
    IssueFieldContract(
        field_key="due_date",
        model_field="target_date",
        model_category=IssueFieldCategory.DATE,
        serializer_read_field="target_date",
        frontend_type_field="target_date",
        filter_params=["target_date", "target_date__range", "target_date__exact"],
        supports_bulk_update=False,
        display_property_key="due_date",
        data_type="date",
        is_nullable=True,
    )
)


def get_field_contract(field_key: str) -> Optional[IssueFieldContract]:
    return ISSUE_FIELD_CONTRACTS.get(field_key)


def get_all_field_keys() -> List[str]:
    return list(ISSUE_FIELD_CONTRACTS.keys())


def get_bulk_update_fields() -> List[str]:
    return [
        contract.bulk_update_field or contract.frontend_type_field
        for contract in ISSUE_FIELD_CONTRACTS.values()
        if contract.supports_bulk_update
    ]


def get_filter_params() -> Set[str]:
    params = set()
    for contract in ISSUE_FIELD_CONTRACTS.values():
        params.update(contract.filter_params)
    return params


def get_display_property_keys() -> List[str]:
    return [
        contract.display_property_key
        for contract in ISSUE_FIELD_CONTRACTS.values()
        if contract.display_property_key
    ]


def validate_priority_value(value: Any) -> bool:
    if value is None:
        return True
    return value in ISSUE_PRIORITY_VALUES


def get_issue_field_contract_summary() -> Dict[str, Any]:
    return {
        "total_fields": len(ISSUE_FIELD_CONTRACTS),
        "fields": [
            {
                "key": k,
                "model_field": v.model_field,
                "serializer_read": v.serializer_read_field,
                "serializer_write": v.serializer_write_field,
                "frontend_field": v.frontend_type_field,
                "filter_params": v.filter_params,
                "supports_bulk_update": v.supports_bulk_update,
                "bulk_update_field": v.bulk_update_field,
                "display_property": v.display_property_key,
                "category": v.model_category.value,
                "data_type": v.data_type,
                "is_relation": v.is_relation,
                "relation_model": v.relation_model,
                "cardinality": v.cardinality.value,
            }
            for k, v in ISSUE_FIELD_CONTRACTS.items()
        ],
        "bulk_update_fields": get_bulk_update_fields(),
        "filter_params": sorted(get_filter_params()),
        "display_properties": get_display_property_keys(),
        "priority_choices": ISSUE_PRIORITY_CHOICES,
    }
