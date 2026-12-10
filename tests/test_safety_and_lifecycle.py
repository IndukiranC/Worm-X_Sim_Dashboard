import pytest
import time
import socket
from unittest.mock import patch
from backend.engine.simulation import SimulationController
from backend.models.simulation_state import SimulationStatus, SimulationConfig
from backend.monitoring.resource_monitor import ResourceMonitor

def test_emergency_stop_halts_simulation():
    sim = SimulationController(config=SimulationConfig(node_count=200, topology="random", seed=42))
    sim.start(patient_zero_id="NODE-001")
    assert sim.status == SimulationStatus.RUNNING

    # Trigger emergency stop
    sim.emergency_stop(reason="Test Safety Tripwire")
    assert sim.status == SimulationStatus.TERMINATED
    assert sim._stop_requested is True

def test_resource_limits_enforced():
    # Configure a monitor with a low emergency threshold
    mon = ResourceMonitor(max_cpu_budget_percent=10.0, max_memory_budget_mb=100.0, emergency_threshold_percent=5.0)
    
    triggered_reasons = []
    mon.on_emergency_shutdown = lambda r: triggered_reasons.append(r)

    # Mock high system CPU to test threshold enforcement
    with patch("psutil.cpu_percent", return_value=95.0):
        metrics = mon.get_actual_metrics()
        assert metrics["emergency_triggered"] is True
        assert len(triggered_reasons) == 1
        assert "exceeded" in triggered_reasons[0].lower()

def test_pause_and_resume_behavior():
    sim = SimulationController(config=SimulationConfig(node_count=200, topology="random", seed=42))
    sim.start(patient_zero_id="NODE-001")
    assert sim.status == SimulationStatus.RUNNING

    # Pause
    assert sim.pause() is True
    assert sim.status == SimulationStatus.PAUSED

    # Resume
    assert sim.resume() is True
    assert sim.status == SimulationStatus.RUNNING

    sim.stop()
    assert sim.status == SimulationStatus.STOPPED

def test_no_real_outbound_network_connections_in_simulation():
    """Verifies that running simulation steps makes zero real outbound network connections."""
    sim = SimulationController(config=SimulationConfig(node_count=200, topology="random", seed=42))
    sim.start(patient_zero_id="NODE-001")

    # Spy on socket.socket.connect
    connect_called = False
    original_connect = socket.socket.connect

    def forbidden_connect(*args, **kwargs):
        nonlocal connect_called
        connect_called = True
        raise RuntimeError("Forbidden outbound connection attempt!")

    with patch.object(socket.socket, "connect", forbidden_connect):
        # Step propagation multiple times
        for _ in range(3):
            events = sim.worm.execute_propagation_step(sim.network, sim.propagation, sim.event_bus)
            for ev in events:
                sim.detection.evaluate_event(ev, sim.network.get_all_nodes())

    sim.stop()
    assert connect_called is False
