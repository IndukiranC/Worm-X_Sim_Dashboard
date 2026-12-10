# WORM-X: Realistic Computer Worm Behaviour Simulator & Cybersecurity Monitoring Platform

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red.svg)](https://streamlit.io)
[![Tests](https://img.shields.io/badge/Tests-27%20Passed-brightgreen.svg)](tests/)
[![Security](https://img.shields.io/badge/Safety-Strict%20Sandbox%20%26%20Localhost%20Only-blueviolet.svg)](#strict-safety-guarantees)

**WORM-X** is an enterprise-grade cybersecurity simulation, anomaly detection, and incident response platform. It models the lifecycle, observable characteristics, and lateral propagation dynamics of a computer worm across a virtual network of 200 devices in a safe, local-only discrete-event environment.

---

## 🔒 STRICT SAFETY GUARANTEES

WORM-X is built strictly for **cybersecurity education, defensive research, and incident response training**.

- **No Malware or Exploit Code**: Never contains self-replicating executables, exploit binaries, shellcode, or payload delivery mechanisms.
- **Localhost Bound**: The backend binds exclusively to `127.0.0.1`.
- **Zero Outbound Sockets**: No raw sockets, port scans, or network connections are made outside the application memory space.
- **Hardware Protection**: Uses `psutil` to monitor actual laptop/host CPU and memory usage, applying backpressure and triggering automated emergency shutdown if thresholds are reached.
- **Distinct Metrics**: Clearly separates **actual physical host hardware consumption** from **simulated virtual device consumption**.

---

## 🏗️ SYSTEM ARCHITECTURE

```
WORM-X/
│
├── backend/
│   ├── main.py                     # FastAPI REST API & WebSocket server
│   ├── config.py                   # Global configuration & safety bounds
│   ├── engine/
│   │   ├── simulation.py           # Master simulation orchestrator
│   │   ├── worm_engine.py          # Worm lifecycle & Patient Zero logic
│   │   ├── network.py              # 200-node virtual topology generator (NetworkX)
│   │   ├── propagation.py          # Probabilistic edge infection evaluator
│   │   └── events.py               # Async bounded event bus & subscriber hub
│   ├── security/
│   │   ├── detection.py            # Rule-based & ML Isolation Forest anomaly detector
│   │   ├── containment.py          # Authoritative device quarantine & recovery
│   │   └── audit.py                # Forensic security action audit trail
│   ├── monitoring/
│   │   ├── resource_monitor.py     # Hardware telemetry (psutil) & safety governor
│   │   └── metrics.py              # Time-series metrics buffer
│   ├── models/
│   │   ├── node.py                 # VirtualNode & NodeState enums
│   │   ├── event.py                # SimulationEvent & EventType
│   │   └── simulation_state.py     # SimulationMetrics, Config, Alert
│   └── storage/
│       ├── database.py             # SQLite persistence engine (data/wormx.db)
│       └── history.py              # Forensics report exporter (CSV & JSON)
│
├── dashboard/                      # Cyberpunk SOC Web Platform
│   ├── app.py                      # Multi-page Streamlit SOC dashboard
│   ├── pages/                      # SOC navigation views
│   └── components/
│       ├── metrics.py              # Custom neon stat cards & badges
│       └── charts.py               # Plotly network graph & telemetry plots
│
├── terminal/                       # Rich Terminal CLI
│   └── cli.py                      # Interactive terminal console
│
├── tests/                          # Automated Pytest Suite
│   ├── test_network.py             # 200-node topology & state tests
│   ├── test_propagation.py         # Propagation & quarantine tests
│   ├── test_detection.py           # Threat alert rules tests
│   ├── test_containment.py         # Isolation & recovery tests
│   ├── test_api.py                 # REST API endpoints & lifecycle tests
│   └── test_safety_and_lifecycle.py# Safety bounds & network isolation tests
│
├── data/
│   └── wormx.db                    # SQLite database
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment configuration template
└── run.py                          # Master multi-service launcher
```

---

## ⚡ QUICKSTART & DEPLOYMENT (WINDOWS 10 / 11)

### 1. Prerequisites
- Python 3.11, 3.12, or 3.13 installed.
- Git (optional).

### 2. Install Dependencies
Open PowerShell or Command Prompt in the project folder:
```powershell
pip install -r requirements.txt
```

### 3. Run WORM-X
WORM-X provides a unified master launcher `run.py`:

#### Option A: Launch Full SOC Platform (Backend + Web Dashboard)
```powershell
python run.py --all
```
*Automatically starts the backend at `http://127.0.0.1:8000` and opens the Streamlit SOC Dashboard at `http://127.0.0.1:8501`.*

#### Option B: Launch Individual Services
- **Backend Only**:
  ```powershell
  python run.py --backend
  ```
- **Web Dashboard Only**:
  ```powershell
  python run.py --dashboard
  ```
- **Terminal CLI**:
  ```powershell
  python run.py --terminal
  ```
- **Run Full Automated Test Suite**:
  ```powershell
  python run.py --test
  ```

---

## 🖥️ INTERFACES

### 1. Streamlit SOC Web Dashboard (Port 8501)
Features 6 dedicated cybersecurity operations pages:
- **PAGE 1 — OVERVIEW**: Device counts (Healthy, Infected, Detected, Isolated), real-time infection curve, actual host CPU/RAM vs simulated, and live event ticker.
- **PAGE 2 — NETWORK VISUALIZATION**: Interactive 2D Plotly graph of the 200 virtual devices. Hover to inspect simulated IP, OS, simulated CPU/RAM, and open ports. Select nodes to quarantine or disinfect directly.
- **PAGE 3 — RESOURCE MONITOR**: Side-by-side time-series comparisons of actual host process CPU/RAM (via `psutil`) vs virtual simulated workload.
- **PAGE 4 — DETECTION CENTER**: Real-time display of threat alerts categorized by severity (CRITICAL, HIGH, MEDIUM, LOW, INFO) with detection rule signatures and incident remediation steps.
- **PAGE 5 — CONTAINMENT CENTER**: Defensive command center to quarantine individual devices, mass-quarantine all infected nodes simultaneously, disinfect systems, or trigger emergency halts.
- **PAGE 6 — EVENT LOGS**: Searchable and filterable forensic timeline of all propagation attempts, infections, alerts, and quarantine actions with one-click **CSV** and **JSON** exports.

### 2. Rich Terminal Interface
Connects to the same authoritative backend over REST and WebSockets:
```
WORM-X> help
WORM-X> status
WORM-X> start NODE-001
WORM-X> nodes infected
WORM-X> detect
WORM-X> isolate NODE-015
WORM-X> isolate-all
WORM-X> recover NODE-015
WORM-X> metrics
WORM-X> logs 20
WORM-X> pause
WORM-X> resume
WORM-X> stop
WORM-X> reset
```

---

## 🌐 TOPOLOGIES & WORM DYNAMICS

1. **Topologies**:
   - `random`: Small-world Watts-Strogatz network with high clustering and short characteristic path lengths.
   - `mesh`: Dense high-degree network modeling interconnected enterprise subnets.
   - `hub_and_spoke`: Scale-free Barabási-Albert model with core distribution switches/domain controllers and leaf spoke endpoints.
2. **Deterministic Detection Rules**:
   - `SIG-RULE-001 (EXPONENTIAL_SPREAD_BURST)`: Triggers when infection velocity spikes (> 4 infections in < 2s).
   - `SIG-RULE-002 (LATERAL_MOVEMENT_SWARM)`: Triggers when a host initiates aggressive lateral scans (> 5 neighbors).
   - `SIG-RULE-003 (COMPUTE_ANOMALY_SPIKE)`: Flags virtual nodes exhibiting abnormal CPU consumption (>= 65%).
   - `SIG-RULE-004 (CONTAINMENT_BOUNDARY_VIOLATION)`: Detects attempted communication to or from quarantined devices.
   - `ML-ANOMALY-001 (ISOLATION_FOREST_DEVIATION)`: Multi-dimensional statistical outlier detection.

---

## 🧪 AUTOMATED TESTS

Execute all 27 unit, integration, and safety tests:
```powershell
pytest -v
```
Tests verify:
- Exactly 200 nodes generated per network.
- Unique node IDs (`NODE-001` through `NODE-200`) and private simulated IPs.
- Valid node state transitions (`HEALTHY`, `INFECTED`, `DETECTED`, `ISOLATED`, `RECOVERED`).
- Patient Zero initialization and telemetry boost.
- Propagation strictly follows graph topology.
- Isolated nodes cannot be infected or spread to others.
- Duplicate infections are prevented.
- Threat detection rules fire reliably.
- Emergency shutdown immediately halts the simulation loop.
- Pause and resume operate without loss of state.
- Physical hardware limits are strictly monitored.
- Zero outbound real network connections are created.
