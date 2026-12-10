import time
from typing import Dict, List, Optional, Any
from backend.models.node import VirtualNode, NodeState
from backend.models.event import SimulationEvent, EventType
from backend.engine.network import NetworkManager
from backend.engine.events import EventBus
from backend.security.audit import AuditLogger

class ContainmentEngine:
    """
    Authoritative defense control system.
    Enforces device isolation, mass quarantine, recovery, and emergency shutdown.
    """
    def __init__(self, network: NetworkManager, event_bus: EventBus, audit_logger: AuditLogger):
        self.network = network
        self.event_bus = event_bus
        self.audit = audit_logger
        self.total_containment_actions = 0

    def isolate_node(self, node_id: str, operator: str = "SOC_OPERATOR", reason: str = "Host quarantine") -> bool:
        """
        Quarantines a virtual node. Disconnects it logically from all communication channels.
        Authoritative: updates backend node state and graph isolation flag.
        """
        node = self.network.get_node(node_id)
        if not node:
            self.audit.log(action="ISOLATE_NODE", target_node=node_id, operator=operator, 
                           details={"error": "Node not found"}, status="FAILED")
            return False

        if node.is_isolated:
            return True  # Already isolated

        self.network.isolate_node(node_id)
        node.isolation_timestamp = time.time()
        self.total_containment_actions += 1

        self.audit.log(action="ISOLATE_NODE", target_node=node_id, operator=operator, 
                       details={"reason": reason, "previous_state": node.state.value})

        self.event_bus.emit(
            event_type=EventType.NODE_ISOLATED,
            source_node=None,
            target_node=node_id,
            details={"operator": operator, "reason": reason},
            severity="HIGH"
        )
        return True

    def isolate_all_infected(self, operator: str = "SOC_OPERATOR") -> int:
        """
        Simultaneously quarantines all virtual nodes currently in INFECTED or DETECTED states.
        """
        nodes = self.network.get_all_nodes()
        target_ids = [
            nid for nid, node in nodes.items()
            if node.state in (NodeState.INFECTED, NodeState.DETECTED) and not node.is_isolated
        ]

        for nid in target_ids:
            self.network.isolate_node(nid)
            nodes[nid].isolation_timestamp = time.time()

        count = len(target_ids)
        self.total_containment_actions += count

        self.audit.log(action="ISOLATE_ALL_INFECTED", operator=operator, 
                       details={"isolated_nodes": target_ids, "count": count})

        self.event_bus.emit(
            event_type=EventType.ISOLATE_ALL,
            source_node=None,
            target_node=None,
            details={"operator": operator, "count": count, "isolated_nodes": target_ids},
            severity="CRITICAL"
        )
        return count

    def recover_node(self, node_id: str, operator: str = "SOC_OPERATOR") -> bool:
        """
        Removes worm artifact from virtual node, restores nominal baseline resources,
        and reconnects device to virtual network.
        """
        node = self.network.get_node(node_id)
        if not node:
            return False

        self.network.recover_node(node_id)
        node.recovered_timestamp = time.time()
        self.total_containment_actions += 1

        self.audit.log(action="RECOVER_NODE", target_node=node_id, operator=operator, 
                       details={"reconnected": True})

        self.event_bus.emit(
            event_type=EventType.NODE_RECOVERED,
            source_node=None,
            target_node=node_id,
            details={"operator": operator},
            severity="INFO"
        )
        return True

    def reset(self) -> None:
        self.total_containment_actions = 0
