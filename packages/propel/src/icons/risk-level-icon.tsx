/**
 * Copyright (c) 2023-present Plane Software, Inc. and contributors
 * SPDX-License-Identifier: AGPL-3.0-only
 * See the LICENSE file for details.
 */

import * as React from "react";
import { AlertTriangle, AlertCircle, Info, Minus } from "lucide-react";
import { cn } from "../utils";

export type TIssueRiskLevels = "high" | "medium" | "low" | "none";

interface IRiskLevelIcon {
  className?: string;
  containerClassName?: string;
  riskLevel: TIssueRiskLevels | undefined | null;
  size?: number;
  withContainer?: boolean;
}

export function RiskLevelIcon(props: IRiskLevelIcon) {
  const { riskLevel, className = "", containerClassName = "", size = 14, withContainer = false } = props;

  const riskLevelClasses = {
    high: "bg-layer-2 text-priority-urgent border-priority-urgent",
    medium: "bg-layer-2 text-priority-high border-priority-high",
    low: "bg-layer-2 text-priority-medium border-priority-medium",
    none: "bg-layer-2 text-priority-none border-priority-none",
  };

  const icons = {
    high: AlertTriangle,
    medium: AlertCircle,
    low: Info,
    none: Minus,
  };
  const Icon = icons[riskLevel ?? "none"];

  if (!Icon) return null;

  return (
    <>
      {withContainer ? (
        <div
          className={cn(
            "flex flex-shrink-0 items-center justify-center rounded-sm border p-0.5",
            riskLevelClasses[riskLevel ?? "none"],
            containerClassName
          )}
        >
          <Icon size={size} className={cn("flex-shrink-0", className)} />
        </div>
      ) : (
        <Icon
          size={size}
          className={cn(
            "flex-shrink-0",
            {
              "text-priority-urgent": riskLevel === "high",
              "text-priority-high": riskLevel === "medium",
              "text-priority-medium": riskLevel === "low",
              "text-priority-none": riskLevel === "none",
            },
            className
          )}
        />
      )}
    </>
  );
}
