import pytest
from backend.engine.network import NetworkManager
from backend.engine.events import EventBus
from backend.security.audit import AuditLogger
from backend.security.containment import ContainmentEngine
from backend.models.node import NodeState

def test_isolate_individual_node():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    bus = EventBus()
    audit = AuditLogger()
    cont = ContainmentEngine(network=nm, event_bus=bus, audit_logger=audit)

    assert cont.isolate_node("NODE-015") is True
    node = nm.get_node("NODE-015")
    assert node.is_isolated is True
    assert node.state == NodeState.ISOLATED
    assert len(audit.records) == 1
    assert audit.records[0].action == "ISOLATE_NODE"

def test_isolate_all_infected():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    bus = EventBus()
    audit = AuditLogger()
    cont = ContainmentEngine(network=nm, event_bus=bus, audit_logger=audit)

    # Infect 3 nodes
    for nid in ["NODE-001", "NODE-002", "NODE-003"]:
        nm.get_node(nid).state = NodeState.INFECTED

    isolated_count = cont.isolate_all_infected(operator="TEST_SUITE")
    assert isolated_count == 3
    for nid in ["NODE-001", "NODE-002", "NODE-003"]:
        assert nm.get_node(nid).is_isolated is True
        assert nm.get_node(nid).state == NodeState.ISOLATED

def test_recover_node():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    bus = EventBus()
    audit = AuditLogger()
    cont = ContainmentEngine(network=nm, event_bus=bus, audit_logger=audit)

    # First isolate
    cont.isolate_node("NODE-020")
    assert nm.get_node("NODE-020").is_isolated is True

    # Then recover
    assert cont.recover_node("NODE-020") is True
    node = nm.get_node("NODE-020")
    assert node.is_isolated is False
    assert node.state == NodeState.RECOVERED
