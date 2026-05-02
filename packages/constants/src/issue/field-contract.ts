/**
 * Copyright (c) 2023-present Plane Software, Inc. and contributors
 * SPDX-License-Identifier: AGPL-3.0-only
 * See the LICENSE file for details.
 */

import type { TIssuePriorities } from "@plane/types";

export enum IssueFieldCategory {
  ATTRIBUTE = "attribute",
  RELATION = "relation",
  MANY_TO_MANY = "many_to_many",
  DATE = "date",
}

export enum IssueFieldCardinality {
  SINGLE = "single",
  MULTIPLE = "multiple",
}

export interface IIssueFieldContract {
  fieldKey: string;
  modelField: string;
  modelCategory: IssueFieldCategory;
  serializerReadField: string;
  serializerWriteField: string;
  frontendTypeField: string;
  filterParams: string[];
  supportsBulkUpdate: boolean;
  bulkUpdateField: string;
  displayPropertyKey: string | null;
  dataType: string;
  isNullable: boolean;
  defaultValue: unknown;
  isRelation: boolean;
  relationModel: string | null;
  cardinality: IssueFieldCardinality;
}

export interface IIssueFieldChoice {
  key: string;
  title: string;
}

export interface IIssueFieldContractSummary {
  totalFields: number;
  fields: IIssueFieldContract[];
  bulkUpdateFields: string[];
  filterParams: string[];
  displayProperties: (string | null)[];
  priorityChoices: IIssueFieldChoice[];
}

export const ISSUE_PRIORITY_CHOICES: IIssueFieldChoice[] = [
  { key: "urgent", title: "Urgent" },
  { key: "high", title: "High" },
  { key: "medium", title: "Medium" },
  { key: "low", title: "Low" },
  { key: "none", title: "None" },
];

export const ISSUE_PRIORITY_VALUES: Set<TIssuePriorities> = new Set(
  ISSUE_PRIORITY_CHOICES.map((c) => c.key as TIssuePriorities)
);

export const ISSUE_FIELD_CONTRACTS: Record<string, IIssueFieldContract> = {
  priority: {
    fieldKey: "priority",
    modelField: "priority",
    modelCategory: IssueFieldCategory.ATTRIBUTE,
    serializerReadField: "priority",
    serializerWriteField: "priority",
    frontendTypeField: "priority",
    filterParams: ["priority", "priority__in"],
    supportsBulkUpdate: true,
    bulkUpdateField: "priority",
    displayPropertyKey: "priority",
    dataType: "str",
    isNullable: true,
    defaultValue: "none",
    isRelation: false,
    relationModel: null,
    cardinality: IssueFieldCardinality.SINGLE,
  },
  state: {
    fieldKey: "state",
    modelField: "state",
    modelCategory: IssueFieldCategory.RELATION,
    serializerReadField: "state_id",
    serializerWriteField: "state_id",
    frontendTypeField: "state_id",
    filterParams: ["state_id", "state_id__in", "state_group", "state_group__in"],
    supportsBulkUpdate: true,
    bulkUpdateField: "state_id",
    displayPropertyKey: "state",
    dataType: "uuid",
    isNullable: true,
    defaultValue: null,
    isRelation: true,
    relationModel: "State",
    cardinality: IssueFieldCardinality.SINGLE,
  },
  assignees: {
    fieldKey: "assignees",
    modelField: "assignees",
    modelCategory: IssueFieldCategory.MANY_TO_MANY,
    serializerReadField: "assignee_ids",
    serializerWriteField: "assignee_ids",
    frontendTypeField: "assignee_ids",
    filterParams: ["assignee_id", "assignee_id__in"],
    supportsBulkUpdate: true,
    bulkUpdateField: "assignee_ids",
    displayPropertyKey: "assignee",
    dataType: "uuid",
    isNullable: false,
    defaultValue: [],
    isRelation: true,
    relationModel: "User",
    cardinality: IssueFieldCardinality.MULTIPLE,
  },
  labels: {
    fieldKey: "labels",
    modelField: "labels",
    modelCategory: IssueFieldCategory.MANY_TO_MANY,
    serializerReadField: "label_ids",
    serializerWriteField: "label_ids",
    frontendTypeField: "label_ids",
    filterParams: ["label_id", "label_id__in"],
    supportsBulkUpdate: true,
    bulkUpdateField: "label_ids",
    displayPropertyKey: "labels",
    dataType: "uuid",
    isNullable: false,
    defaultValue: [],
    isRelation: true,
    relationModel: "Label",
    cardinality: IssueFieldCardinality.MULTIPLE,
  },
  estimate: {
    fieldKey: "estimate",
    modelField: "estimate_point",
    modelCategory: IssueFieldCategory.RELATION,
    serializerReadField: "estimate_point",
    serializerWriteField: "estimate_point",
    frontendTypeField: "estimate_point",
    filterParams: [],
    supportsBulkUpdate: true,
    bulkUpdateField: "estimate_point",
    displayPropertyKey: "estimate",
    dataType: "uuid",
    isNullable: true,
    defaultValue: null,
    isRelation: true,
    relationModel: "EstimatePoint",
    cardinality: IssueFieldCardinality.SINGLE,
  },
  start_date: {
    fieldKey: "start_date",
    modelField: "start_date",
    modelCategory: IssueFieldCategory.DATE,
    serializerReadField: "start_date",
    serializerWriteField: "start_date",
    frontendTypeField: "start_date",
    filterParams: ["start_date", "start_date__range", "start_date__exact"],
    supportsBulkUpdate: false,
    bulkUpdateField: "start_date",
    displayPropertyKey: "start_date",
    dataType: "date",
    isNullable: true,
    defaultValue: null,
    isRelation: false,
    relationModel: null,
    cardinality: IssueFieldCardinality.SINGLE,
  },
  due_date: {
    fieldKey: "due_date",
    modelField: "target_date",
    modelCategory: IssueFieldCategory.DATE,
    serializerReadField: "target_date",
    serializerWriteField: "target_date",
    frontendTypeField: "target_date",
    filterParams: ["target_date", "target_date__range", "target_date__exact"],
    supportsBulkUpdate: false,
    bulkUpdateField: "target_date",
    displayPropertyKey: "due_date",
    dataType: "date",
    isNullable: true,
    defaultValue: null,
    isRelation: false,
    relationModel: null,
    cardinality: IssueFieldCardinality.SINGLE,
  },
};

export function getFieldContract(fieldKey: string): IIssueFieldContract | undefined {
  return ISSUE_FIELD_CONTRACTS[fieldKey];
}

export function getAllFieldKeys(): string[] {
  return Object.keys(ISSUE_FIELD_CONTRACTS);
}

export function getBulkUpdateFields(): string[] {
  return Object.values(ISSUE_FIELD_CONTRACTS)
    .filter((c) => c.supportsBulkUpdate)
    .map((c) => c.bulkUpdateField);
}

export function getFilterParams(): Set<string> {
  const params = new Set<string>();
  Object.values(ISSUE_FIELD_CONTRACTS).forEach((c) => {
    c.filterParams.forEach((p) => params.add(p));
  });
  return params;
}

export function getDisplayPropertyKeys(): string[] {
  return Object.values(ISSUE_FIELD_CONTRACTS)
    .filter((c) => c.displayPropertyKey)
    .map((c) => c.displayPropertyKey!);
}

export function validatePriorityValue(value: unknown): boolean {
  if (value === null || value === undefined) {
    return true;
  }
  return ISSUE_PRIORITY_VALUES.has(value as TIssuePriorities);
}

export function getIssueFieldContractSummary(): IIssueFieldContractSummary {
  return {
    totalFields: Object.keys(ISSUE_FIELD_CONTRACTS).length,
    fields: Object.values(ISSUE_FIELD_CONTRACTS),
    bulkUpdateFields: getBulkUpdateFields(),
    filterParams: Array.from(getFilterParams()).sort(),
    displayProperties: Object.values(ISSUE_FIELD_CONTRACTS).map((c) => c.displayPropertyKey),
    priorityChoices: ISSUE_PRIORITY_CHOICES,
  };
}
