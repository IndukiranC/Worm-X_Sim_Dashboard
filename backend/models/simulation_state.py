from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class SimulationStatus(str, Enum):
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"
    TERMINATED = "TERMINATED"

class SimulationConfig(BaseModel):
    node_count: int = 200
    topology: str = "random"  # random, mesh, hub_and_spoke
    propagation_probability: float = 0.65
    replication_delay_min: float = 0.4
    replication_delay_max: float = 1.2
    patient_zero_id: Optional[str] = None
    seed: int = 42
    simulation_speed: float = 1.0  # multiplier
    max_cpu_budget_percent: float = 20.0
    max_memory_budget_mb: float = 512.0
    auto_detect_enabled: bool = True
    auto_contain_enabled: bool = False

class SimulationMetrics(BaseModel):
    total_nodes: int = 200
    healthy_count: int = 200
    infected_count: int = 0
    detected_count: int = 0
    isolated_count: int = 0
    recovered_count: int = 0
    infection_percentage: float = 0.0
    events_per_second: float = 0.0
    total_propagation_attempts: int = 0
    successful_infections: int = 0
    failed_infections: int = 0
    total_alerts: int = 0
    total_containment_actions: int = 0
    actual_cpu_percent: float = 0.0
    actual_ram_mb: float = 0.0
    simulated_cpu_percent: float = 0.0
    simulated_ram_mb: float = 0.0
    elapsed_seconds: float = 0.0

class Alert(BaseModel):
    alert_id: str
    timestamp: float
    wall_time: str
    affected_node: Optional[str] = None
    rule_name: str
    severity: str  # INFO, LOW, MEDIUM, HIGH, CRITICAL
    description: str
    recommended_action: str
