import pytest
from backend.engine.network import NetworkManager
from backend.models.node import NodeState

def test_network_generation_count():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    nodes = nm.get_all_nodes()
    assert len(nodes) == 200
    assert len(set(nodes.keys())) == 200

def test_unique_node_ids_and_ips():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    nodes = nm.get_all_nodes()
    
    node_ids = list(nodes.keys())
    assert node_ids[0] == "NODE-001"
    assert node_ids[-1] == "NODE-200"

    ips = [node.ip_address for node in nodes.values()]
    assert len(set(ips)) == 200
    for ip in ips:
        assert ip.startswith("10.0.")

def test_topologies():
    for topo in ["random", "mesh", "hub_and_spoke"]:
        nm = NetworkManager(node_count=200, topology=topo, seed=100)
        assert len(nm.get_all_nodes()) == 200
        assert nm.graph.number_of_nodes() == 200
        assert nm.graph.number_of_edges() > 0

def test_reproducibility_with_seed():
    nm1 = NetworkManager(node_count=200, topology="random", seed=999)
    nm2 = NetworkManager(node_count=200, topology="random", seed=999)

    edges1 = set(nm1.graph.edges())
    edges2 = set(nm2.graph.edges())
    assert edges1 == edges2

    pos1 = nm1.positions["NODE-001"]
    pos2 = nm2.positions["NODE-001"]
    assert pos1 == pos2

def test_node_state_transitions():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    node = nm.get_node("NODE-001")
    assert node.state == NodeState.HEALTHY

    # Valid transition: HEALTHY -> INFECTED
    assert node.can_transition_to(NodeState.INFECTED)
    node.state = NodeState.INFECTED

    # Valid transition: INFECTED -> DETECTED
    assert node.can_transition_to(NodeState.DETECTED)

    # Valid transition: INFECTED -> ISOLATED
    assert node.can_transition_to(NodeState.ISOLATED)

def test_isolation_blocks_infection():
    nm = NetworkManager(node_count=200, topology="random", seed=42)
    node_id = "NODE-005"
    nm.isolate_node(node_id)
    node = nm.get_node(node_id)
    
    assert node.is_isolated is True
    assert node.state == NodeState.ISOLATED
    # Isolated node cannot transition to INFECTED
    assert not node.can_transition_to(NodeState.INFECTED)

    # Active neighbors should not contain isolated node
    neighbors = nm.get_neighbors(node_id)
    if neighbors:
        first_neighbor = neighbors[0]
        active_nbs = nm.get_active_neighbors(first_neighbor)
        assert node_id not in active_nbs
