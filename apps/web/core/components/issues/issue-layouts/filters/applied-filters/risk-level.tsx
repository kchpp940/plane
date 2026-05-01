/**
 * Copyright (c) 2023-present Plane Software, Inc. and contributors
 * SPDX-License-Identifier: AGPL-3.0-only
 * See the LICENSE file for details.
 */

import { observer } from "mobx-react";
import { CloseIcon, RiskLevelIcon } from "@plane/propel/icons";
import type { TIssueRiskLevels } from "@plane/types";

type Props = {
  handleRemove: (val: string) => void;
  values: string[];
  editable: boolean | undefined;
};

export const AppliedRiskLevelFilters = observer(function AppliedRiskLevelFilters(props: Props) {
  const { handleRemove, values, editable } = props;

  return (
    <>
      {values.map((riskLevel) => (
        <div key={riskLevel} className="flex items-center gap-1 rounded-sm bg-layer-1 p-1 text-11">
          <RiskLevelIcon riskLevel={riskLevel as TIssueRiskLevels} className={`h-3 w-3`} />
          {riskLevel}
          {editable && (
            <button
              type="button"
              className="grid place-items-center text-tertiary hover:text-secondary"
              onClick={() => handleRemove(riskLevel)}
            >
              <CloseIcon height={10} width={10} strokeWidth={2} />
            </button>
          )}
        </div>
      ))}
    </>
  );
});
