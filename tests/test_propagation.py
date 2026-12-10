import pytest
from backend.engine.network import NetworkManager
from backend.engine.propagation import PropagationEngine
from backend.engine.worm_engine import WormEngine
from backend.engine.events import EventBus
from backend.models.node import NodeState

def test_patient_zero_initialization():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    bus = EventBus()
    we = WormEngine(seed=42)

    pz = we.initialize_patient_zero(nm, bus, patient_zero_id="NODE-010")
    assert pz.node_id == "NODE-010"
    assert pz.state == NodeState.INFECTED
    assert pz.is_patient_zero is True
    assert pz.simulated_cpu_usage > 50.0
    assert pz.simulated_memory_mb > 200.0

def test_propagation_respects_topology():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    prop = PropagationEngine(base_probability=1.0, seed=42)  # 100% chance for test
    bus = EventBus()
    we = WormEngine(seed=42)

    pz = we.initialize_patient_zero(nm, bus, patient_zero_id="NODE-001")
    neighbors = nm.get_neighbors("NODE-001")
    assert len(neighbors) > 0

    events = we.execute_propagation_step(nm, prop, bus)
    
    # Check that successful infections are only in the direct neighbor set of NODE-001
    infected = [nid for nid, node in nm.get_all_nodes().items() if node.state == NodeState.INFECTED]
    for inf_id in infected:
        if inf_id != "NODE-001":
            assert inf_id in neighbors

def test_isolated_node_cannot_be_infected():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    prop = PropagationEngine(base_probability=1.0, seed=42)
    bus = EventBus()
    we = WormEngine(seed=42)

    pz = we.initialize_patient_zero(nm, bus, patient_zero_id="NODE-001")
    neighbors = nm.get_neighbors("NODE-001")
    target_to_isolate = neighbors[0]

    # Isolate this neighbor before propagation
    nm.isolate_node(target_to_isolate)
    assert nm.get_node(target_to_isolate).is_isolated is True

    # Attempt propagation directly
    success, reason, telemetry = prop.evaluate_propagation(pz, nm.get_node(target_to_isolate))
    assert success is False
    assert telemetry.get("status") == "BLOCKED_CONTAINMENT"

def test_isolated_node_cannot_propagate():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    prop = PropagationEngine(base_probability=1.0, seed=42)
    
    node1 = nm.get_node("NODE-001")
    node2 = nm.get_node("NODE-002")
    node1.state = NodeState.INFECTED
    nm.isolate_node("NODE-001")

    success, reason, telemetry = prop.evaluate_propagation(node1, node2)
    assert success is False
    assert "isolated" in reason.lower()

def test_prevent_duplicate_infection():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    prop = PropagationEngine(base_probability=1.0, seed=42)

    node1 = nm.get_node("NODE-001")
    node2 = nm.get_node("NODE-002")
    node1.state = NodeState.INFECTED
    node2.state = NodeState.INFECTED  # Already infected

    success, reason, telemetry = prop.evaluate_propagation(node1, node2)
    assert success is False
    assert telemetry.get("status") == "ALREADY_INFECTED_OR_IMMUNE"
