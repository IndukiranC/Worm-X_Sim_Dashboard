import os
import time
import psutil
from typing import Dict, Any, Optional, Callable
from backend.config import settings

class ResourceMonitor:
    """
    Measures actual host and process hardware consumption using psutil.
    Enforces hardware safety bounds: CPU budget, memory cap, emergency throttling.
    """
    def __init__(
        self,
        max_cpu_budget_percent: float = settings.max_cpu_budget_percent,
        max_memory_budget_mb: float = settings.max_memory_budget_mb,
        emergency_threshold_percent: float = settings.emergency_shutdown_threshold
    ):
        self.max_cpu_budget = max_cpu_budget_percent
        self.max_memory_budget = max_memory_budget_mb
        self.emergency_threshold = emergency_threshold_percent
        self._process = psutil.Process(os.getpid())
        self.start_time = time.time()
        self.emergency_shutdown_triggered = False
        self.on_emergency_shutdown: Optional[Callable[[str], Any]] = None

    def get_actual_metrics(self) -> Dict[str, Any]:
        """
        Samples actual hardware consumption for this running process and host system.
        """
        try:
            # Process-specific metrics
            proc_cpu = self._process.cpu_percent(interval=None)
            proc_mem_info = self._process.memory_info()
            proc_ram_mb = round(proc_mem_info.rss / (1024 * 1024), 2)
            
            # System-wide metrics
            sys_cpu = psutil.cpu_percent(interval=None)
            sys_mem = psutil.virtual_memory()

            uptime = round(time.time() - self.start_time, 1)

            # Safety guard: Check for safety violation
            if sys_cpu >= self.emergency_threshold and not self.emergency_shutdown_triggered:
                self.emergency_shutdown_triggered = True
                if self.on_emergency_shutdown:
                    self.on_emergency_shutdown(f"Host CPU usage exceeded emergency threshold ({sys_cpu}% >= {self.emergency_threshold}%)")

            if proc_ram_mb >= self.max_memory_budget and not self.emergency_shutdown_triggered:
                self.emergency_shutdown_triggered = True
                if self.on_emergency_shutdown:
                    self.on_emergency_shutdown(f"Process RAM exceeded budget ({proc_ram_mb}MB >= {self.max_memory_budget}MB)")

            return {
                "process_cpu_percent": round(proc_cpu, 1),
                "process_ram_mb": proc_ram_mb,
                "system_cpu_percent": round(sys_cpu, 1),
                "system_ram_percent": round(sys_mem.percent, 1),
                "system_available_ram_mb": round(sys_mem.available / (1024 * 1024), 1),
                "uptime_seconds": uptime,
                "cpu_budget_limit": self.max_cpu_budget,
                "memory_budget_limit": self.max_memory_budget,
                "is_throttled": (proc_cpu > self.max_cpu_budget),
                "emergency_triggered": self.emergency_shutdown_triggered
            }
        except Exception as e:
            return {
                "process_cpu_percent": 0.0,
                "process_ram_mb": 0.0,
                "system_cpu_percent": 0.0,
                "system_ram_percent": 0.0,
                "uptime_seconds": round(time.time() - self.start_time, 1),
                "cpu_budget_limit": self.max_cpu_budget,
                "memory_budget_limit": self.max_memory_budget,
                "is_throttled": False,
                "emergency_triggered": False,
                "error": str(e)
            }
