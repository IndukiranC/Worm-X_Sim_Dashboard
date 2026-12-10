import streamlit as st
import requests
import json
import time
from typing import Dict, Any, List, Optional

from dashboard.components.metrics import render_stat_card, render_cyber_badge
from dashboard.components.charts import (
    create_network_graph,
    create_resource_timeline_chart,
    create_ram_timeline_chart,
    create_infection_spread_chart
)

API_BASE = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="WORM-X // CYBERSECURITY SOC SIMULATOR",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Cyberpunk SOC CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Fira Code', 'Courier New', monospace !important;
        background-color: #050505 !important;
        color: #e0e0e0 !important;
    }
    
    /* Main container background */
    .stApp {
        background-color: #050505;
    }
    
    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #0b0b0b !important;
        border-right: 1px solid #1f1f1f;
    }
    
    /* Buttons */
    .stButton>button {
        font-family: 'Fira Code', monospace !important;
        font-weight: 700;
        border-radius: 4px;
        border: 1px solid #333333;
        background-color: #121212;
        color: #00E5FF;
        transition: all 0.2s ease-in-out;
    }
    .stButton>button:hover {
        border-color: #00FF41;
        color: #00FF41;
        box-shadow: 0 0 10px rgba(0, 255, 65, 0.3);
    }
    
    /* Data tables */
    div[data-testid="stDataFrame"] {
        border: 1px solid #222222;
        border-radius: 4px;
        background-color: #0c0c0c;
    }
</style>
""", unsafe_allow_html=True)

# Helper API functions
def api_get(endpoint: str, params: Optional[dict] = None) -> Optional[Any]:
    try:
        r = requests.get(f"{API_BASE}{endpoint}", params=params, timeout=2.0)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None

def api_post(endpoint: str, json_data: Optional[dict] = None) -> Optional[Any]:
    try:
        r = requests.post(f"{API_BASE}{endpoint}", json=json_data or {}, timeout=3.0)
        if r.status_code == 200:
            return r.json()
        elif r.status_code == 400:
            st.error(r.json().get("detail", "Operation failed"))
    except Exception as e:
        st.error(f"Backend communication error: {e}")
    return None

# Fetch current status & metrics
status_data = api_get("/api/simulation/status")
backend_alive = status_data is not None

# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.markdown("""
    <div style="text-align: center; padding: 10px 0 15px 0;">
        <div style="font-size: 1.6rem; font-weight: 900; color: #00FF41; letter-spacing: 2px;">WORM-X</div>
        <div style="font-size: 0.72rem; color: #00E5FF; letter-spacing: 1.5px;">WORM BEHAVIOUR SIMULATOR</div>
        <div style="font-size: 0.65rem; color: #666666; margin-top: 3px;">BOUND TO 127.0.0.1 // LOCAL SANDBOX</div>
    </div>
    """, unsafe_allow_html=True)

    if not backend_alive:
        st.error("⚠️ Backend API Offline (127.0.0.1:8000)")
        st.info("Start backend via: `python run.py --backend`")
        st.stop()

    curr_status = status_data.get("status", "IDLE")
    status_color = "#00FF41" if curr_status == "RUNNING" else ("#FF003C" if curr_status in ("STOPPED", "TERMINATED") else "#00E5FF")
    
    st.markdown(f"""
    <div style="background-color: #121212; border: 1px solid #222222; border-left: 4px solid {status_color}; padding: 8px 12px; border-radius: 4px; margin-bottom: 15px;">
        <span style="font-size: 0.75rem; color: #888888;">SIMULATION STATE:</span>
        <span style="float: right; font-weight: 800; color: {status_color};">{curr_status}</span>
    </div>
    """, unsafe_allow_html=True)

    # Master Execution Buttons
    col1, col2 = st.columns(2)
    with col1:
        if curr_status != "RUNNING":
            if st.button("▶ START", use_container_width=True):
                api_post("/api/simulation/start")
                st.rerun()
        else:
            if st.button("⏸ PAUSE", use_container_width=True):
                api_post("/api/simulation/pause")
                st.rerun()

    with col2:
        if curr_status == "PAUSED":
            if st.button("▶ RESUME", use_container_width=True):
                api_post("/api/simulation/resume")
                st.rerun()
        else:
            if st.button("⏹ STOP", use_container_width=True):
                api_post("/api/simulation/stop")
                st.rerun()

    col3, col4 = st.columns(2)
    with col3:
        if st.button("🔄 RESET", use_container_width=True):
            api_post("/api/simulation/reset")
            st.rerun()
    with col4:
        if st.button("🚨 EMERGENCY", use_container_width=True):
            api_post("/api/simulation/emergency-stop")
            st.rerun()

    st.markdown("---")
    
    # Navigation Radio
    page = st.radio(
        "NAVIGATION",
        [
            "1. Overview",
            "2. Network Visualization",
            "3. Resource Monitor",
            "4. Detection Center",
            "5. Containment Center",
            "6. Event Logs"
        ],
        label_visibility="collapsed"
    )

    st.markdown("---")
    st.markdown("<div style='font-size: 0.8rem; font-weight: 700; color: #00E5FF;'>SIMULATION CONFIGURATION</div>", unsafe_allow_html=True)
    
    config = status_data.get("config", {})
    speed = st.slider("Simulation Speed", min_value=0.2, max_value=4.0, value=float(config.get("simulation_speed", 1.0)), step=0.2)
    if speed != config.get("simulation_speed"):
        api_post("/api/simulation/config", {"simulation_speed": speed})

    if curr_status == "IDLE":
        topo = st.selectbox("Network Topology", ["random", "mesh", "hub_and_spoke"], index=["random", "mesh", "hub_and_spoke"].index(config.get("topology", "random")))
        prob = st.slider("Propagation Probability", min_value=0.1, max_value=0.95, value=float(config.get("propagation_probability", 0.65)), step=0.05)
        seed = st.number_input("Random Seed", value=int(config.get("seed", 42)), step=1)
        
        if topo != config.get("topology") or prob != config.get("propagation_probability") or seed != config.get("seed"):
            if st.button("Apply Config", use_container_width=True):
                api_post("/api/simulation/config", {
                    "topology": topo,
                    "propagation_probability": prob,
                    "seed": seed
                })
                st.rerun()

    st.markdown("---")
    auto_refresh = st.checkbox("Live Auto-Refresh (1.0s)", value=(curr_status == "RUNNING"))
    if auto_refresh:
        time.sleep(1.0)
        st.rerun()

# --- PAGE ROUTING ---

metrics = status_data.get("metrics", {})

if page == "1. Overview":
    st.markdown("### 📊 SECURITY OPERATIONS CENTER — OVERVIEW")
    
    # Row 1: Key Metrics Cards
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(render_stat_card("TOTAL DEVICES", str(metrics.get("total_nodes", 200)), "Virtual Sandbox", "#00E5FF"), unsafe_allow_html=True)
    with c2:
        st.markdown(render_stat_card("INFECTED", str(metrics.get("infected_count", 0)), f"{metrics.get('infection_percentage', 0.0)}% compromised", "#FF003C"), unsafe_allow_html=True)
    with c3:
        st.markdown(render_stat_card("DETECTED", str(metrics.get("detected_count", 0)), "Threat Flagged", "#FFA500"), unsafe_allow_html=True)
    with c4:
        st.markdown(render_stat_card("ISOLATED", str(metrics.get("isolated_count", 0)), "Quarantined", "#888888"), unsafe_allow_html=True)
    with c5:
        st.markdown(render_stat_card("HEALTHY", str(metrics.get("healthy_count", 200)), "Nominal Devices", "#00FF41"), unsafe_allow_html=True)

    # Row 2: Performance & Hardware
    p1, p2, p3, p4 = st.columns(4)
    with p1:
        st.markdown(render_stat_card("PROCESS CPU (ACTUAL)", f"{metrics.get('actual_cpu_percent', 0.0)}%", "Host psutil sample", "#00FF41"), unsafe_allow_html=True)
    with p2:
        st.markdown(render_stat_card("PROCESS RAM (ACTUAL)", f"{metrics.get('actual_ram_mb', 0.0)} MB", "Target < 512 MB", "#00E5FF"), unsafe_allow_html=True)
    with p3:
        st.markdown(render_stat_card("SIMULATED CPU WORKLOAD", f"{metrics.get('simulated_cpu_percent', 0.0)}%", "Virtual nodes average", "#FF003C"), unsafe_allow_html=True)
    with p4:
        st.markdown(render_stat_card("EVENT THROUGHPUT", f"{metrics.get('events_per_second', 0.0)} EPS", f"{metrics.get('total_propagation_attempts', 0)} attempts", "#B900FF"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Row 3: Live Chart & Event Feed
    ch_col, feed_col = st.columns([1.4, 1.0])
    with ch_col:
        metrics_resp = api_get("/api/metrics")
        history = metrics_resp.get("history", []) if metrics_resp else []
        fig = create_infection_spread_chart(history)
        st.plotly_chart(fig, use_container_width=True)

    with feed_col:
        st.markdown("<div style='font-size: 0.95rem; font-weight: 700; color: #00E5FF; margin-bottom: 8px;'>LIVE SIMULATION FEED</div>", unsafe_allow_html=True)
        events = api_get("/api/events", {"limit": 9}) or []
        if not events:
            st.info("No events recorded yet. Start simulation to observe propagation.")
        else:
            for ev in events:
                sev = ev.get("severity", "INFO")
                sev_color = "#FF003C" if sev == "CRITICAL" else ("#FFA500" if sev == "HIGH" else "#00FF41")
                st.markdown(f"""
                <div style="background-color: #0e0e0e; border: 1px solid #1a1a1a; padding: 6px 10px; margin-bottom: 5px; border-radius: 4px; font-size: 0.78rem;">
                    <span style="color: #666666;">{ev.get('wall_time')}</span>
                    <span style="color: {sev_color}; font-weight: 700; margin-left: 6px;">[{ev.get('event_type')}]</span>
                    <span style="color: #ffffff; margin-left: 6px;">{ev.get('source_node') or '-'} ➔ {ev.get('target_node') or '-'}</span>
                </div>
                """, unsafe_allow_html=True)

elif page == "2. Network Visualization":
    st.markdown("### 🌐 INTERACTIVE VIRTUAL NETWORK TOPOLOGY")
    topo_data = api_get("/api/network/topology")
    
    if topo_data:
        g_col, insp_col = st.columns([1.6, 0.9])
        with g_col:
            fig = create_network_graph(topo_data)
            st.plotly_chart(fig, use_container_width=True)

        with insp_col:
            st.markdown("<div style='font-size: 0.95rem; font-weight: 700; color: #00E5FF; margin-bottom: 10px;'>DEVICE INSPECTOR</div>", unsafe_allow_html=True)
            node_ids = [n["id"] for n in topo_data.get("nodes", [])]
            selected_id = st.selectbox("Select Virtual Node", node_ids)
            
            node_info = api_get(f"/api/network/node/{selected_id}")
            if node_info:
                st.markdown(f"""
                <div style="background-color: #0e0e0e; border: 1px solid #222222; border-radius: 6px; padding: 14px; font-size: 0.82rem;">
                    <div style="color: #00FF41; font-weight: 700; font-size: 1.1rem; margin-bottom: 8px;">{node_info['node_id']}</div>
                    <p style="margin: 4px 0;"><b>Simulated IP:</b> <span style="color: #00E5FF;">{node_info['ip_address']}</span></p>
                    <p style="margin: 4px 0;"><b>Simulated OS:</b> {node_info['os_type']}</p>
                    <p style="margin: 4px 0;"><b>State:</b> <span style="font-weight: 700; color: {'#FF003C' if node_info['state']=='INFECTED' else '#00FF41'};">{node_info['state']}</span></p>
                    <p style="margin: 4px 0;"><b>Isolated:</b> {'YES' if node_info['is_isolated'] else 'NO'}</p>
                    <p style="margin: 4px 0;"><b>Patient Zero:</b> {'YES (Primary Vector)' if node_info['is_patient_zero'] else 'NO'}</p>
                    <p style="margin: 4px 0;"><b>Simulated CPU:</b> {node_info['simulated_cpu_usage']}%</p>
                    <p style="margin: 4px 0;"><b>Simulated RAM:</b> {node_info['simulated_memory_mb']} MB</p>
                    <p style="margin: 4px 0;"><b>Open Ports:</b> {', '.join(str(p) for p in node_info['open_ports'])}</p>
                    <p style="margin: 4px 0;"><b>Neighbors ({len(node_info['neighbors'])}):</b> <span style="color: #888888;">{', '.join(node_info['neighbors'][:8])}...</span></p>
                </div>
                """, unsafe_allow_html=True)

                st.markdown("<br>", unsafe_allow_html=True)
                b1, b2 = st.columns(2)
                with b1:
                    if st.button("🚫 ISOLATE NODE", key=f"iso_{selected_id}", use_container_width=True):
                        api_post("/api/containment/isolate", {"node_id": selected_id})
                        st.success(f"{selected_id} Quarantined")
                        st.rerun()
                with b2:
                    if st.button("💉 RECOVER NODE", key=f"rec_{selected_id}", use_container_width=True):
                        api_post("/api/containment/recover", {"node_id": selected_id})
                        st.success(f"{selected_id} Restored")
                        st.rerun()

elif page == "3. Resource Monitor":
    st.markdown("### ⚡ PHYSICAL HARDWARE VS SIMULATED TELEMETRY")
    metrics_resp = api_get("/api/metrics")
    
    if metrics_resp:
        hw = metrics_resp.get("hardware", {})
        cur = metrics_resp.get("current", {})
        hist = metrics_resp.get("history", [])

        # Cards Row
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(render_stat_card("PROCESS CPU (ACTUAL)", f"{hw.get('process_cpu_percent', 0.0)}%", f"System Total: {hw.get('system_cpu_percent', 0.0)}%", "#00FF41"), unsafe_allow_html=True)
        with c2:
            st.markdown(render_stat_card("PROCESS RAM (ACTUAL)", f"{hw.get('process_ram_mb', 0.0)} MB", f"Budget: {hw.get('memory_budget_limit', 512.0)} MB", "#00E5FF"), unsafe_allow_html=True)
        with c3:
            st.markdown(render_stat_card("SIMULATED VIRTUAL CPU", f"{cur.get('simulated_cpu_percent', 0.0)}%", "Virtual nodes workload", "#FF003C"), unsafe_allow_html=True)
        with c4:
            st.markdown(render_stat_card("SIMULATED VIRTUAL RAM", f"{cur.get('simulated_ram_mb', 0.0)} MB", "Virtual nodes footprint", "#B900FF"), unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        
        # Plotly Charts
        ch1, ch2 = st.columns(2)
        with ch1:
            st.plotly_chart(create_resource_timeline_chart(hist), use_container_width=True)
        with ch2:
            st.plotly_chart(create_ram_timeline_chart(hist), use_container_width=True)

elif page == "4. Detection Center":
    st.markdown("### 🚨 SECURITY ANOMALY & THREAT DETECTION")
    alerts = api_get("/api/detection/alerts") or []

    d1, d2 = st.columns([1.6, 1.0])
    with d1:
        st.markdown("<div style='font-size: 0.95rem; font-weight: 700; color: #00E5FF; margin-bottom: 8px;'>ACTIVE THREAT ALERTS</div>", unsafe_allow_html=True)
        if not alerts:
            st.success("No active anomalies detected. Virtual network defenses are intact.")
        else:
            for a in alerts:
                sev = a.get("severity", "INFO")
                sev_color = "#FF003C" if sev == "CRITICAL" else ("#FFA500" if sev == "HIGH" else "#00FF41")
                st.markdown(f"""
                <div style="background-color: #0e0e0e; border: 1px solid #222222; border-left: 4px solid {sev_color}; padding: 12px; margin-bottom: 10px; border-radius: 4px;">
                    <div style="font-weight: 700; color: {sev_color}; font-size: 0.95rem;">
                        [{sev}] {a.get('rule_name')}
                        <span style="float: right; color: #666666; font-size: 0.75rem;">{a.get('wall_time')}</span>
                    </div>
                    <div style="color: #cccccc; font-size: 0.82rem; margin: 6px 0;">{a.get('description')}</div>
                    <div style="color: #00E5FF; font-size: 0.8rem;"><b>Recommended Action:</b> {a.get('recommended_action')}</div>
                </div>
                """, unsafe_allow_html=True)

    with d2:
        st.markdown("<div style='font-size: 0.95rem; font-weight: 700; color: #00E5FF; margin-bottom: 8px;'>DETECTION ENGINE RULES</div>", unsafe_allow_html=True)
        st.markdown("""
        <div style="background-color: #0e0e0e; border: 1px solid #222222; padding: 12px; border-radius: 4px; font-size: 0.8rem; line-height: 1.6;">
            <p><b>SIG-RULE-001 (EXPONENTIAL BURST):</b><br><span style="color: #888888;">Fires when infection rate exceeds 4 devices compromised in &lt; 2 seconds.</span></p>
            <p><b>SIG-RULE-002 (LATERAL SWARM):</b><br><span style="color: #888888;">Fires when a single device probes &ge; 5 target neighbors in burst window.</span></p>
            <p><b>SIG-RULE-003 (COMPUTE SPIKE):</b><br><span style="color: #888888;">Flags devices where simulated CPU surges above baseline (&ge; 65%).</span></p>
            <p><b>SIG-RULE-004 (CONTAINMENT BREACH):</b><br><span style="color: #888888;">Detects unauthorized propagation attempts to or from quarantined devices.</span></p>
            <p><b>ML-ANOMALY-001 (ISOLATION FOREST):</b><br><span style="color: #888888;">Unsupervised multi-metric outlier detection across CPU, RAM, degree, and vulnerabilities.</span></p>
        </div>
        """, unsafe_allow_html=True)

elif page == "5. Containment Center":
    st.markdown("### 🛡️ DEFENSIVE CONTAINMENT & NETWORK REMEDIATION")
    
    st.markdown("""
    <div style="background-color: #0e0e0e; border: 1px solid #222222; padding: 14px; border-radius: 6px; margin-bottom: 20px;">
        <div style="color: #00E5FF; font-weight: 700; font-size: 1.05rem;">AUTHORITATIVE QUARANTINE PROTOCOLS</div>
        <div style="color: #888888; font-size: 0.8rem; margin-top: 4px;">
            Containment actions executed here immediately isolate virtual interfaces on the backend simulation engine, preventing lateral infection.
        </div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### 🚫 Host Isolation Controls")
        nodes_data = api_get("/api/network/nodes") or {}
        
        infected_nodes = [nid for nid, n in nodes_data.items() if n.get("state") in ("INFECTED", "DETECTED") and not n.get("is_isolated")]
        target_iso = st.selectbox("Select Target to Isolate", list(nodes_data.keys()))
        if st.button("QUARANTINE SELECTED NODE", use_container_width=True):
            res = api_post("/api/containment/isolate", {"node_id": target_iso, "operator": "DASHBOARD_SOC"})
            if res:
                st.success(res.get("message"))
                st.rerun()

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button(f"🚨 ISOLATE ALL INFECTED NODES ({len(infected_nodes)} Targets)", use_container_width=True):
            res = api_post("/api/containment/isolate-all", {})
            if res:
                st.warning(res.get("message"))
                st.rerun()

    with c2:
        st.markdown("#### 💉 Recovery & Disinfection")
        isolated_nodes = [nid for nid, n in nodes_data.items() if n.get("is_isolated")]
        if isolated_nodes:
            target_rec = st.selectbox("Select Device to Disinfect & Restore", isolated_nodes)
            if st.button("RESTORE NETWORK ACCESS", use_container_width=True):
                res = api_post("/api/containment/recover", {"node_id": target_rec, "operator": "DASHBOARD_SOC"})
                if res:
                    st.success(res.get("message"))
                    st.rerun()
        else:
            st.info("No devices currently quarantined.")

elif page == "6. Event Logs":
    st.markdown("### 📜 FORENSIC EVENT LOGS & REPORT EXPORT")
    
    # Filter bar
    f1, f2, f3 = st.columns(3)
    with f1:
        ev_filter = st.selectbox("Event Type Filter", ["ALL", "INITIAL_INFECTION", "PROPAGATION_ATTEMPT", "INFECTION_SUCCESS", "INFECTION_FAILED", "DETECTION_ALERT", "NODE_ISOLATED"])
    with f2:
        sev_filter = st.selectbox("Minimum Severity", ["ALL", "INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"])
    with f3:
        node_filter = st.text_input("Node ID Search", placeholder="e.g. NODE-001")

    params = {"limit": 100}
    if ev_filter != "ALL":
        params["event_type"] = ev_filter
    if sev_filter != "ALL":
        params["min_severity"] = sev_filter
    if node_filter.strip():
        params["node_id"] = node_filter.strip()

    events = api_get("/api/events", params) or []
    
    st.markdown(f"**Displaying {len(events)} logged simulation events:**")
    if events:
        table_rows = [
            {
                "Time": ev.get("wall_time"),
                "Event Type": ev.get("event_type"),
                "Source Node": ev.get("source_node") or "-",
                "Target Node": ev.get("target_node") or "-",
                "Severity": ev.get("severity"),
                "Details": str(ev.get("details", {}))
            }
            for ev in events
        ]
        st.dataframe(table_rows, use_container_width=True, height=400)

    st.markdown("---")
    st.markdown("#### 💾 Export Forensic Telemetry")
    sess_id = status_data.get("session_id", "CURRENT")
    e1, e2 = st.columns(2)
    with e1:
        csv_data = requests.get(f"{API_BASE}/api/forensics/export/csv/{sess_id}").text if backend_alive else ""
        st.download_button(
            label="📥 Download Events Log (CSV)",
            data=csv_data,
            file_name=f"wormx_forensics_{sess_id}.csv",
            mime="text/csv",
            use_container_width=True
        )
    with e2:
        json_data = requests.get(f"{API_BASE}/api/forensics/export/json/{sess_id}").text if backend_alive else "{}"
        st.download_button(
            label="📥 Download Full Forensics Session (JSON)",
            data=json_data,
            file_name=f"wormx_forensics_{sess_id}.json",
            mime="application/json",
            use_container_width=True
        )
