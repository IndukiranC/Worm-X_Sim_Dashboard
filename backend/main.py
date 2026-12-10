import asyncio
import json
import time
from typing import List, Dict, Optional, Any
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field

from backend.config import settings
from backend.models.node import NodeState, VirtualNode
from backend.models.event import SimulationEvent, EventType
from backend.models.simulation_state import (
    SimulationStatus,
    SimulationConfig,
    SimulationMetrics,
    Alert
)
from backend.engine.simulation import SimulationController

# Global Authoritative Simulation Controller
sim_controller = SimulationController()

class ConnectionManager:
    """Manages live WebSocket subscriptions for SOC dashboards and clients."""
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: Dict[str, Any]):
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception:
                self.disconnect(connection)

ws_manager = ConnectionManager()

# Background WebSocket telemetry broadcast task
broadcast_task: Optional[asyncio.Task] = None

async def telemetry_broadcaster():
    """Streams live metrics and state updates to WebSocket subscribers at ~3Hz."""
    while True:
        try:
            if ws_manager.active_connections:
                metrics = sim_controller.get_metrics()
                await ws_manager.broadcast({
                    "type": "METRICS_UPDATE",
                    "status": sim_controller.status.value,
                    "session_id": sim_controller.session_id,
                    "metrics": metrics.model_dump(),
                    "timestamp": time.time()
                })
        except Exception:
            pass
        await asyncio.sleep(0.35)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Register event bus listener for instant websocket alerts/events
    def on_event(ev: SimulationEvent):
        if ws_manager.active_connections:
            asyncio.create_task(ws_manager.broadcast({
                "type": "EVENT_EMITTED",
                "event": ev.model_dump()
            }))
    
    sim_controller.event_bus.subscribe(on_event)
    global broadcast_task
    broadcast_task = asyncio.create_task(telemetry_broadcaster())
    yield
    # Shutdown
    if broadcast_task:
        broadcast_task.cancel()
    if sim_controller.status == SimulationStatus.RUNNING:
        sim_controller.stop()

app = FastAPI(
    title="WORM-X Master Simulation Backend",
    description="Deterministic Cybersecurity Simulation & Threat Monitoring API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS setup strictly for local dashboard & terminal
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Request / Response Models ---
class StartRequest(BaseModel):
    patient_zero_id: Optional[str] = None

class IsolateRequest(BaseModel):
    node_id: str
    operator: str = "SOC_OPERATOR"
    reason: str = "Manual Quarantine"

class RecoverRequest(BaseModel):
    node_id: str
    operator: str = "SOC_OPERATOR"

class ConfigUpdateRequest(BaseModel):
    node_count: Optional[int] = Field(None, ge=10, le=500)
    topology: Optional[str] = None
    propagation_probability: Optional[float] = Field(None, ge=0.01, le=1.0)
    simulation_speed: Optional[float] = Field(None, ge=0.1, le=5.0)
    seed: Optional[int] = None
    patient_zero_id: Optional[str] = None
    max_cpu_budget_percent: Optional[float] = Field(None, ge=5.0, le=95.0)
    max_memory_budget_mb: Optional[float] = Field(None, ge=128.0, le=4096.0)

class EmergencyStopRequest(BaseModel):
    reason: str = "Operator Triggered Emergency Shutdown"

# --- Simulation Control Endpoints ---

@app.post("/api/simulation/start")
async def start_simulation(req: StartRequest = StartRequest()):
    success = sim_controller.start(patient_zero_id=req.patient_zero_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot start simulation in status: {sim_controller.status.value}"
        )
    return {
        "status": sim_controller.status.value,
        "session_id": sim_controller.session_id,
        "patient_zero": sim_controller.worm.patient_zero_id,
        "message": "Simulation started successfully."
    }

@app.post("/api/simulation/pause")
async def pause_simulation():
    success = sim_controller.pause()
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot pause simulation in status: {sim_controller.status.value}"
        )
    return {"status": sim_controller.status.value, "message": "Simulation paused."}

@app.post("/api/simulation/resume")
async def resume_simulation():
    success = sim_controller.resume()
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot resume simulation in status: {sim_controller.status.value}"
        )
    return {"status": sim_controller.status.value, "message": "Simulation resumed."}

@app.post("/api/simulation/stop")
async def stop_simulation():
    success = sim_controller.stop()
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot stop simulation in status: {sim_controller.status.value}"
        )
    return {"status": sim_controller.status.value, "message": "Simulation stopped."}

@app.post("/api/simulation/reset")
async def reset_simulation():
    sim_controller.reset()
    return {
        "status": sim_controller.status.value,
        "message": "Simulation reset back to pristine initial state."
    }

@app.post("/api/simulation/emergency-stop")
async def emergency_stop(req: EmergencyStopRequest = EmergencyStopRequest()):
    sim_controller.emergency_stop(reason=req.reason)
    return {
        "status": sim_controller.status.value,
        "message": f"EMERGENCY SHUTDOWN EXECUTED: {req.reason}"
    }

@app.get("/api/simulation/status")
async def get_simulation_status():
    return {
        "status": sim_controller.status.value,
        "session_id": sim_controller.session_id,
        "elapsed_seconds": sim_controller.elapsed_seconds,
        "patient_zero_id": sim_controller.worm.patient_zero_id,
        "config": sim_controller.config.model_dump(),
        "metrics": sim_controller.get_metrics().model_dump()
    }

@app.post("/api/simulation/config")
async def update_configuration(req: ConfigUpdateRequest):
    update_data = {k: v for k, v in req.model_dump().items() if v is not None}
    sim_controller.update_config(update_data)
    return {
        "message": "Configuration updated successfully.",
        "config": sim_controller.config.model_dump()
    }

# --- Network & Nodes Endpoints ---

@app.get("/api/network/nodes")
async def get_all_nodes():
    nodes = sim_controller.network.get_all_nodes()
    return {nid: n.model_dump() for nid, n in nodes.items()}

@app.get("/api/network/node/{node_id}")
async def get_node(node_id: str):
    node = sim_controller.network.get_node(node_id)
    if not node:
        raise HTTPException(status_code=404, detail=f"Node {node_id} not found")
    return node.model_dump()

@app.get("/api/network/topology")
async def get_topology():
    """Returns nodes, positions, and edge lists for graph rendering."""
    nodes = sim_controller.network.get_all_nodes()
    positions = sim_controller.network.positions
    edges = list(sim_controller.network.graph.edges())

    node_data = []
    for nid, node in nodes.items():
        pos = positions.get(nid, {"x": 0.0, "y": 0.0})
        node_data.append({
            "id": nid,
            "ip": node.ip_address,
            "state": node.state.value,
            "is_isolated": node.is_isolated,
            "is_patient_zero": node.is_patient_zero,
            "sim_cpu": node.simulated_cpu_usage,
            "sim_ram": node.simulated_memory_mb,
            "open_ports": node.open_ports,
            "x": pos["x"],
            "y": pos["y"]
        })

    return {
        "node_count": len(nodes),
        "topology": sim_controller.network.topology,
        "nodes": node_data,
        "edges": [{"source": u, "target": v} for u, v in edges]
    }

# --- Detection Endpoints ---

@app.get("/api/detection/alerts")
async def get_alerts(limit: int = 50, min_severity: Optional[str] = None):
    alerts = sim_controller.detection.get_alerts(limit=limit, min_severity=min_severity)
    return [a.model_dump() for a in alerts]

# --- Containment Endpoints ---

@app.post("/api/containment/isolate")
async def isolate_node(req: IsolateRequest):
    success = sim_controller.containment.isolate_node(
        node_id=req.node_id,
        operator=req.operator,
        reason=req.reason
    )
    if not success:
        raise HTTPException(status_code=404, detail=f"Node {req.node_id} could not be isolated")
    return {"message": f"Node {req.node_id} successfully isolated."}

@app.post("/api/containment/isolate-all")
async def isolate_all(operator: str = "SOC_OPERATOR"):
    count = sim_controller.containment.isolate_all_infected(operator=operator)
    return {
        "isolated_count": count,
        "message": f"Quarantine enforced across {count} infected devices."
    }

@app.post("/api/containment/recover")
async def recover_node(req: RecoverRequest):
    success = sim_controller.containment.recover_node(
        node_id=req.node_id,
        operator=req.operator
    )
    if not success:
        raise HTTPException(status_code=404, detail=f"Node {req.node_id} could not be recovered")
    return {"message": f"Node {req.node_id} recovered and restored to network."}

# --- Monitoring & Metrics Endpoints ---

@app.get("/api/metrics")
async def get_metrics():
    current = sim_controller.get_metrics()
    time_series = sim_controller.metrics_collector.get_time_series()
    actual_hw = sim_controller.monitor.get_actual_metrics()
    return {
        "current": current.model_dump(),
        "hardware": actual_hw,
        "history": time_series
    }

# --- Event Logs Endpoints ---

@app.get("/api/events")
async def get_events(
    limit: int = 100,
    event_type: Optional[str] = None,
    node_id: Optional[str] = None,
    min_severity: Optional[str] = None
):
    ev_type_enum = None
    if event_type:
        try:
            ev_type_enum = EventType(event_type)
        except ValueError:
            pass
    events = sim_controller.event_bus.get_history(
        limit=limit,
        event_type=ev_type_enum,
        node_id=node_id,
        min_severity=min_severity
    )
    return [e.model_dump() for e in events]

# --- Forensics & Export Endpoints ---

@app.get("/api/forensics/report/{session_id}")
async def get_forensics_report(session_id: str):
    report = sim_controller.db.get_session_report(session_id)
    if not report:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found in database")
    return report

@app.get("/api/forensics/export/json/{session_id}")
async def export_json(session_id: str):
    json_data = sim_controller.forensics.export_session_json(session_id)
    return JSONResponse(
        content=json.loads(json_data),
        headers={"Content-Disposition": f"attachment; filename=wormx_forensics_{session_id}.json"}
    )

@app.get("/api/forensics/export/csv/{session_id}")
async def export_csv(session_id: str):
    csv_data = sim_controller.forensics.export_events_csv(session_id)
    return PlainTextResponse(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=wormx_events_{session_id}.csv"}
    )

# --- WebSocket Endpoint ---

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        # Send initial state snapshot upon connection
        await websocket.send_json({
            "type": "INITIAL_SNAPSHOT",
            "status": sim_controller.status.value,
            "session_id": sim_controller.session_id,
            "metrics": sim_controller.get_metrics().model_dump()
        })
        while True:
            # Keep alive and listen for client requests (e.g. ping/pong)
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
