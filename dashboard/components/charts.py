import plotly.graph_objects as go
from typing import Dict, List, Any

# Cyberpunk SOC color palette
COLOR_MAP = {
    "HEALTHY": "#00FF41",     # Matrix green
    "INFECTED": "#FF003C",    # Hot pink / alert red
    "DETECTED": "#FFA500",    # Warning orange
    "ISOLATED": "#555555",    # Neutral grey
    "RECOVERED": "#00E5FF"    # Neon cyan
}

def create_network_graph(topology_data: Dict[str, Any]) -> go.Figure:
    """
    Renders an interactive 2D topology graph using Plotly.
    Displays nodes and interconnecting edges with cyberpunk aesthetic.
    """
    nodes = topology_data.get("nodes", [])
    edges = topology_data.get("edges", [])

    # Fast position lookup
    pos_map = {n["id"]: (n["x"], n["y"]) for n in nodes}

    # Build Edge Scatter lines
    edge_x = []
    edge_y = []
    for edge in edges:
        u, v = edge["source"], edge["target"]
        if u in pos_map and v in pos_map:
            edge_x.extend([pos_map[u][0], pos_map[v][0], None])
            edge_y.extend([pos_map[u][1], pos_map[v][1], None])

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        line=dict(width=0.6, color="rgba(0, 229, 255, 0.18)"),
        hoverinfo="none",
        mode="lines"
    )

    # Group nodes by state for clean legends and hover tooltips
    traces = [edge_trace]
    for state_name, color in COLOR_MAP.items():
        state_nodes = [n for n in nodes if n["state"] == state_name]
        if not state_nodes:
            continue

        nx_list = [n["x"] for n in state_nodes]
        ny_list = [n["y"] for n in state_nodes]
        hover_texts = [
            f"<b>{n['id']}</b><br>"
            f"State: <b>{n['state']}</b><br>"
            f"Sim IP: {n['ip']}<br>"
            f"Isolated: {'YES' if n['is_isolated'] else 'NO'}<br>"
            f"Patient Zero: {'YES' if n['is_patient_zero'] else 'NO'}<br>"
            f"Sim CPU: {n['sim_cpu']}%<br>"
            f"Sim RAM: {n['sim_ram']} MB<br>"
            f"Ports: {', '.join(str(p) for p in n.get('open_ports', []))}"
            for n in state_nodes
        ]
        marker_sizes = [14 if n["is_patient_zero"] else 9 for n in state_nodes]
        marker_symbols = ["diamond" if n["is_patient_zero"] else "circle" for n in state_nodes]

        traces.append(
            go.Scatter(
                x=nx_list,
                y=ny_list,
                mode="markers",
                name=f"{state_name} ({len(state_nodes)})",
                hoverinfo="text",
                hovertext=hover_texts,
                marker=dict(
                    size=marker_sizes,
                    color=color,
                    symbol=marker_symbols,
                    line=dict(width=1.5, color="#050505" if not color == "#FF003C" else "#FFFFFF")
                )
            )
        )

    fig = go.Figure(data=traces)
    fig.update_layout(
        paper_bgcolor="#050505",
        plot_bgcolor="#050505",
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(color="#888888", size=10, family="monospace")
        ),
        margin=dict(l=10, r=10, t=25, b=10),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=520,
        hoverlabel=dict(bgcolor="#121212", font_size=12, font_family="monospace")
    )
    return fig

def create_resource_timeline_chart(history: List[Dict[str, Any]]) -> go.Figure:
    """
    Renders actual host metrics vs virtual simulated metrics over time.
    """
    if not history:
        fig = go.Figure()
        fig.update_layout(paper_bgcolor="#050505", plot_bgcolor="#050505")
        return fig

    times = [h["time_str"] for h in history]
    actual_cpu = [h["actual_cpu_percent"] for h in history]
    sim_cpu = [h["simulated_cpu_percent"] for h in history]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=times, y=actual_cpu,
        name="Actual Host Process CPU %",
        line=dict(color="#00FF41", width=2.5),
        mode="lines"
    ))
    fig.add_trace(go.Scatter(
        x=times, y=sim_cpu,
        name="Simulated Virtual Nodes CPU %",
        line=dict(color="#FF003C", width=2, dash="dot"),
        mode="lines"
    ))

    fig.update_layout(
        paper_bgcolor="#0c0c0c",
        plot_bgcolor="#0c0c0c",
        title=dict(text="<b>CPU UTILIZATION OVER TIME</b>", font=dict(color="#00E5FF", family="monospace", size=13)),
        font=dict(color="#888888", family="monospace", size=10),
        margin=dict(l=40, r=20, t=40, b=30),
        xaxis=dict(gridcolor="#1f1f1f", showgrid=True),
        yaxis=dict(gridcolor="#1f1f1f", showgrid=True, title="CPU %"),
        height=260,
        legend=dict(orientation="h", y=1.15, font=dict(size=10))
    )
    return fig

def create_ram_timeline_chart(history: List[Dict[str, Any]]) -> go.Figure:
    """
    Renders actual host RAM vs virtual simulated RAM over time.
    """
    if not history:
        fig = go.Figure()
        fig.update_layout(paper_bgcolor="#050505", plot_bgcolor="#050505")
        return fig

    times = [h["time_str"] for h in history]
    actual_ram = [h["actual_ram_mb"] for h in history]
    sim_ram = [h["simulated_ram_mb"] for h in history]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=times, y=actual_ram,
        name="Actual Process RAM (MB)",
        line=dict(color="#00E5FF", width=2.5),
        mode="lines"
    ))
    fig.add_trace(go.Scatter(
        x=times, y=sim_ram,
        name="Simulated Virtual RAM (MB)",
        line=dict(color="#B900FF", width=2, dash="dash"),
        mode="lines"
    ))

    fig.update_layout(
        paper_bgcolor="#0c0c0c",
        plot_bgcolor="#0c0c0c",
        title=dict(text="<b>RAM CONSUMPTION OVER TIME</b>", font=dict(color="#00E5FF", family="monospace", size=13)),
        font=dict(color="#888888", family="monospace", size=10),
        margin=dict(l=40, r=20, t=40, b=30),
        xaxis=dict(gridcolor="#1f1f1f", showgrid=True),
        yaxis=dict(gridcolor="#1f1f1f", showgrid=True, title="RAM (MB)"),
        height=260,
        legend=dict(orientation="h", y=1.15, font=dict(size=10))
    )
    return fig

def create_infection_spread_chart(history: List[Dict[str, Any]]) -> go.Figure:
    """
    Renders stacked distribution of Healthy vs Infected vs Isolated over time.
    """
    if not history:
        fig = go.Figure()
        fig.update_layout(paper_bgcolor="#050505", plot_bgcolor="#050505")
        return fig

    times = [h["time_str"] for h in history]
    infected = [h["infected_count"] for h in history]
    healthy = [h["healthy_count"] for h in history]
    isolated = [h["isolated_count"] for h in history]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=times, y=infected,
        name="Infected",
        line=dict(color="#FF003C", width=2),
        fill="tozeroy",
        fillcolor="rgba(255, 0, 60, 0.2)",
        mode="lines"
    ))
    fig.add_trace(go.Scatter(
        x=times, y=isolated,
        name="Isolated",
        line=dict(color="#888888", width=2),
        mode="lines"
    ))
    fig.add_trace(go.Scatter(
        x=times, y=healthy,
        name="Healthy",
        line=dict(color="#00FF41", width=1.5, dash="dot"),
        mode="lines"
    ))

    fig.update_layout(
        paper_bgcolor="#0c0c0c",
        plot_bgcolor="#0c0c0c",
        title=dict(text="<b>INFECTION SPREAD & CONTAINMENT CURVE</b>", font=dict(color="#00E5FF", family="monospace", size=13)),
        font=dict(color="#888888", family="monospace", size=10),
        margin=dict(l=40, r=20, t=40, b=30),
        xaxis=dict(gridcolor="#1f1f1f", showgrid=True),
        yaxis=dict(gridcolor="#1f1f1f", showgrid=True, title="Node Count"),
        height=270,
        legend=dict(orientation="h", y=1.15, font=dict(size=10))
    )
    return fig
