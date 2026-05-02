/**
 * Copyright (c) 2023-present Plane Software, Inc. and contributors
 * SPDX-License-Identifier: AGPL-3.0-only
 * See the LICENSE file for details.
 */

import type { TIssue, TIssuePriorities } from "@plane/types";

export type TIssuePropertyType = "scalar" | "array" | "foreign_key" | "many_to_many" | "enum" | "date";

export type TBulkUpdateBehavior = "replace" | "append";

export interface IIssuePropertyMetadata {
  key: string;
  displayKey: string;
  issueField: keyof TIssue;
  filterParam: string;
  serverGroupBy: string;
  type: TIssuePropertyType;
  isNullable: boolean;
  throughRelation?: string;
  bulkUpdateBehavior: TBulkUpdateBehavior;
  defaultValue?: unknown;
  isAlias?: boolean;
  aliasOf?: string;
}

export const ISSUE_CORE_PROPERTIES: Record<string, IIssuePropertyMetadata> = {
  priority: {
    key: "priority",
    displayKey: "priority",
    issueField: "priority",
    filterParam: "priority",
    serverGroupBy: "priority",
    type: "enum",
    isNullable: true,
    bulkUpdateBehavior: "replace",
    defaultValue: "none" as TIssuePriorities,
  },
  state: {
    key: "state",
    displayKey: "state",
    issueField: "state_id",
    filterParam: "state",
    serverGroupBy: "state_id",
    type: "foreign_key",
    isNullable: true,
    bulkUpdateBehavior: "replace",
  },
  "state_detail.group": {
    key: "state_detail.group",
    displayKey: "state_group",
    issueField: "state__group",
    filterParam: "state_group",
    serverGroupBy: "state__group",
    type: "foreign_key",
    isNullable: true,
    bulkUpdateBehavior: "replace",
  },
  assignees: {
    key: "assignees",
    displayKey: "assignee",
    issueField: "assignee_ids",
    filterParam: "assignees",
    serverGroupBy: "assignees__id",
    type: "many_to_many",
    isNullable: false,
    throughRelation: "issue_assignee",
    bulkUpdateBehavior: "replace",
    defaultValue: [] as string[],
  },
  labels: {
    key: "labels",
    displayKey: "labels",
    issueField: "label_ids",
    filterParam: "labels",
    serverGroupBy: "labels__id",
    type: "many_to_many",
    isNullable: false,
    throughRelation: "label_issue",
    bulkUpdateBehavior: "replace",
    defaultValue: [] as string[],
  },
  estimate_point: {
    key: "estimate_point",
    displayKey: "estimate",
    issueField: "estimate_point",
    filterParam: "estimate_point",
    serverGroupBy: "estimate_point__key",
    type: "foreign_key",
    isNullable: true,
    bulkUpdateBehavior: "replace",
  },
  project: {
    key: "project",
    displayKey: "project",
    issueField: "project_id",
    filterParam: "project",
    serverGroupBy: "project_id",
    type: "foreign_key",
    isNullable: true,
    bulkUpdateBehavior: "replace",
  },
  team_project: {
    key: "team_project",
    displayKey: "project",
    issueField: "project_id",
    filterParam: "project",
    serverGroupBy: "project_id",
    type: "foreign_key",
    isNullable: true,
    bulkUpdateBehavior: "replace",
    isAlias: true,
    aliasOf: "project",
  },
  created_by: {
    key: "created_by",
    displayKey: "created_by",
    issueField: "created_by",
    filterParam: "created_by",
    serverGroupBy: "created_by",
    type: "foreign_key",
    isNullable: false,
    bulkUpdateBehavior: "replace",
  },
  target_date: {
    key: "target_date",
    displayKey: "due_date",
    issueField: "target_date",
    filterParam: "target_date",
    serverGroupBy: "target_date",
    type: "date",
    isNullable: true,
    bulkUpdateBehavior: "replace",
  },
  start_date: {
    key: "start_date",
    displayKey: "start_date",
    issueField: "start_date",
    filterParam: "start_date",
    serverGroupBy: "start_date",
    type: "date",
    isNullable: true,
    bulkUpdateBehavior: "replace",
  },
  cycle: {
    key: "cycle",
    displayKey: "cycle",
    issueField: "cycle_id",
    filterParam: "cycle",
    serverGroupBy: "cycle_id",
    type: "foreign_key",
    isNullable: true,
    bulkUpdateBehavior: "replace",
  },
  module: {
    key: "module",
    displayKey: "modules",
    issueField: "module_ids",
    filterParam: "module",
    serverGroupBy: "issue_module__module_id",
    type: "many_to_many",
    isNullable: true,
    throughRelation: "issue_module",
    bulkUpdateBehavior: "append",
    defaultValue: [] as string[],
  },
  issue_type: {
    key: "issue_type",
    displayKey: "issue_type",
    issueField: "type_id",
    filterParam: "issue_type",
    serverGroupBy: "type_id",
    type: "foreign_key",
    isNullable: true,
    bulkUpdateBehavior: "replace",
  },
};

export const ISSUE_PROPERTY_TO_ISSUE_FIELD: Partial<Record<string, keyof TIssue>> = Object.fromEntries(
  Object.entries(ISSUE_CORE_PROPERTIES).map(([key, meta]) => [key, meta.issueField])
);

export const ISSUE_FILTER_TO_ISSUE_MAP: Partial<Record<string, keyof TIssue>> = Object.fromEntries(
  Object.entries(ISSUE_CORE_PROPERTIES).map(([key, meta]) => [meta.filterParam, meta.issueField])
);

export const ISSUE_GROUP_BY_TO_SERVER_MAP: Record<string, string> = Object.fromEntries(
  Object.entries(ISSUE_CORE_PROPERTIES).map(([key, meta]) => [key, meta.serverGroupBy])
);

export const ISSUE_SERVER_TO_GROUP_BY_MAP: Record<string, string> = Object.fromEntries(
  Object.entries(ISSUE_CORE_PROPERTIES).map(([key, meta]) => [meta.serverGroupBy, key])
);

export const ISSUE_GROUP_BY_KEY: Record<string, keyof TIssue> = Object.fromEntries(
  Object.entries(ISSUE_CORE_PROPERTIES).map(([key, meta]) => [key, meta.issueField])
);

export const ISSUE_DISPLAY_PROPERTIES_TO_FILTER: Record<string, string> = Object.fromEntries(
  Object.entries(ISSUE_CORE_PROPERTIES).map(([key, meta]) => [meta.displayKey, key])
);

export const getIssuePropertyMetadata = (propertyKey: string): IIssuePropertyMetadata | undefined =>
  ISSUE_CORE_PROPERTIES[propertyKey];

export const getIssuePropertyByFilterParam = (filterParam: string): IIssuePropertyMetadata | undefined =>
  Object.values(ISSUE_CORE_PROPERTIES).find((meta) => meta.filterParam === filterParam);

export const getIssuePropertyByIssueField = (issueField: keyof TIssue): IIssuePropertyMetadata | undefined =>
  Object.values(ISSUE_CORE_PROPERTIES).find((meta) => meta.issueField === issueField);

export const getIssuePropertyByServerGroupBy = (serverGroupBy: string): IIssuePropertyMetadata | undefined =>
  Object.values(ISSUE_CORE_PROPERTIES).find((meta) => meta.serverGroupBy === serverGroupBy);

export const isArrayProperty = (propertyKey: string): boolean => {
  const meta = getIssuePropertyMetadata(propertyKey);
  return meta?.type === "array" || meta?.type === "many_to_many";
};

export const getBulkUpdateBehavior = (propertyKey: string): TBulkUpdateBehavior => {
  const meta = getIssuePropertyMetadata(propertyKey);
  return meta?.bulkUpdateBehavior || "replace";
};
