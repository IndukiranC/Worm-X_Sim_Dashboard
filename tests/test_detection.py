import pytest
import time
from backend.engine.events import EventBus
from backend.models.event import SimulationEvent, EventType
from backend.models.node import VirtualNode, NodeState
from backend.security.detection import DetectionEngine

def test_alert_generation_and_severity():
    bus = EventBus()
    det = DetectionEngine(event_bus=bus)

    alert = det.trigger_alert(
        rule_name="SIG-RULE-001",
        severity="CRITICAL",
        description="Test critical alert",
        recommended_action="Isolate immediately",
        affected_node="NODE-001"
    )
    assert alert.severity == "CRITICAL"
    assert alert.affected_node == "NODE-001"
    assert len(det.alerts) == 1
    assert len(bus.get_history()) == 1

def test_rapid_infection_burst_rule():
    bus = EventBus()
    det = DetectionEngine(event_bus=bus)
    nodes = {f"NODE-{i:03d}": VirtualNode(node_id=f"NODE-{i:03d}", ip_address=f"10.0.1.{i}", os_type="Ubuntu") for i in range(1, 10)}

    # Fire 5 infection success events in quick succession
    for i in range(1, 6):
        ev = SimulationEvent(
            event_id=f"EVT-{i}",
            event_type=EventType.INFECTION_SUCCESS,
            source_node="NODE-001",
            target_node=f"NODE-{i+1:03d}"
        )
        alerts = det.evaluate_event(ev, nodes)

    # Should trigger burst alert
    rule_names = [a.rule_name for a in det.alerts]
    assert any("EXPONENTIAL_SPREAD_BURST" in r for r in rule_names)

def test_lateral_fanout_detection():
    bus = EventBus()
    det = DetectionEngine(event_bus=bus)
    nodes = {f"NODE-{i:03d}": VirtualNode(node_id=f"NODE-{i:03d}", ip_address=f"10.0.1.{i}", os_type="Ubuntu", state=NodeState.INFECTED) for i in range(1, 10)}

    # NODE-001 probes multiple targets in a burst
    for i in range(2, 8):
        ev = SimulationEvent(
            event_id=f"EVT-P-{i}",
            event_type=EventType.PROPAGATION_ATTEMPT,
            source_node="NODE-001",
            target_node=f"NODE-{i:03d}"
        )
        det.evaluate_event(ev, nodes)

    rule_names = [a.rule_name for a in det.alerts]
    assert any("LATERAL_MOVEMENT_SWARM" in r for r in rule_names)
    # The source node should be marked DETECTED
    assert nodes["NODE-001"].state == NodeState.DETECTED
