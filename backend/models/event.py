from enum import Enum
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
import time
from datetime import datetime

class EventType(str, Enum):
    INITIAL_INFECTION = "INITIAL_INFECTION"
    REPLICATION = "REPLICATION"
    PROPAGATION_ATTEMPT = "PROPAGATION_ATTEMPT"
    INFECTION_SUCCESS = "INFECTION_SUCCESS"
    INFECTION_FAILED = "INFECTION_FAILED"
    DETECTION_ALERT = "DETECTION_ALERT"
    NODE_ISOLATED = "NODE_ISOLATED"
    NODE_RECOVERED = "NODE_RECOVERED"
    ISOLATE_ALL = "ISOLATE_ALL"
    SIMULATION_START = "SIMULATION_START"
    SIMULATION_PAUSE = "SIMULATION_PAUSE"
    SIMULATION_RESUME = "SIMULATION_RESUME"
    SIMULATION_STOP = "SIMULATION_STOP"
    SIMULATION_RESET = "SIMULATION_RESET"
    EMERGENCY_SHUTDOWN = "EMERGENCY_SHUTDOWN"
    RESOURCE_WARNING = "RESOURCE_WARNING"

class SimulationEvent(BaseModel):
    event_id: str
    timestamp: float = Field(default_factory=time.time)
    wall_time: str = Field(default_factory=lambda: datetime.now().strftime("%H:%M:%S.%f")[:-3])
    event_type: EventType
    source_node: Optional[str] = None
    target_node: Optional[str] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    severity: str = "INFO"  # INFO, LOW, MEDIUM, HIGH, CRITICAL
