import pytest
from fastapi.testclient import TestClient
from backend.main import app, sim_controller
from backend.models.simulation_state import SimulationStatus

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_state():
    sim_controller.reset()
    yield
    sim_controller.reset()

def test_get_status():
    response = client.get("/api/simulation/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "IDLE"
    assert data["metrics"]["total_nodes"] == 200

def test_get_network_nodes():
    response = client.get("/api/network/nodes")
    assert response.status_code == 200
    nodes = response.json()
    assert len(nodes) == 200
    assert "NODE-001" in nodes

def test_get_topology():
    response = client.get("/api/network/topology")
    assert response.status_code == 200
    data = response.json()
    assert data["node_count"] == 200
    assert len(data["nodes"]) == 200
    assert len(data["edges"]) > 0
    assert "x" in data["nodes"][0]
    assert "y" in data["nodes"][0]

def test_simulation_lifecycle_api():
    # Start
    start_resp = client.post("/api/simulation/start", json={"patient_zero_id": "NODE-001"})
    assert start_resp.status_code == 200
    assert start_resp.json()["status"] == "RUNNING"
    assert sim_controller.status == SimulationStatus.RUNNING

    # Pause
    pause_resp = client.post("/api/simulation/pause")
    assert pause_resp.status_code == 200
    assert pause_resp.json()["status"] == "PAUSED"
    assert sim_controller.status == SimulationStatus.PAUSED

    # Resume
    resume_resp = client.post("/api/simulation/resume")
    assert resume_resp.status_code == 200
    assert resume_resp.json()["status"] == "RUNNING"

    # Stop
    stop_resp = client.post("/api/simulation/stop")
    assert stop_resp.status_code == 200
    assert stop_resp.json()["status"] == "STOPPED"

    # Reset
    reset_resp = client.post("/api/simulation/reset")
    assert reset_resp.status_code == 200
    assert reset_resp.json()["status"] == "IDLE"

def test_containment_api():
    client.post("/api/simulation/start", json={"patient_zero_id": "NODE-001"})
    
    # Isolate single node
    iso_resp = client.post("/api/containment/isolate", json={"node_id": "NODE-005"})
    assert iso_resp.status_code == 200
    
    node_resp = client.get("/api/network/node/NODE-005")
    assert node_resp.json()["is_isolated"] is True

    # Isolate all infected
    iso_all_resp = client.post("/api/containment/isolate-all")
    assert iso_all_resp.status_code == 200
    assert iso_all_resp.json()["isolated_count"] >= 1

    # Recover single node
    rec_resp = client.post("/api/containment/recover", json={"node_id": "NODE-005"})
    assert rec_resp.status_code == 200
    recovered_node = client.get("/api/network/node/NODE-005").json()
    assert recovered_node["is_isolated"] is False
    assert recovered_node["state"] == "RECOVERED"

def test_metrics_and_events_api():
    client.post("/api/simulation/start", json={"patient_zero_id": "NODE-001"})
    
    # Check metrics endpoint
    metrics_resp = client.get("/api/metrics")
    assert metrics_resp.status_code == 200
    mdata = metrics_resp.json()
    assert "current" in mdata
    assert "hardware" in mdata
    assert "history" in mdata

    # Check events endpoint
    events_resp = client.get("/api/events")
    assert events_resp.status_code == 200
    assert len(events_resp.json()) >= 1
