import asyncio
import time
import uuid
from typing import Dict, List, Optional, Any, Callable
from backend.models.node import NodeState, VirtualNode
from backend.models.event import SimulationEvent, EventType
from backend.models.simulation_state import (
    SimulationStatus,
    SimulationConfig,
    SimulationMetrics,
    Alert
)
from backend.engine.network import NetworkManager
from backend.engine.propagation import PropagationEngine
from backend.engine.worm_engine import WormEngine
from backend.engine.events import EventBus
from backend.security.detection import DetectionEngine
from backend.security.containment import ContainmentEngine
from backend.security.audit import AuditLogger
from backend.monitoring.resource_monitor import ResourceMonitor
from backend.monitoring.metrics import MetricsCollector
from backend.storage.database import DatabaseManager
from backend.storage.history import ForensicsExporter
from backend.config import settings

class SimulationController:
    """
    Master simulation orchestrator for WORM-X.
    Coordinates the virtual network, worm propagation, detection, containment,
    hardware telemetry, and storage.
    """
    def __init__(self, config: Optional[SimulationConfig] = None):
        self.config = config or SimulationConfig()
        self.status = SimulationStatus.IDLE
        self.session_id: str = f"SESS-{int(time.time())}-{uuid.uuid4().hex[:4].upper()}"
        self.start_wall_time: float = 0.0
        self.elapsed_seconds: float = 0.0

        # Core Subsystems
        self.event_bus = EventBus()
        self.db = DatabaseManager()
        self.forensics = ForensicsExporter(self.db)
        self.audit = AuditLogger()
        self.network = NetworkManager(
            node_count=self.config.node_count,
            topology=self.config.topology,
            seed=self.config.seed
        )
        self.propagation = PropagationEngine(
            base_probability=self.config.propagation_probability,
            seed=self.config.seed
        )
        self.worm = WormEngine(seed=self.config.seed)
        self.detection = DetectionEngine(event_bus=self.event_bus)
        self.containment = ContainmentEngine(
            network=self.network,
            event_bus=self.event_bus,
            audit_logger=self.audit
        )
        self.monitor = ResourceMonitor(
            max_cpu_budget_percent=self.config.max_cpu_budget_percent,
            max_memory_budget_mb=self.config.max_memory_budget_mb
        )
        self.monitor.on_emergency_shutdown = self._handle_emergency_trigger
        self.metrics_collector = MetricsCollector()

        # Async background worker task
        self._sim_task: Optional[asyncio.Task] = None
        self._stop_requested = False
        self._step_counter = 0

        # Auto-subscribe database logging to event bus
        self.event_bus.subscribe(self._on_event_dispatched)

    def _on_event_dispatched(self, event: SimulationEvent) -> None:
        """Persists event to SQLite asynchronously."""
        try:
            self.db.log_event(
                session_id=self.session_id,
                event_id=event.event_id,
                timestamp=event.timestamp,
                wall_time=event.wall_time,
                event_type=event.event_type.value,
                source_node=event.source_node,
                target_node=event.target_node,
                severity=event.severity,
                details=event.details
            )
            if event.event_type == EventType.DETECTION_ALERT:
                self.db.log_alert(
                    session_id=self.session_id,
                    alert_id=event.details.get("alert_id", "ALT-000"),
                    timestamp=event.timestamp,
                    wall_time=event.wall_time,
                    rule_name=event.details.get("rule_name", "ANOMALY"),
                    severity=event.severity,
                    affected_node=event.source_node or event.target_node,
                    description=event.details.get("description", ""),
                    action=event.details.get("action", "")
                )
        except Exception:
            pass

    def _handle_emergency_trigger(self, reason: str) -> None:
        """Triggered automatically by hardware safety threshold violations."""
        self.emergency_stop(reason=reason)

    def start(self, patient_zero_id: Optional[str] = None) -> bool:
        """Starts or re-runs the simulation."""
        if self.status == SimulationStatus.RUNNING:
            return False

        if self.status in (SimulationStatus.STOPPED, SimulationStatus.TERMINATED, SimulationStatus.IDLE):
            self.session_id = f"SESS-{int(time.time())}-{uuid.uuid4().hex[:4].upper()}"
            self.start_wall_time = time.time()
            self.elapsed_seconds = 0.0
            self._step_counter = 0
            self._stop_requested = False

            # Determine Patient Zero
            pz_id = patient_zero_id or self.config.patient_zero_id
            self.worm.initialize_patient_zero(self.network, self.event_bus, patient_zero_id=pz_id)

            self.db.save_session_start(
                session_id=self.session_id,
                topology=self.config.topology,
                node_count=self.config.node_count,
                seed=self.config.seed,
                propagation_prob=self.config.propagation_probability,
                patient_zero_id=self.worm.patient_zero_id
            )

        self.status = SimulationStatus.RUNNING
        self.event_bus.emit(
            event_type=EventType.SIMULATION_START,
            details={"session_id": self.session_id, "patient_zero": self.worm.patient_zero_id},
            severity="INFO"
        )

        # Launch async execution loop if an event loop is running
        try:
            loop = asyncio.get_running_loop()
            if not self._sim_task or self._sim_task.done():
                self._sim_task = loop.create_task(self._simulation_loop())
        except RuntimeError:
            pass

        return True

    def pause(self) -> bool:
        if self.status != SimulationStatus.RUNNING:
            return False
        self.status = SimulationStatus.PAUSED
        self.event_bus.emit(
            event_type=EventType.SIMULATION_PAUSE,
            details={"session_id": self.session_id},
            severity="INFO"
        )
        return True

    def resume(self) -> bool:
        if self.status != SimulationStatus.PAUSED:
            return False
        self.status = SimulationStatus.RUNNING
        self.event_bus.emit(
            event_type=EventType.SIMULATION_RESUME,
            details={"session_id": self.session_id},
            severity="INFO"
        )
        return True

    def stop(self) -> bool:
        if self.status not in (SimulationStatus.RUNNING, SimulationStatus.PAUSED):
            return False
        self.status = SimulationStatus.STOPPED
        self._stop_requested = True
        self.event_bus.emit(
            event_type=EventType.SIMULATION_STOP,
            details={"session_id": self.session_id, "elapsed": round(self.elapsed_seconds, 1)},
            severity="INFO"
        )
        self.db.save_session_end(self.session_id, self.get_metrics().model_dump(), status="STOPPED")
        return True

    def emergency_stop(self, reason: str = "Operator Triggered Emergency Shutdown") -> bool:
        """Immediately halts simulation execution and isolates simulation queue."""
        self.status = SimulationStatus.TERMINATED
        self._stop_requested = True
        if self._sim_task and not self._sim_task.done():
            self._sim_task.cancel()

        self.audit.log(
            action="EMERGENCY_SHUTDOWN",
            operator="SAFETY_CONTROLLER",
            details={"reason": reason},
            status="TERMINATED"
        )
        self.event_bus.emit(
            event_type=EventType.EMERGENCY_SHUTDOWN,
            details={"reason": reason, "session_id": self.session_id},
            severity="CRITICAL"
        )
        self.db.save_session_end(self.session_id, self.get_metrics().model_dump(), status="EMERGENCY_HALT")
        return True

    def reset(self) -> bool:
        """Resets all simulation components and network back to pristine IDLE state."""
        self.status = SimulationStatus.IDLE
        self._stop_requested = True
        if self._sim_task and not self._sim_task.done():
            self._sim_task.cancel()

        self.elapsed_seconds = 0.0
        self._step_counter = 0
        self.propagation.reset_stats()
        self.detection.clear()
        self.containment.reset()
        self.event_bus.clear()
        self.metrics_collector.clear()

        # Regenerate network topology cleanly
        self.network.generate_network(
            node_count=self.config.node_count,
            topology=self.config.topology,
            seed=self.config.seed
        )

        self.event_bus.emit(
            event_type=EventType.SIMULATION_RESET,
            details={"node_count": self.config.node_count, "topology": self.config.topology},
            severity="INFO"
        )
        return True

    def update_config(self, new_config: Dict[str, Any]) -> None:
        """Updates simulation parameters safely."""
        for k, v in new_config.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)

        self.propagation.base_probability = self.config.propagation_probability
        self.propagation.set_seed(self.config.seed)
        self.worm.set_seed(self.config.seed)
        self.monitor.max_cpu_budget = self.config.max_cpu_budget_percent
        self.monitor.max_memory_budget = self.config.max_memory_budget_mb

        if self.status == SimulationStatus.IDLE:
            self.network.generate_network(
                node_count=self.config.node_count,
                topology=self.config.topology,
                seed=self.config.seed
            )

    async def _simulation_loop(self) -> None:
        """
        Core discrete-event progression loop.
        Non-blocking, bounded rate, responsive to pause/stop/emergency halts.
        """
        step_base_interval = 0.6  # Base seconds between propagation steps
        
        while not self._stop_requested and self.status in (SimulationStatus.RUNNING, SimulationStatus.PAUSED):
            if self.status == SimulationStatus.PAUSED:
                await asyncio.sleep(0.2)
                continue

            step_start = time.time()
            self._step_counter += 1
            self.elapsed_seconds = round(time.time() - self.start_wall_time, 1)

            # 1. Execute propagation step
            events = self.worm.execute_propagation_step(
                network=self.network,
                propagation=self.propagation,
                event_bus=self.event_bus
            )

            # 2. Evaluate Detection Rules on newly produced events
            all_nodes = self.network.get_all_nodes()
            for ev in events:
                self.detection.evaluate_event(ev, all_nodes)

            # 3. Optional periodic ML anomaly evaluation (every 10 steps)
            if self._step_counter % 10 == 0:
                self.detection.run_ml_anomaly_check(all_nodes)

            # 4. Measure physical hardware and simulated metrics
            actual_hw = self.monitor.get_actual_metrics()
            sim_cpu, sim_ram = self.worm.get_simulated_resource_aggregates(self.network)
            net_stats = self.network.get_network_statistics()

            # 5. Record time series snapshot for charts
            self.metrics_collector.record_snapshot(
                actual_cpu=actual_hw["process_cpu_percent"],
                actual_ram_mb=actual_hw["process_ram_mb"],
                sim_cpu=sim_cpu,
                sim_ram_mb=sim_ram,
                infected_count=net_stats["infected"],
                healthy_count=net_stats["healthy"],
                isolated_count=net_stats["isolated"],
                detected_count=net_stats["detected"],
                eps=self.event_bus.current_eps
            )

            # 6. Throttle / Pacing based on configured simulation speed and safety
            speed = max(0.1, min(5.0, self.config.simulation_speed))
            target_delay = step_base_interval / speed

            # Backpressure if process CPU exceeds budget
            if actual_hw["is_throttled"]:
                target_delay *= 1.5

            elapsed_step = time.time() - step_start
            sleep_time = max(0.05, target_delay - elapsed_step)
            await asyncio.sleep(sleep_time)

    def get_metrics(self) -> SimulationMetrics:
        """Returns comprehensive real-time aggregated metrics."""
        net_stats = self.network.get_network_statistics()
        actual_hw = self.monitor.get_actual_metrics()
        sim_cpu, sim_ram = self.worm.get_simulated_resource_aggregates(self.network)

        return SimulationMetrics(
            total_nodes=net_stats["total_nodes"],
            healthy_count=net_stats["healthy"],
            infected_count=net_stats["infected"],
            detected_count=net_stats["detected"],
            isolated_count=net_stats["isolated"],
            recovered_count=net_stats["recovered"],
            infection_percentage=net_stats["infection_percentage"],
            events_per_second=self.event_bus.current_eps,
            total_propagation_attempts=self.propagation.total_attempts,
            successful_infections=self.propagation.successful_infections,
            failed_infections=self.propagation.failed_infections,
            total_alerts=len(self.detection.alerts),
            total_containment_actions=self.containment.total_containment_actions,
            actual_cpu_percent=actual_hw["process_cpu_percent"],
            actual_ram_mb=actual_hw["process_ram_mb"],
            simulated_cpu_percent=sim_cpu,
            simulated_ram_mb=sim_ram,
            elapsed_seconds=self.elapsed_seconds
        )
