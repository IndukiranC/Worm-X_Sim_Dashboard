import random
import time
from typing import Dict, List, Optional, Tuple, Any
from backend.models.node import VirtualNode, NodeState
from backend.models.event import SimulationEvent, EventType
from backend.engine.network import NetworkManager
from backend.engine.propagation import PropagationEngine
from backend.engine.events import EventBus

class WormEngine:
    """
    Simulates worm lifecycle: Patient Zero establishment, replication scheduling,
    and simulated resource foot-printing across virtual nodes.
    """
    def __init__(self, scan_rate: int = 3, seed: int = 42):
        self.scan_rate = scan_rate
        self.seed = seed
        self._rng = random.Random(seed)
        self.patient_zero_id: Optional[str] = None

    def set_seed(self, seed: int) -> None:
        self.seed = seed
        self._rng = random.Random(seed)

    def initialize_patient_zero(
        self,
        network: NetworkManager,
        event_bus: EventBus,
        patient_zero_id: Optional[str] = None
    ) -> VirtualNode:
        """
        Infects Patient Zero. Resets any previous Patient Zero flags.
        """
        all_nodes = network.get_all_nodes()
        if not all_nodes:
            raise ValueError("Cannot initialize Patient Zero on an empty network")

        # Clear any prior patient zero flags
        for node in all_nodes.values():
            node.is_patient_zero = False

        if patient_zero_id and patient_zero_id in all_nodes:
            target_node = all_nodes[patient_zero_id]
        else:
            # Pick a well-connected node or random node
            target_node = list(all_nodes.values())[0]

        target_node.state = NodeState.INFECTED
        target_node.is_patient_zero = True
        target_node.infection_timestamp = time.time()
        
        # Elevated simulated resource footprint
        target_node.simulated_cpu_usage = round(self._rng.uniform(72.0, 88.0), 1)
        target_node.simulated_memory_mb = round(self._rng.uniform(310.0, 420.0), 1)
        self.patient_zero_id = target_node.node_id

        # Record event
        event_bus.emit(
            event_type=EventType.INITIAL_INFECTION,
            source_node="EXTERNAL-SIMULATED-VECTOR",
            target_node=target_node.node_id,
            details={
                "ip": target_node.ip_address,
                "os": target_node.os_type,
                "simulated_cpu": target_node.simulated_cpu_usage,
                "simulated_ram_mb": target_node.simulated_memory_mb,
                "vulnerability_score": target_node.vulnerability_score
            },
            severity="CRITICAL"
        )

        return target_node

    def execute_propagation_step(
        self,
        network: NetworkManager,
        propagation: PropagationEngine,
        event_bus: EventBus
    ) -> List[SimulationEvent]:
        """
        Executes one discrete propagation cycle across all currently infected virtual nodes.
        Bounded fan-out to guarantee predictable processing speed and bounded queues.
        """
        step_events: List[SimulationEvent] = []
        all_nodes = network.get_all_nodes()

        # Identify all active infected nodes that are NOT isolated
        infected_nodes = [
            node for node in all_nodes.values()
            if node.state in (NodeState.INFECTED, NodeState.DETECTED) and not node.is_isolated
        ]

        # Shuffle execution order slightly for realistic asynchronous propagation
        self._rng.shuffle(infected_nodes)

        for src_node in infected_nodes:
            # Candidate targets: active connected neighbors that are not isolated and not already infected
            active_neighbors = network.get_active_neighbors(src_node.node_id)
            healthy_targets = [
                nb_id for nb_id in active_neighbors
                if all_nodes[nb_id].state == NodeState.HEALTHY and not all_nodes[nb_id].is_isolated
            ]

            if not healthy_targets:
                continue

            # Bound scan rate per cycle
            scan_count = min(self.scan_rate, len(healthy_targets))
            selected_targets = self._rng.sample(healthy_targets, k=scan_count)

            for tgt_id in selected_targets:
                tgt_node = all_nodes[tgt_id]

                # Attempt simulated propagation
                success, reason, telemetry = propagation.evaluate_propagation(src_node, tgt_node)

                # Emit propagation attempt
                step_events.append(
                    event_bus.emit(
                        event_type=EventType.PROPAGATION_ATTEMPT,
                        source_node=src_node.node_id,
                        target_node=tgt_node.node_id,
                        details={**telemetry, "reason": reason},
                        severity="LOW"
                    )
                )

                if success:
                    # Update virtual node state
                    tgt_node.state = NodeState.INFECTED
                    tgt_node.infection_timestamp = time.time()
                    tgt_node.simulated_cpu_usage = round(self._rng.uniform(68.0, 89.0), 1)
                    tgt_node.simulated_memory_mb = round(self._rng.uniform(280.0, 410.0), 1)

                    step_events.append(
                        event_bus.emit(
                            event_type=EventType.INFECTION_SUCCESS,
                            source_node=src_node.node_id,
                            target_node=tgt_node.node_id,
                            details={
                                "ip": tgt_node.ip_address,
                                "os": tgt_node.os_type,
                                "simulated_cpu": tgt_node.simulated_cpu_usage,
                                "simulated_ram_mb": tgt_node.simulated_memory_mb,
                                "telemetry": telemetry
                            },
                            severity="HIGH"
                        )
                    )
                else:
                    step_events.append(
                        event_bus.emit(
                            event_type=EventType.INFECTION_FAILED,
                            source_node=src_node.node_id,
                            target_node=tgt_node.node_id,
                            details={"reason": reason, "telemetry": telemetry},
                            severity="INFO"
                        )
                    )

        return step_events

    def get_simulated_resource_aggregates(self, network: NetworkManager) -> Tuple[float, float]:
        """
        Calculates aggregate simulated CPU (%) and RAM (MB) across all virtual nodes.
        Clearly distinct from the host machine's actual hardware metrics!
        """
        nodes = network.get_all_nodes().values()
        if not nodes:
            return 0.0, 0.0

        total_cpu = sum(n.simulated_cpu_usage for n in nodes)
        total_ram = sum(n.simulated_memory_mb for n in nodes)
        avg_cpu = round(total_cpu / len(nodes), 1)
        return avg_cpu, round(total_ram, 1)
