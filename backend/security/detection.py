import time
import uuid
from typing import Dict, List, Optional, Any
from backend.models.node import VirtualNode, NodeState
from backend.models.event import SimulationEvent, EventType
from backend.models.simulation_state import Alert
from backend.engine.events import EventBus
from backend.config import settings

try:
    from sklearn.ensemble import IsolationForest
    import numpy as np
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

class DetectionEngine:
    """
    Rule-based and ML-assisted anomaly detection engine for WORM-X.
    Monitors simulation events and node states in real-time.
    """
    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus
        self.alerts: List[Alert] = []
        self._alert_counter = 0
        self._recent_infections: List[float] = []  # Timestamps of infections
        self._node_fanouts: Dict[str, List[float]] = {}  # {node_id: [timestamps of attempts]}
        self.ml_model_enabled = SKLEARN_AVAILABLE
        self._isolation_forest = None
        if self.ml_model_enabled:
            self._isolation_forest = IsolationForest(contamination=0.08, random_state=42)

    def trigger_alert(
        self,
        rule_name: str,
        severity: str,
        description: str,
        recommended_action: str,
        affected_node: Optional[str] = None
    ) -> Alert:
        """Generates, records, and broadcasts a high-priority threat alert."""
        self._alert_counter += 1
        now = time.time()
        alert = Alert(
            alert_id=f"ALT-{self._alert_counter:04d}-{uuid.uuid4().hex[:4].upper()}",
            timestamp=now,
            wall_time=time.strftime("%H:%M:%S"),
            affected_node=affected_node,
            rule_name=rule_name,
            severity=severity,
            description=description,
            recommended_action=recommended_action
        )
        self.alerts.append(alert)

        # Broadcast via event bus
        self.event_bus.emit(
            event_type=EventType.DETECTION_ALERT,
            source_node=affected_node,
            target_node=None,
            details={
                "alert_id": alert.alert_id,
                "rule_name": rule_name,
                "severity": severity,
                "description": description,
                "action": recommended_action
            },
            severity=severity
        )
        return alert

    def evaluate_event(self, event: SimulationEvent, nodes: Dict[str, VirtualNode]) -> List[Alert]:
        """
        Rule evaluation pipeline triggered on incoming simulation events.
        """
        new_alerts: List[Alert] = []
        now = time.time()

        # Rule 1: Rapid Infection Rate Detection (Spike within sliding window)
        if event.event_type == EventType.INFECTION_SUCCESS:
            self._recent_infections.append(now)
            # Retain only timestamps from the last 2.0 seconds
            self._recent_infections = [t for t in self._recent_infections if now - t <= 2.0]
            if len(self._recent_infections) >= settings.rapid_infection_threshold:
                alert = self.trigger_alert(
                    rule_name="SIG-RULE-001: EXPONENTIAL_SPREAD_BURST",
                    severity="CRITICAL",
                    description=f"High-velocity infection velocity detected: {len(self._recent_infections)} nodes compromised in < 2 seconds.",
                    recommended_action="Execute immediate virtual network segmentation or ISOLATE ALL INFECTED nodes.",
                    affected_node=event.target_node
                )
                new_alerts.append(alert)

        # Rule 2: High Fan-Out Lateral Scanning Detection
        if event.event_type == EventType.PROPAGATION_ATTEMPT and event.source_node:
            src = event.source_node
            attempts = self._node_fanouts.setdefault(src, [])
            attempts.append(now)
            # Keep attempts within last 3.0 seconds
            self._node_fanouts[src] = [t for t in attempts if now - t <= 3.0]
            if len(self._node_fanouts[src]) >= settings.high_fanout_threshold:
                alert = self.trigger_alert(
                    rule_name="SIG-RULE-002: LATERAL_MOVEMENT_SWARM",
                    severity="HIGH",
                    description=f"Device {src} exhibiting aggressive lateral propagation attempts ({len(self._node_fanouts[src])} targets probed in burst).",
                    recommended_action=f"Quarantine device {src} immediately.",
                    affected_node=src
                )
                new_alerts.append(alert)
                # Auto-transition node to DETECTED state
                if src in nodes and nodes[src].state == NodeState.INFECTED:
                    nodes[src].state = NodeState.DETECTED
                    nodes[src].detected_timestamp = now

        # Rule 3: Simulated Resource Anomaly (CPU / RAM spike in virtual host)
        if event.event_type in (EventType.INITIAL_INFECTION, EventType.INFECTION_SUCCESS):
            target_id = event.target_node
            if target_id and target_id in nodes:
                tgt = nodes[target_id]
                if tgt.simulated_cpu_usage >= settings.anomaly_sim_cpu_threshold:
                    alert = self.trigger_alert(
                        rule_name="SIG-RULE-003: COMPUTE_ANOMALY_SPIKE",
                        severity="MEDIUM",
                        description=f"Host {target_id} CPU surge ({tgt.simulated_cpu_usage}%) and memory ({tgt.simulated_memory_mb}MB) consistent with worm payload execution.",
                        recommended_action=f"Inspect processes on {target_id} and isolate.",
                        affected_node=target_id
                    )
                    new_alerts.append(alert)
                    if tgt.state == NodeState.INFECTED:
                        tgt.state = NodeState.DETECTED
                        tgt.detected_timestamp = now

        # Rule 4: Containment Breach Attempt
        if event.details.get("status") == "BLOCKED_CONTAINMENT":
            alert = self.trigger_alert(
                rule_name="SIG-RULE-004: CONTAINMENT_BOUNDARY_VIOLATION",
                severity="HIGH",
                description=f"Propagation attempted targeting or originating from quarantined host {event.source_node or event.target_node}.",
                recommended_action="Verify quarantine firewall rules.",
                affected_node=event.source_node or event.target_node
            )
            new_alerts.append(alert)

        return new_alerts

    def run_ml_anomaly_check(self, nodes: Dict[str, VirtualNode]) -> List[Alert]:
        """
        Optional experimental ML detection using scikit-learn Isolation Forest
        to identify multi-dimensional outliers in simulated CPU, RAM, and edge degree.
        """
        if not self.ml_model_enabled or len(nodes) < 20:
            return []

        alerts: List[Alert] = []
        try:
            node_list = list(nodes.values())
            # Features: [simulated_cpu, simulated_memory, open_ports_count, vulnerability_score]
            features = np.array([
                [n.simulated_cpu_usage, n.simulated_memory_mb, len(n.open_ports), n.vulnerability_score]
                for n in node_list
            ])
            preds = self._isolation_forest.fit_predict(features)
            
            for idx, pred in enumerate(preds):
                if pred == -1:  # Outlier
                    node = node_list[idx]
                    if node.state == NodeState.INFECTED:
                        alert = self.trigger_alert(
                            rule_name="ML-ANOMALY-001: ISOLATION_FOREST_DEVIATION",
                            severity="MEDIUM",
                            description=f"Isolation Forest identified node {node.node_id} as a statistical multi-metric outlier (CPU: {node.simulated_cpu_usage}%, RAM: {node.simulated_memory_mb}MB).",
                            recommended_action=f"Review security posture and isolate {node.node_id}.",
                            affected_node=node.node_id
                        )
                        alerts.append(alert)
                        node.state = NodeState.DETECTED
                        node.detected_timestamp = time.time()
        except Exception:
            pass

        return alerts

    def get_alerts(self, limit: int = 50, min_severity: Optional[str] = None) -> List[Alert]:
        severity_rank = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
        min_rank = severity_rank.get(min_severity, 0) if min_severity else 0

        filtered = [
            a for a in reversed(self.alerts)
            if severity_rank.get(a.severity, 0) >= min_rank
        ]
        return filtered[:limit]

    def clear(self) -> None:
        self.alerts.clear()
        self._alert_counter = 0
        self._recent_infections.clear()
        self._node_fanouts.clear()
