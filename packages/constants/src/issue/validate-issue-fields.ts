/**
 * Copyright (c) 2023-present Plane Software, Inc. and contributors
 * SPDX-License-Identifier: AGPL-3.0-only
 * See the LICENSE file for details.
 */

import {
  ISSUE_FIELD_CONTRACTS,
  ISSUE_PRIORITY_CHOICES,
  ISSUE_PRIORITY_VALUES,
  getIssueFieldContractSummary,
} from "./field-contract.js";

interface ValidationResult {
  errors: string[];
  warnings: string[];
  infos: string[];
  hasErrors: boolean;
}

class IssueFieldContractValidator {
  private result: ValidationResult;

  constructor() {
    this.result = {
      errors: [],
      warnings: [],
      infos: [],
      hasErrors: false,
    };
  }

  addError(msg: string): void {
    this.result.errors.push(`ERROR: ${msg}`);
    this.result.hasErrors = true;
  }

  addWarning(msg: string): void {
    this.result.warnings.push(`WARNING: ${msg}`);
  }

  addInfo(msg: string): void {
    this.result.infos.push(`INFO: ${msg}`);
  }

  printSummary(): void {
    console.log("\n" + "=".repeat(80));
    console.log("Issue Field Contract Validation Summary (Frontend)");
    console.log("=".repeat(80));

    if (this.result.errors.length > 0) {
      console.log(`\nErrors (${this.result.errors.length}):`);
      for (const err of this.result.errors) {
        console.log(`  ❌ ${err}`);
      }
    }

    if (this.result.warnings.length > 0) {
      console.log(`\nWarnings (${this.result.warnings.length}):`);
      for (const warn of this.result.warnings) {
        console.log(`  ⚠️  ${warn}`);
      }
    }

    if (this.result.infos.length > 0) {
      console.log(`\nInfo (${this.result.infos.length}):`);
      for (const info of this.result.infos) {
        console.log(`  ℹ️  ${info}`);
      }
    }

    if (!this.result.hasErrors && this.result.warnings.length === 0) {
      console.log("\n✅ All validations passed!");
    }

    console.log("\n" + "=".repeat(80));
  }

  validatePriorityChoices(): void {
    this.addInfo("Validating priority choices...");

    const expectedValues = ["urgent", "high", "medium", "low", "none"];
    const actualValues = ISSUE_PRIORITY_CHOICES.map((c) => c.key);

    this.addInfo(`Priority values: ${actualValues.join(", ")}`);

    if (JSON.stringify(actualValues.sort()) !== JSON.stringify(expectedValues.sort())) {
      this.addError(
        `Priority choices mismatch. Expected: ${expectedValues.join(", ")}, Got: ${actualValues.join(", ")}`
      );
    } else {
      this.addInfo("Priority choices are consistent");
    }

    const valuesSet = new Set(actualValues);
    if (valuesSet.size !== ISSUE_PRIORITY_VALUES.size) {
      this.addError("Priority choices values set size mismatch");
    }
  }

  validateFieldContracts(): void {
    this.addInfo("Validating field contracts...");

    const fieldCount = Object.keys(ISSUE_FIELD_CONTRACTS).length;
    this.addInfo(`Total fields defined: ${fieldCount}`);

    const expectedFields = ["priority", "state", "assignees", "labels", "estimate", "start_date", "due_date"];
    const actualFields = Object.keys(ISSUE_FIELD_CONTRACTS);

    if (JSON.stringify(actualFields.sort()) !== JSON.stringify(expectedFields.sort())) {
      this.addError(
        `Field keys mismatch. Expected: ${expectedFields.join(", ")}, Got: ${actualFields.join(", ")}`
      );
    } else {
      this.addInfo("Field keys are consistent");
    }

    for (const [key, field] of Object.entries(ISSUE_FIELD_CONTRACTS)) {
      this.addInfo(
        `Field '${key}': model='${field.modelField}', serializer='${field.serializerReadField}', frontend='${field.frontendTypeField}'`
      );

      if (field.isRelation && field.cardinality === "multiple") {
        if (!field.serializerReadField.endsWith("_ids")) {
          this.addWarning(
            `Field '${key}': multiple relation field should have serializerReadField ending with '_ids', got '${field.serializerReadField}'`
          );
        }
        if (!field.frontendTypeField.endsWith("_ids")) {
          this.addWarning(
            `Field '${key}': multiple relation field should have frontendTypeField ending with '_ids', got '${field.frontendTypeField}'`
          );
        }
      }
    }
  }

  validateBulkUpdateFields(): void {
    this.addInfo("Validating bulk update fields...");

    const summary = getIssueFieldContractSummary();
    this.addInfo(`Bulk update fields: ${summary.bulkUpdateFields.join(", ")}`);

    const expectedBulkFields = ["priority", "state_id", "assignee_ids", "label_ids", "estimate_point"];
    const actualFields = summary.bulkUpdateFields;

    if (JSON.stringify(actualFields.sort()) !== JSON.stringify(expectedBulkFields.sort())) {
      this.addWarning(
        `Bulk update fields may need review. Expected core fields: ${expectedBulkFields.join(", ")}, Got: ${actualFields.join(", ")}`
      );
    }
  }

  validateFilterParams(): void {
    this.addInfo("Validating filter parameters...");

    const summary = getIssueFieldContractSummary();
    this.addInfo(`Filter params: ${summary.filterParams.join(", ")}`);
  }

  runAllValidations(): ValidationResult {
    this.addInfo("=".repeat(80));
    this.addInfo("Running Issue Field Contract Validations");
    this.addInfo("=".repeat(80));

    this.validatePriorityChoices();
    this.validateFieldContracts();
    this.validateBulkUpdateFields();
    this.validateFilterParams();

    return this.result;
  }
}

function main(): void {
  const args = process.argv.slice(2);
  const summaryOnly = args.includes("--summary") || args.includes("-s");

  if (summaryOnly) {
    const summary = getIssueFieldContractSummary();
    console.log(JSON.stringify(summary, null, 2));
    process.exit(0);
  }

  const validator = new IssueFieldContractValidator();
  const result = validator.runAllValidations();
  validator.printSummary();

  process.exit(result.hasErrors ? 1 : 0);
}

main();
