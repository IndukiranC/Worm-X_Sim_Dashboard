from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class NodeState(str, Enum):
    HEALTHY = "HEALTHY"
    INFECTED = "INFECTED"
    DETECTED = "DETECTED"
    ISOLATED = "ISOLATED"
    RECOVERED = "RECOVERED"

class VirtualNode(BaseModel):
    node_id: str
    ip_address: str
    os_type: str
    open_ports: List[int] = Field(default_factory=list)
    state: NodeState = NodeState.HEALTHY
    is_isolated: bool = False
    is_patient_zero: bool = False
    vulnerability_score: float = 0.7  # 0.0 (immune) to 1.0 (most vulnerable)
    simulated_cpu_usage: float = 2.5  # Baseline %
    simulated_memory_mb: float = 85.0  # Baseline MB
    infection_timestamp: Optional[float] = None
    detected_timestamp: Optional[float] = None
    isolation_timestamp: Optional[float] = None
    recovered_timestamp: Optional[float] = None
    neighbors: List[str] = Field(default_factory=list)
    event_history: List[Dict[str, Any]] = Field(default_factory=list)

    def can_transition_to(self, new_state: NodeState) -> bool:
        """Validates allowable state transitions."""
        if self.is_isolated and new_state not in [NodeState.RECOVERED, NodeState.ISOLATED]:
            # Isolated nodes cannot be infected or detected until recovered/reconnected
            return False
        
        valid_transitions = {
            NodeState.HEALTHY: [NodeState.INFECTED, NodeState.ISOLATED],
            NodeState.INFECTED: [NodeState.DETECTED, NodeState.ISOLATED, NodeState.RECOVERED],
            NodeState.DETECTED: [NodeState.ISOLATED, NodeState.RECOVERED],
            NodeState.ISOLATED: [NodeState.RECOVERED, NodeState.HEALTHY],
            NodeState.RECOVERED: [NodeState.HEALTHY, NodeState.ISOLATED],
        }
        return new_state in valid_transitions.get(self.state, [])
