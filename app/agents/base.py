from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentResult:
    text: str = ""
    data: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def note(self, agent_name: str) -> str:
        status = self.text or "completed"
        if self.warnings:
            status = f"{status} Warnings: {'; '.join(self.warnings)}"
        return f"{agent_name}: {status}"
