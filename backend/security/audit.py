import time
from typing import Dict, List, Any
from pydantic import BaseModel, Field

class AuditRecord(BaseModel):
    timestamp: float = Field(default_factory=time.time)
    wall_time: str = Field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M:%S"))
    action: str
    target_node: str | None = None
    operator: str = "SOC_OPERATOR"  # or "AUTONOMOUS_DEFENSE", "TERMINAL_CLI"
    details: Dict[str, Any] = Field(default_factory=dict)
    status: str = "SUCCESS"

class AuditLogger:
    """
    Forensic audit trail recording all defensive actions, containment decisions,
    and security state transitions.
    """
    def __init__(self, max_records: int = 1000):
        self.max_records = max_records
        self.records: List[AuditRecord] = []

    def log(self, action: str, target_node: str | None = None, operator: str = "SOC_OPERATOR", 
            details: Dict[str, Any] | None = None, status: str = "SUCCESS") -> AuditRecord:
        record = AuditRecord(
            timestamp=time.time(),
            action=action,
            target_node=target_node,
            operator=operator,
            details=details or {},
            status=status
        )
        self.records.append(record)
        if len(self.records) > self.max_records:
            self.records.pop(0)
        return record

    def get_records(self, limit: int = 100) -> List[AuditRecord]:
        return list(reversed(self.records))[:limit]

    def clear(self) -> None:
        self.records.clear()
