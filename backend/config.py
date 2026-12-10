import os
from pathlib import Path
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

class SimulationSettings(BaseModel):
    # Host & Ports (Strictly bound to 127.0.0.1)
    host: str = "127.0.0.1"
    port: int = 8000
    streamlit_port: int = 8501
    database_path: str = str(DATA_DIR / "wormx.db")

    # Network Engine Defaults
    default_node_count: int = 200
    topologies: list[str] = ["random", "mesh", "hub_and_spoke"]
    default_topology: str = "random"
    default_seed: int = 42

    # Worm Behaviour Engine Defaults
    default_propagation_probability: float = 0.65
    default_replication_delay_min: float = 0.4
    default_replication_delay_max: float = 1.2
    default_scan_rate: int = 3
    default_simulation_speed: float = 1.0  # Multiplier

    # Hardware & Safety Bounds
    max_cpu_budget_percent: float = 20.0
    max_memory_budget_mb: float = 512.0
    max_queued_events: int = 5000
    max_event_processing_rate: int = 250
    emergency_shutdown_threshold: float = 85.0  # Host CPU safety limit

    # Virtual Device Profiles
    os_profiles: list[str] = [
        "Windows 11 Pro",
        "Windows Server 2022",
        "Ubuntu 22.04 LTS",
        "Debian 12",
        "CentOS Stream 9"
    ]
    simulated_ports: list[int] = [445, 135, 80, 443, 22, 3389]

    # Rule-Based Detection Engine Thresholds
    rapid_infection_threshold: float = 4.0      # nodes infected within 1 second window
    high_fanout_threshold: int = 5              # propagation target attempts in burst
    anomaly_sim_cpu_threshold: float = 65.0     # simulated node CPU spike
    anomaly_sim_mem_threshold: float = 55.0     # simulated node RAM spike

settings = SimulationSettings()
