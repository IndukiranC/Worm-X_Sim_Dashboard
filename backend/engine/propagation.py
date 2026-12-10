import random
import hashlib
from typing import Tuple, Dict, Any
from backend.models.node import VirtualNode, NodeState

class PropagationEngine:
    """
    Simulates worm propagation attempts across virtual topology edges.
    Completely contained: no real network connections or packets are generated.
    """
    def __init__(self, base_probability: float = 0.65, seed: int = 42):
        self.base_probability = base_probability
        self.seed = seed
        self._rng = random.Random(seed)
        self.total_attempts = 0
        self.successful_infections = 0
        self.failed_infections = 0

    def set_seed(self, seed: int) -> None:
        self.seed = seed
        self._rng = random.Random(seed)

    def calculate_success_probability(self, source: VirtualNode, target: VirtualNode) -> float:
        """
        Calculates effective simulated infection probability based on:
        - Base user-configured probability.
        - Target node simulated vulnerability score (0.3 - 0.95).
        - Simulated high-risk exposed port presence (e.g. SMB 445, RPC 135).
        - Isolation status (Strict 0.0 if target is isolated or not healthy).
        """
        if target.is_isolated or target.state != NodeState.HEALTHY:
            return 0.0
        
        # Base factor
        prob = self.base_probability * target.vulnerability_score

        # Simulated service exploit vector bonus
        high_risk_ports = {445: 0.15, 135: 0.10, 3389: 0.05}
        for port, bonus in high_risk_ports.items():
            if port in target.open_ports:
                prob += bonus
                break  # Apply primary matching port

        # Clamp between 0.05 and 0.98
        return max(0.05, min(0.98, prob))

    def evaluate_propagation(self, source: VirtualNode, target: VirtualNode) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Simulates an edge-based propagation attempt from source to target.
        Returns:
            success (bool): whether the virtual infection succeeded.
            reason (str): human-readable diagnostic reason.
            telemetry (dict): simulated forensic payload details.
        """
        self.total_attempts += 1

        # Strict containment enforcement: isolated nodes cannot be infected or spread
        if source.is_isolated:
            self.failed_infections += 1
            return False, "Source node is isolated; propagation blocked", {"status": "BLOCKED_CONTAINMENT"}

        if target.is_isolated:
            self.failed_infections += 1
            return False, "Target node is isolated from network; infection rejected", {"status": "BLOCKED_CONTAINMENT"}

        if target.state != NodeState.HEALTHY:
            self.failed_infections += 1
            return False, f"Target node is already in state {target.state.value}", {"status": "ALREADY_INFECTED_OR_IMMUNE"}

        eff_prob = self.calculate_success_probability(source, target)
        roll = self._rng.random()

        # Simulated synthetic payload signature
        sim_payload_hash = hashlib.sha256(f"WORM-X-SIM-{source.node_id}->{target.node_id}-{self.total_attempts}".encode()).hexdigest()[:16].upper()
        sim_port = self._rng.choice(target.open_ports) if target.open_ports else 445

        telemetry = {
            "simulated_target_ip": target.ip_address,
            "simulated_port": sim_port,
            "simulated_exploit_vector": f"VULN-SIM-{sim_port}",
            "simulated_payload_hash": f"SIG-{sim_payload_hash}",
            "effective_probability": round(eff_prob, 3),
            "random_roll": round(roll, 3),
            "simulated_latency_ms": round(self._rng.uniform(4.0, 18.0), 1)
        }

        if roll <= eff_prob:
            self.successful_infections += 1
            return True, "Simulated vulnerability exploited successfully", telemetry
        else:
            self.failed_infections += 1
            return False, "Simulated target defenses resisted propagation attempt", telemetry

    def reset_stats(self) -> None:
        self.total_attempts = 0
        self.successful_infections = 0
        self.failed_infections = 0
