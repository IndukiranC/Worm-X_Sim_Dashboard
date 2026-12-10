import time
from collections import deque
from typing import Dict, List, Any

class MetricsCollector:
    """
    Collects and maintains high-resolution time series of both actual physical
    metrics and simulated virtual metrics for dashboards and historical analytics.
    """
    def __init__(self, max_points: int = 500):
        self.max_points = max_points
        self.history: deque[Dict[str, Any]] = deque(maxlen=max_points)

    def record_snapshot(
        self,
        actual_cpu: float,
        actual_ram_mb: float,
        sim_cpu: float,
        sim_ram_mb: float,
        infected_count: int,
        healthy_count: int,
        isolated_count: int,
        detected_count: int,
        eps: float
    ) -> Dict[str, Any]:
        """Records a metric snapshot point."""
        snapshot = {
            "timestamp": time.time(),
            "time_str": time.strftime("%H:%M:%S"),
            "actual_cpu_percent": actual_cpu,
            "actual_ram_mb": actual_ram_mb,
            "simulated_cpu_percent": sim_cpu,
            "simulated_ram_mb": sim_ram_mb,
            "infected_count": infected_count,
            "healthy_count": healthy_count,
            "isolated_count": isolated_count,
            "detected_count": detected_count,
            "events_per_second": eps
        }
        self.history.append(snapshot)
        return snapshot

    def get_time_series(self) -> List[Dict[str, Any]]:
        return list(self.history)

    def clear(self) -> None:
        self.history.clear()
