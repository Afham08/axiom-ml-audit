from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

Status = Literal["detected", "suspected", "passed", "skipped", "unsupported", "error"]
Severity = Literal["critical", "high", "medium", "low", "informational"]


class Options(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task: Literal["classification", "regression"] = "classification"
    target: str | None = None
    exclude: list[str] = Field(default_factory=list)
    returning_entities: bool = False
    available_at_prediction: list[str] = Field(default_factory=list)
    identifier: str | None = None
    group: str | None = None
    time: str | None = None
    split: Literal["unspecified", "random", "chronological", "grouped"] = "unspecified"
    prediction: str | None = None
    reported: float | None = Field(default=None, allow_inf_nan=False)
    metric: str | None = None
    association: float = Field(default=0.98, gt=0, le=1)
    shift_effect: float = Field(default=0.2, gt=0, le=1)
    alpha: float = Field(default=0.05, gt=0, lt=1)


class Finding(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex)
    detector: str
    category: str
    title: str
    description: str
    severity: Severity
    confidence: Literal["low", "medium", "high"]
    status: Status
    evidence: dict[str, Any]
    columns: list[str]
    correction: str
    methodology: str
    limitations: str


class Report(BaseModel):
    product: str = "Axiom"
    findings: list[Finding] = Field(default_factory=list)
    coverage: dict[str, Any] = Field(default_factory=dict)
    profiles: dict[str, Any] = Field(default_factory=dict)
    comparisons: list[dict[str, Any]] = Field(default_factory=list)
    summary: dict[str, Any] = Field(default_factory=dict)
    limitations: str = (
        "Coverage depends on supplied inputs. Undetected leakage can remain."
    )

    def record(
        self,
        rule,
        title,
        status,
        severity="informational",
        *,
        evidence=None,
        columns=(),
        correction="Review the evaluation design.",
        method,
        limit="Interpret in the context of deployment.",
        confidence="medium",
        description=None,
    ):
        self.findings.append(
            Finding(
                detector=rule,
                category=rule.split(".")[0],
                title=title,
                description=description or title,
                status=status,
                severity=severity,
                confidence=confidence,
                evidence=evidence or {},
                columns=list(columns),
                correction=correction,
                methodology=method,
                limitations=limit,
            )
        )
