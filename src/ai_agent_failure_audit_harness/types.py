from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

GateStatus = Literal["approved", "warning", "blocked"]


@dataclass(frozen=True)
class GateResult:
    gate_name: str
    status: GateStatus
    reason: str
    issue_codes: tuple[str, ...] = ()
    allowed_outputs: tuple[str, ...] = ()
    forbidden_outputs: tuple[str, ...] = ()
    details: dict[str, Any] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return self.status != "blocked"
