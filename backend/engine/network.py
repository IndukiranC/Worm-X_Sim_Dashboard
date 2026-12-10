import random
import networkx as nx
from typing import Dict, List, Optional, Tuple, Any
from backend.models.node import VirtualNode, NodeState
from backend.config import settings

class NetworkManager:
    """
    Manages the virtual network topology, node states, and graph layouts.
    Strictly simulated; no actual sockets or real networking used.
    """
    def __init__(self, node_count: int = 200, topology: str = "random", seed: int = 42):
        self.node_count = node_count
        self.topology = topology
        self.seed = seed
        self.graph: nx.Graph = nx.Graph()
        self.nodes: Dict[str, VirtualNode] = {}
        self.positions: Dict[str, Dict[str, float]] = {}  # {node_id: {"x": float, "y": float}}
        self._rng = random.Random(seed)
        self.generate_network(self.node_count, self.topology, self.seed)

    def generate_network(self, node_count: int = 200, topology: str = "random", seed: int = 42) -> Dict[str, VirtualNode]:
        """
        Generates a virtual graph with exactly `node_count` nodes using the specified topology.
        Reproducible via seed.
        """
        self.node_count = node_count
        self.topology = topology.lower()
        self.seed = seed
        self._rng = random.Random(seed)

        # 1. Generate base graph via NetworkX
        if self.topology == "mesh":
            # Highly connected mesh (k-regular or lattice with cross connections)
            # 200 nodes: generate connected Watts-Strogatz with high k
            k = 8
            if k >= self.node_count:
                k = self.node_count - 1
            raw_graph = nx.connected_watts_strogatz_graph(n=self.node_count, k=k, p=0.05, seed=self.seed)
        elif self.topology == "hub_and_spoke":
            # Scale-free Barabási-Albert model with distinct hub nodes
            m = 2  # Number of edges to attach from a new node to existing nodes
            raw_graph = nx.barabasi_albert_graph(n=self.node_count, m=m, seed=self.seed)
        else:  # "random"
            # Connected small-world / random graph
            k = 4
            if k >= self.node_count:
                k = max(2, self.node_count - 1)
            raw_graph = nx.connected_watts_strogatz_graph(n=self.node_count, k=k, p=0.2, seed=self.seed)

        # 2. Map integer node indices 0..(node_count - 1) to NODE-001..NODE-200
        mapping = {i: f"NODE-{i+1:03d}" for i in range(self.node_count)}
        self.graph = nx.relabel_nodes(raw_graph, mapping)

        # 3. Compute reproducible 2D layout for fast visualization rendering
        raw_pos = nx.spring_layout(self.graph, seed=self.seed, k=0.18, iterations=50)
        self.positions = {
            node_id: {
                "x": float(round(coord[0], 4)),
                "y": float(round(coord[1], 4))
            }
            for node_id, coord in raw_pos.items()
        }

        # 4. Instantiate VirtualNode objects
        self.nodes = {}
        for idx in range(self.node_count):
            node_id = f"NODE-{idx+1:03d}"
            # Simulated private IP in 10.0.X.Y subnet
            subnet = (idx // 250) + 1
            host_part = (idx % 250) + 1
            simulated_ip = f"10.0.{subnet}.{host_part}"
            
            # Simulated OS and ports
            os_name = self._rng.choice(settings.os_profiles)
            sampled_ports = self._rng.sample(
                settings.simulated_ports, 
                k=self._rng.randint(2, len(settings.simulated_ports))
            )
            
            # Baseline realistic simulated resource metrics
            baseline_cpu = round(self._rng.uniform(1.5, 4.5), 1)
            baseline_ram = round(self._rng.uniform(60.0, 95.0), 1)
            vuln_score = round(self._rng.uniform(0.3, 0.95), 2)

            neighbors = sorted(list(self.graph.neighbors(node_id)))

            node = VirtualNode(
                node_id=node_id,
                ip_address=simulated_ip,
                os_type=os_name,
                open_ports=sampled_ports,
                state=NodeState.HEALTHY,
                is_isolated=False,
                is_patient_zero=False,
                vulnerability_score=vuln_score,
                simulated_cpu_usage=baseline_cpu,
                simulated_memory_mb=baseline_ram,
                neighbors=neighbors,
                event_history=[]
            )
            self.nodes[node_id] = node

        return self.nodes

    def get_node(self, node_id: str) -> Optional[VirtualNode]:
        return self.nodes.get(node_id)

    def get_all_nodes(self) -> Dict[str, VirtualNode]:
        return self.nodes

    def get_neighbors(self, node_id: str) -> List[str]:
        node = self.nodes.get(node_id)
        if not node:
            return []
        return node.neighbors

    def get_active_neighbors(self, node_id: str) -> List[str]:
        """Returns non-isolated connected neighbors."""
        node = self.nodes.get(node_id)
        if not node or node.is_isolated:
            return []
        return [
            nb_id for nb_id in node.neighbors
            if nb_id in self.nodes and not self.nodes[nb_id].is_isolated
        ]

    def isolate_node(self, node_id: str) -> bool:
        """
        Isolates a node logically from the network.
        Does not delete edges from the topological record, but sets is_isolated and state.
        """
        node = self.nodes.get(node_id)
        if not node:
            return False
        if node.is_isolated:
            return True  # Already isolated
        
        node.is_isolated = True
        node.state = NodeState.ISOLATED
        return True

    def recover_node(self, node_id: str) -> bool:
        """
        Recovers a node, bringing it to RECOVERED or HEALTHY state and removing isolation.
        Restores baseline simulated resource metrics.
        """
        node = self.nodes.get(node_id)
        if not node:
            return False
        
        node.is_isolated = False
        node.state = NodeState.RECOVERED
        # Reset simulated resources to nominal baseline
        node.simulated_cpu_usage = round(self._rng.uniform(1.5, 4.5), 1)
        node.simulated_memory_mb = round(self._rng.uniform(60.0, 95.0), 1)
        return True

    def get_network_statistics(self) -> Dict[str, Any]:
        """Calculates current state distribution across all nodes."""
        counts = {
            NodeState.HEALTHY: 0,
            NodeState.INFECTED: 0,
            NodeState.DETECTED: 0,
            NodeState.ISOLATED: 0,
            NodeState.RECOVERED: 0
        }
        for node in self.nodes.values():
            counts[node.state] = counts.get(node.state, 0) + 1

        total = len(self.nodes)
        infected_total = counts[NodeState.INFECTED] + counts[NodeState.DETECTED]
        infection_pct = round((infected_total / total * 100) if total > 0 else 0.0, 1)

        return {
            "total_nodes": total,
            "healthy": counts[NodeState.HEALTHY],
            "infected": counts[NodeState.INFECTED],
            "detected": counts[NodeState.DETECTED],
            "isolated": counts[NodeState.ISOLATED],
            "recovered": counts[NodeState.RECOVERED],
            "infection_percentage": infection_pct,
            "topology": self.topology,
            "total_edges": self.graph.number_of_edges()
        }
