# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

import re
import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Callable, Dict, List, Optional

from django.utils import timezone

# The date from pattern
pattern = re.compile(r"\d+_(weeks|months)$")


def filter_valid_uuids(uuid_list):
    valid_uuids = []
    for uuid_str in uuid_list:
        try:
            uuid_obj = uuid.UUID(uuid_str)
            valid_uuids.append(uuid_obj)
        except ValueError:
            pass
    return valid_uuids


def string_date_filter(issue_filter, duration, subsequent, term, date_filter, offset):
    now = timezone.now().date()
    if term == "months":
        if subsequent == "after":
            if offset == "fromnow":
                issue_filter[f"{date_filter}__gte"] = now + timedelta(days=duration * 30)
            else:
                issue_filter[f"{date_filter}__gte"] = now - timedelta(days=duration * 30)
        else:
            if offset == "fromnow":
                issue_filter[f"{date_filter}__lte"] = now + timedelta(days=duration * 30)
            else:
                issue_filter[f"{date_filter}__lte"] = now - timedelta(days=duration * 30)
    if term == "weeks":
        if subsequent == "after":
            if offset == "fromnow":
                issue_filter[f"{date_filter}__gte"] = now + timedelta(weeks=duration)
            else:
                issue_filter[f"{date_filter}__gte"] = now - timedelta(weeks=duration)
        else:
            if offset == "fromnow":
                issue_filter[f"{date_filter}__lte"] = now + timedelta(weeks=duration)
            else:
                issue_filter[f"{date_filter}__lte"] = now - timedelta(weeks=duration)


def date_filter(issue_filter, date_term, queries):
    for query in queries:
        date_query = query.split(";")
        if date_query:
            if len(date_query) >= 2:
                match = pattern.match(date_query[0])
                if match:
                    if len(date_query) == 3:
                        digit, term = date_query[0].split("_")
                        string_date_filter(
                            issue_filter=issue_filter,
                            duration=int(digit),
                            subsequent=date_query[1],
                            term=term,
                            date_filter=date_term,
                            offset=date_query[2],
                        )
                else:
                    if "after" in date_query:
                        issue_filter[f"{date_term}__gte"] = date_query[0]
                    else:
                        issue_filter[f"{date_term}__lte"] = date_query[0]
            else:
                issue_filter[f"{date_term}__contains"] = date_query[0]


@dataclass
class FilterConfig:
    param_name: str
    lookup_path: str
    is_uuid: bool = False
    supports_null: bool = False
    null_lookup: Optional[str] = None
    extra_filters: Optional[Dict[str, Any]] = None
    custom_handler: Optional[Callable] = None


def create_generic_filter(config: FilterConfig) -> Callable:
    def filter_func(params, issue_filter, method, prefix=""):
        if config.custom_handler:
            return config.custom_handler(params, issue_filter, method, prefix)

        lookup_key = f"{prefix}{config.lookup_path}"

        if method == "GET":
            raw_values = [item for item in params.get(config.param_name).split(",") if item != "null"]

            if config.supports_null and "None" in raw_values:
                null_key = config.null_lookup or f"{lookup_key}__isnull"
                issue_filter[f"{prefix}{null_key}"] = True

            if config.is_uuid:
                values = filter_valid_uuids(raw_values)
            else:
                values = raw_values

            if len(values) and "" not in values:
                issue_filter[f"{lookup_key}__in"] = values
        else:
            param_value = params.get(config.param_name, None)
            if param_value and len(param_value) and param_value != "null":
                issue_filter[f"{lookup_key}__in"] = param_value

        if config.extra_filters:
            for key, value in config.extra_filters.items():
                issue_filter[f"{prefix}{key}"] = value

        return issue_filter

    return filter_func


FILTER_CONFIGS: List[FilterConfig] = [
    FilterConfig(
        param_name="state",
        lookup_path="state",
        is_uuid=True,
    ),
    FilterConfig(
        param_name="state_group",
        lookup_path="state__group",
    ),
    FilterConfig(
        param_name="estimate_point",
        lookup_path="estimate_point",
        is_uuid=True,
    ),
    FilterConfig(
        param_name="priority",
        lookup_path="priority",
    ),
    FilterConfig(
        param_name="parent",
        lookup_path="parent",
        is_uuid=True,
        supports_null=True,
        null_lookup="parent__isnull",
    ),
    FilterConfig(
        param_name="labels",
        lookup_path="labels",
        is_uuid=True,
        supports_null=True,
        null_lookup="labels__isnull",
        extra_filters={"label_issue__deleted_at__isnull": True},
    ),
    FilterConfig(
        param_name="assignees",
        lookup_path="assignees",
        is_uuid=True,
        supports_null=True,
        null_lookup="assignees__isnull",
        extra_filters={"issue_assignee__deleted_at__isnull": True},
    ),
    FilterConfig(
        param_name="mentions",
        lookup_path="issue_mention__mention__id",
        is_uuid=True,
    ),
    FilterConfig(
        param_name="created_by",
        lookup_path="created_by",
        is_uuid=True,
        supports_null=True,
        null_lookup="created_by__isnull",
    ),
    FilterConfig(
        param_name="logged_by",
        lookup_path="logged_by",
        is_uuid=True,
        supports_null=True,
        null_lookup="logged_by__isnull",
    ),
    FilterConfig(
        param_name="project",
        lookup_path="project",
        is_uuid=True,
    ),
    FilterConfig(
        param_name="cycle",
        lookup_path="issue_cycle__cycle_id",
        is_uuid=True,
        supports_null=True,
        null_lookup="issue_cycle__cycle_id__isnull",
        extra_filters={"issue_cycle__deleted_at__isnull": True},
    ),
    FilterConfig(
        param_name="module",
        lookup_path="issue_module__module_id",
        is_uuid=True,
        supports_null=True,
        null_lookup="issue_module__module_id__isnull",
        extra_filters={"issue_module__deleted_at__isnull": True},
    ),
    FilterConfig(
        param_name="subscriber",
        lookup_path="issue_subscribers__subscriber_id",
        is_uuid=True,
        extra_filters={"issue_subscribers__deleted_at__isnull": True},
    ),
]


def _filter_name(params, issue_filter, method, prefix=""):
    if params.get("name", "") != "":
        issue_filter[f"{prefix}name__icontains"] = params.get("name")
    return issue_filter


def _filter_created_at(params, issue_filter, method, prefix=""):
    if method == "GET":
        created_ats = params.get("created_at").split(",")
        if len(created_ats) and "" not in created_ats:
            date_filter(
                issue_filter=issue_filter,
                date_term=f"{prefix}created_at__date",
                queries=created_ats,
            )
    else:
        if params.get("created_at", None) and len(params.get("created_at")):
            date_filter(
                issue_filter=issue_filter,
                date_term=f"{prefix}created_at__date",
                queries=params.get("created_at", []),
            )
    return issue_filter


def _filter_updated_at(params, issue_filter, method, prefix=""):
    if method == "GET":
        updated_ats = params.get("updated_at").split(",")
        if len(updated_ats) and "" not in updated_ats:
            date_filter(
                issue_filter=issue_filter,
                date_term=f"{prefix}created_at__date",
                queries=updated_ats,
            )
    else:
        if params.get("updated_at", None) and len(params.get("updated_at")):
            date_filter(
                issue_filter=issue_filter,
                date_term=f"{prefix}created_at__date",
                queries=params.get("updated_at", []),
            )
    return issue_filter


def _filter_start_date(params, issue_filter, method, prefix=""):
    if method == "GET":
        start_dates = params.get("start_date").split(",")
        if len(start_dates) and "" not in start_dates:
            date_filter(
                issue_filter=issue_filter,
                date_term=f"{prefix}start_date",
                queries=start_dates,
            )
    else:
        if params.get("start_date", None) and len(params.get("start_date")):
            issue_filter[f"{prefix}start_date"] = params.get("start_date")
    return issue_filter


def _filter_target_date(params, issue_filter, method, prefix=""):
    if method == "GET":
        target_dates = params.get("target_date").split(",")
        if len(target_dates) and "" not in target_dates:
            date_filter(
                issue_filter=issue_filter,
                date_term=f"{prefix}target_date",
                queries=target_dates,
            )
    else:
        if params.get("target_date", None) and len(params.get("target_date")):
            issue_filter[f"{prefix}target_date"] = params.get("target_date")
    return issue_filter


def _filter_completed_at(params, issue_filter, method, prefix=""):
    if method == "GET":
        completed_ats = params.get("completed_at").split(",")
        if len(completed_ats) and "" not in completed_ats:
            date_filter(
                issue_filter=issue_filter,
                date_term=f"{prefix}completed_at__date",
                queries=completed_ats,
            )
    else:
        if params.get("completed_at", None) and len(params.get("completed_at")):
            date_filter(
                issue_filter=issue_filter,
                date_term=f"{prefix}completed_at__date",
                queries=params.get("completed_at", []),
            )
    return issue_filter


def _filter_issue_state_type(params, issue_filter, method, prefix=""):
    type = params.get("type", "all")
    group = ["backlog", "unstarted", "started", "completed", "cancelled"]
    if type == "backlog":
        group = ["backlog"]
    if type == "active":
        group = ["unstarted", "started"]

    issue_filter[f"{prefix}state__group__in"] = group
    return issue_filter


def _filter_intake_status(params, issue_filter, method, prefix=""):
    if method == "GET":
        status = [item for item in params.get("intake_status").split(",") if item != "null"]
        if len(status) and "" not in status:
            issue_filter[f"{prefix}issue_intake__status__in"] = status
    else:
        if (
            params.get("intake_status", None)
            and len(params.get("intake_status"))
            and params.get("intake_status") != "null"
        ):
            issue_filter[f"{prefix}issue_intake__status__in"] = params.get("inbox_status")
    return issue_filter


def _filter_inbox_status(params, issue_filter, method, prefix=""):
    if method == "GET":
        status = [item for item in params.get("inbox_status").split(",") if item != "null"]
        if len(status) and "" not in status:
            issue_filter[f"{prefix}issue_intake__status__in"] = status
    else:
        if (
            params.get("inbox_status", None)
            and len(params.get("inbox_status"))
            and params.get("inbox_status") != "null"
        ):
            issue_filter[f"{prefix}issue_intake__status__in"] = params.get("inbox_status")
    return issue_filter


def _filter_sub_issue_toggle(params, issue_filter, method, prefix=""):
    if method == "GET":
        sub_issue = params.get("sub_issue", "false")
        if sub_issue == "false":
            issue_filter[f"{prefix}parent__isnull"] = True
    else:
        sub_issue = params.get("sub_issue", "false")
        if sub_issue == "false":
            issue_filter[f"{prefix}parent__isnull"] = True
    return issue_filter


def _filter_start_target_date_issues(params, issue_filter, method, prefix=""):
    start_target_date = params.get("start_target_date", "false")
    if start_target_date == "true":
        issue_filter[f"{prefix}target_date__isnull"] = False
        issue_filter[f"{prefix}start_date__isnull"] = False
    return issue_filter


ISSUE_FILTER_REGISTRY: Dict[str, Callable] = {}

for config in FILTER_CONFIGS:
    ISSUE_FILTER_REGISTRY[config.param_name] = create_generic_filter(config)

CUSTOM_FILTERS: Dict[str, Callable] = {
    "name": _filter_name,
    "created_at": _filter_created_at,
    "updated_at": _filter_updated_at,
    "start_date": _filter_start_date,
    "target_date": _filter_target_date,
    "completed_at": _filter_completed_at,
    "type": _filter_issue_state_type,
    "intake_status": _filter_intake_status,
    "inbox_status": _filter_inbox_status,
    "sub_issue": _filter_sub_issue_toggle,
    "start_target_date": _filter_start_target_date_issues,
}

ISSUE_FILTER_REGISTRY.update(CUSTOM_FILTERS)


def issue_filters(query_params, method, prefix=""):
    issue_filter = {}

    for key, func in ISSUE_FILTER_REGISTRY.items():
        if key in query_params:
            func(query_params, issue_filter, method, prefix)

    return issue_filter


filter_state = ISSUE_FILTER_REGISTRY["state"]
filter_state_group = ISSUE_FILTER_REGISTRY["state_group"]
filter_estimate_point = ISSUE_FILTER_REGISTRY["estimate_point"]
filter_priority = ISSUE_FILTER_REGISTRY["priority"]
filter_parent = ISSUE_FILTER_REGISTRY["parent"]
filter_labels = ISSUE_FILTER_REGISTRY["labels"]
filter_assignees = ISSUE_FILTER_REGISTRY["assignees"]
filter_mentions = ISSUE_FILTER_REGISTRY["mentions"]
filter_created_by = ISSUE_FILTER_REGISTRY["created_by"]
filter_logged_by = ISSUE_FILTER_REGISTRY["logged_by"]
filter_name = ISSUE_FILTER_REGISTRY["name"]
filter_created_at = ISSUE_FILTER_REGISTRY["created_at"]
filter_updated_at = ISSUE_FILTER_REGISTRY["updated_at"]
filter_start_date = ISSUE_FILTER_REGISTRY["start_date"]
filter_target_date = ISSUE_FILTER_REGISTRY["target_date"]
filter_completed_at = ISSUE_FILTER_REGISTRY["completed_at"]
filter_issue_state_type = ISSUE_FILTER_REGISTRY["type"]
filter_project = ISSUE_FILTER_REGISTRY["project"]
filter_cycle = ISSUE_FILTER_REGISTRY["cycle"]
filter_module = ISSUE_FILTER_REGISTRY["module"]
filter_intake_status = ISSUE_FILTER_REGISTRY["intake_status"]
filter_inbox_status = ISSUE_FILTER_REGISTRY["inbox_status"]
filter_sub_issue_toggle = ISSUE_FILTER_REGISTRY["sub_issue"]
filter_subscribed_issues = ISSUE_FILTER_REGISTRY["subscriber"]
filter_start_target_date_issues = ISSUE_FILTER_REGISTRY["start_target_date"]
