import sys
import time
import requests
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt
from rich.layout import Layout
from rich import box

console = Console()

DEFAULT_API_URL = "http://127.0.0.1:8000"

BANNER = """
[bold #00FF41]
 ██╗    ██╗ ██████╗ ██████╗ ███╗   ███╗      ██╗  ██╗
 ██║    ██║██╔═══██╗██╔══██╗████╗ ████║      ╚██╗██╔╝
 ██║ █╗ ██║██║   ██║██████╔╝██╔████╔██║  ███╗ ╚███╔╝ 
 ██║███╗██║██║   ██║██╔══██╗██║╚██╔╝██║  ╚══╝ ██╔██╗ 
 ╚███╔███╔╝╚██████╔╝██║  ██║██║ ╚═╝ ██║      ██╔╝ ██╗
  ╚══╝╚══╝  ╚═════╝ ╚═╝  ╚═╝╚═╝     ╚═╝      ╚═╝  ╚═╝[/]
[bold #00E5FF]» REALISTIC COMPUTER WORM BEHAVIOUR SIMULATOR & SOC PLATFORM «[/]
[dim #808080]Host-Bound: 127.0.0.1 | Safe Sandbox Discrete Engine | Authoritative Backend[/]
"""

class WormXTerminal:
    def __init__(self, base_url: str = DEFAULT_API_URL):
        self.base_url = base_url.rstrip("/")

    def _api_get(self, endpoint: str, params: Optional[dict] = None) -> Optional[dict]:
        try:
            r = requests.get(f"{self.base_url}{endpoint}", params=params, timeout=3.5)
            r.raise_for_status()
            return r.json()
        except requests.exceptions.ConnectionError:
            console.print("[bold #FF003C][!] ERROR: Cannot connect to WORM-X backend at " + self.base_url + ".[/]")
            console.print("[yellow]Make sure the backend is running with 'python run.py --backend' or 'uvicorn backend.main:app'[/]")
            return None
        except Exception as e:
            console.print(f"[bold red][!] API Error: {e}[/]")
            return None

    def _api_post(self, endpoint: str, json_data: Optional[dict] = None) -> Optional[dict]:
        try:
            r = requests.post(f"{self.base_url}{endpoint}", json=json_data or {}, timeout=4.0)
            r.raise_for_status()
            return r.json()
        except requests.exceptions.ConnectionError:
            console.print("[bold #FF003C][!] ERROR: Cannot connect to WORM-X backend at " + self.base_url + ".[/]")
            return None
        except requests.exceptions.HTTPError as e:
            try:
                detail = r.json().get("detail", str(e))
                console.print(f"[bold red][!] Operation Failed: {detail}[/]")
            except Exception:
                console.print(f"[bold red][!] HTTP Error: {e}[/]")
            return None
        except Exception as e:
            console.print(f"[bold red][!] API Error: {e}[/]")
            return None

    def print_help(self):
        table = Table(title="[bold #00E5FF]WORM-X TERMINAL COMMAND CATALOG[/]", box=box.ROUNDED)
        table.add_column("Command", style="bold #00FF41", no_wrap=True)
        table.add_column("Arguments", style="cyan")
        table.add_column("Description", style="white")

        commands = [
            ("start", "[patient_zero_id]", "Launch worm simulation (e.g. 'start NODE-001')"),
            ("pause", "", "Pause ongoing propagation"),
            ("resume", "", "Resume paused propagation"),
            ("stop", "", "Stop the simulation session and finalize metrics"),
            ("reset", "", "Reset entire network back to pristine IDLE state"),
            ("status", "", "Display current simulation lifecycle & network summary"),
            ("nodes", "[filter] [limit]", "List virtual nodes (filters: all, infected, isolated, healthy)"),
            ("detect", "", "Inspect detected security threat alerts and recommendations"),
            ("isolate", "<NODE-ID>", "Quarantine a single device (e.g. 'isolate NODE-012')"),
            ("isolate-all", "", "Mass quarantine all infected & detected devices immediately"),
            ("recover", "<NODE-ID>", "Disinfect and restore network access to device"),
            ("metrics", "", "Display physical vs virtual hardware telemetry"),
            ("logs", "[limit]", "View chronological forensic simulation event logs"),
            ("help", "", "Show this commands reference guide"),
            ("exit", "", "Disconnect and close the terminal interface")
        ]
        for cmd, args, desc in commands:
            table.add_row(cmd, args, desc)
        console.print(table)

    def show_status(self):
        data = self._api_get("/api/simulation/status")
        if not data:
            return

        status = data.get("status", "UNKNOWN")
        m = data.get("metrics", {})
        config = data.get("config", {})

        status_color = "#00FF41" if status == "RUNNING" else ("#FF003C" if status in ("STOPPED", "TERMINATED") else "#00E5FF")
        
        info_text = Text()
        info_text.append(f"State: {status}\n", style=f"bold {status_color}")
        info_text.append(f"Session ID: {data.get('session_id', 'N/A')}\n", style="cyan")
        info_text.append(f"Elapsed Time: {data.get('elapsed_seconds', 0.0)}s\n", style="white")
        info_text.append(f"Topology: {config.get('topology', 'random').upper()} | Seed: {config.get('seed', 42)}\n", style="dim")
        info_text.append(f"Patient Zero: {data.get('patient_zero_id') or 'Not selected'}\n", style="bold red")

        grid = Table.grid(padding=1)
        grid.add_column(style="bold white")
        grid.add_column(style="bold yellow")
        grid.add_column(style="bold white")
        grid.add_column(style="bold yellow")

        grid.add_row("Total Virtual Devices:", str(m.get("total_nodes", 200)), "Infection Rate:", f"{m.get('infection_percentage', 0.0)}%")
        grid.add_row("Healthy Devices:", f"[green]{m.get('healthy_count', 0)}[/]", "Infected Devices:", f"[red]{m.get('infected_count', 0)}[/]")
        grid.add_row("Detected Devices:", f"[yellow]{m.get('detected_count', 0)}[/]", "Isolated Devices:", f"[bright_black]{m.get('isolated_count', 0)}[/]")
        grid.add_row("Events / Second:", str(m.get("events_per_second", 0.0)), "Total Alerts:", f"[bold red]{m.get('total_alerts', 0)}[/]")
        grid.add_row("Actual Host RAM:", f"{m.get('actual_ram_mb', 0.0)} MB", "Actual Process CPU:", f"{m.get('actual_cpu_percent', 0.0)} %")
        grid.add_row("Simulated CPU Usage:", f"{m.get('simulated_cpu_percent', 0.0)} %", "Simulated RAM Workload:", f"{m.get('simulated_ram_mb', 0.0)} MB")

        panel = Panel(grid, title=f"[bold #00E5FF]WORM-X SOC TELEMETRY — [{status_color}]{status}[/][/]", box=box.DOUBLE)
        console.print(panel)

    def list_nodes(self, filter_type: str = "all", limit: int = 25):
        data = self._api_get("/api/network/nodes")
        if not data:
            return

        table = Table(title=f"[bold #00E5FF]VIRTUAL NETWORK NODES (Filter: {filter_type.upper()})[/]", box=box.SIMPLE_HEAVY)
        table.add_column("Node ID", style="bold cyan")
        table.add_column("Simulated IP", style="dim")
        table.add_column("Simulated OS", style="white")
        table.add_column("State", style="bold")
        table.add_column("Isolated", style="white")
        table.add_column("Sim CPU", justify="right")
        table.add_column("Sim RAM", justify="right")
        table.add_column("Open Ports", style="dim")

        state_styles = {
            "HEALTHY": "green",
            "INFECTED": "bold red",
            "DETECTED": "bold orange3",
            "ISOLATED": "bold bright_black",
            "RECOVERED": "bold blue"
        }

        count = 0
        for nid, n in data.items():
            state = n.get("state", "HEALTHY")
            if filter_type == "infected" and state not in ("INFECTED", "DETECTED"):
                continue
            if filter_type == "isolated" and not n.get("is_isolated"):
                continue
            if filter_type == "healthy" and state != "HEALTHY":
                continue

            style = state_styles.get(state, "white")
            table.add_row(
                nid,
                n.get("ip_address", "10.0.0.1"),
                n.get("os_type", "Unknown"),
                f"[{style}]{state}[/]",
                "[red]YES[/]" if n.get("is_isolated") else "[green]NO[/]",
                f"{n.get('simulated_cpu_usage', 0.0)}%",
                f"{n.get('simulated_memory_mb', 0.0)} MB",
                ", ".join(str(p) for p in n.get("open_ports", []))
            )
            count += 1
            if count >= limit:
                break

        console.print(table)
        console.print(f"[dim]Showing {count} of {len(data)} virtual devices.[/]")

    def show_alerts(self):
        alerts = self._api_get("/api/detection/alerts")
        if alerts is None:
            return

        if not alerts:
            console.print("[bold green][✓] No threat alerts currently active. Network telemetry is nominal.[/]")
            return

        table = Table(title="[bold #FF003C]ACTIVE THREAT & ANOMALY ALERTS[/]", box=box.ROUNDED)
        table.add_column("Alert ID", style="cyan", no_wrap=True)
        table.add_column("Time", style="dim")
        table.add_column("Severity", style="bold")
        table.add_column("Affected Node", style="white")
        table.add_column("Detection Rule", style="yellow")
        table.add_column("Recommended Action", style="white")

        sev_colors = {"INFO": "blue", "LOW": "green", "MEDIUM": "yellow", "HIGH": "bold red", "CRITICAL": "bold #FF003C"}

        for a in alerts:
            sev = a.get("severity", "INFO")
            color = sev_colors.get(sev, "white")
            table.add_row(
                a.get("alert_id", ""),
                a.get("wall_time", ""),
                f"[{color}]{sev}[/]",
                a.get("affected_node") or "GLOBAL",
                a.get("rule_name", ""),
                a.get("recommended_action", "")
            )
        console.print(table)

    def show_metrics(self):
        data = self._api_get("/api/metrics")
        if not data:
            return

        cur = data.get("current", {})
        hw = data.get("hardware", {})

        table = Table(title="[bold #00FF41]HARDWARE VS SIMULATED METRICS AUDIT[/]", box=box.ROUNDED)
        table.add_column("Metric Category", style="bold cyan")
        table.add_column("Actual Host Hardware (psutil)", style="bold #00FF41")
        table.add_column("Simulated Virtual Network", style="bold #FF003C")

        table.add_row("CPU Utilization", f"{hw.get('process_cpu_percent', 0.0)}% (Sys: {hw.get('system_cpu_percent', 0.0)}%)", f"{cur.get('simulated_cpu_percent', 0.0)}% aggregate")
        table.add_row("RAM Consumption", f"{hw.get('process_ram_mb', 0.0)} MB (Avail: {hw.get('system_available_ram_mb', 0.0)} MB)", f"{cur.get('simulated_ram_mb', 0.0)} MB simulated")
        table.add_row("CPU Budget Limit", f"{hw.get('cpu_budget_limit', 20.0)}%", "Unconstrained virtual model")
        table.add_row("RAM Budget Limit", f"{hw.get('memory_budget_limit', 512.0)} MB", "Unconstrained virtual model")
        table.add_row("Processing Throughput", f"{cur.get('events_per_second', 0.0)} events/sec", f"{cur.get('total_propagation_attempts', 0)} total attempts")
        table.add_row("Safety Status", "[green]NOMINAL[/]" if not hw.get("emergency_triggered") else "[bold red]EMERGENCY TRIGGERED[/]", "Contained in-memory")

        console.print(table)

    def show_logs(self, limit: int = 15):
        events = self._api_get("/api/events", params={"limit": limit})
        if not events:
            return

        table = Table(title=f"[bold #00E5FF]RECENT SIMULATION EVENTS (Latest {len(events)})[/]", box=box.SIMPLE)
        table.add_column("Time", style="dim", no_wrap=True)
        table.add_column("Type", style="bold cyan")
        table.add_column("Source", style="white")
        table.add_column("Target", style="white")
        table.add_column("Severity", style="bold")
        table.add_column("Summary", style="dim")

        for ev in events:
            details = ev.get("details", {})
            reason = details.get("reason") or details.get("status") or ""
            table.add_row(
                ev.get("wall_time", ""),
                ev.get("event_type", ""),
                ev.get("source_node") or "-",
                ev.get("target_node") or "-",
                ev.get("severity", "INFO"),
                str(reason)
            )
        console.print(table)

    def run_cli_loop(self):
        console.print(BANNER)
        console.print("[bold green]System connected to WORM-X backend at[/] [cyan]" + self.base_url + "[/]")
        console.print("[dim]Type '[bold white]help[/dim]' to see available commands or '[bold white]status[/dim]' to inspect the network.[/]\n")

        while True:
            try:
                raw = Prompt.ask("[bold #00FF41]WORM-X[/][bold white]>[/]")
                if not raw.strip():
                    continue

                parts = raw.strip().split()
                cmd = parts[0].lower()
                args = parts[1:]

                if cmd in ("exit", "quit"):
                    console.print("[bold #00E5FF]Terminating WORM-X Terminal Interface. Safe session closed.[/]")
                    break
                elif cmd == "help":
                    self.print_help()
                elif cmd == "status":
                    self.show_status()
                elif cmd == "start":
                    pz = args[0] if args else None
                    res = self._api_post("/api/simulation/start", {"patient_zero_id": pz})
                    if res:
                        console.print(f"[bold green][✓] {res.get('message')}[/] [dim](Session: {res.get('session_id')}, Patient Zero: {res.get('patient_zero')})[/]")
                elif cmd == "pause":
                    res = self._api_post("/api/simulation/pause")
                    if res:
                        console.print(f"[bold yellow][✓] {res.get('message')}[/]")
                elif cmd == "resume":
                    res = self._api_post("/api/simulation/resume")
                    if res:
                        console.print(f"[bold green][✓] {res.get('message')}[/]")
                elif cmd == "stop":
                    res = self._api_post("/api/simulation/stop")
                    if res:
                        console.print(f"[bold red][✓] {res.get('message')}[/]")
                elif cmd == "reset":
                    res = self._api_post("/api/simulation/reset")
                    if res:
                        console.print(f"[bold cyan][✓] {res.get('message')}[/]")
                elif cmd == "nodes":
                    filt = args[0] if args else "all"
                    lim = int(args[1]) if len(args) > 1 and args[1].isdigit() else 25
                    self.list_nodes(filter_type=filt, limit=lim)
                elif cmd == "detect":
                    self.show_alerts()
                elif cmd == "isolate":
                    if not args:
                        console.print("[bold red][!] Syntax error: specify node ID. Example: 'isolate NODE-015'[/]")
                        continue
                    res = self._api_post("/api/containment/isolate", {"node_id": args[0], "operator": "TERMINAL_CLI"})
                    if res:
                        console.print(f"[bold green][✓] {res.get('message')}[/]")
                elif cmd == "isolate-all":
                    res = self._api_post("/api/containment/isolate-all", {})
                    if res:
                        console.print(f"[bold red][✓] {res.get('message')}[/]")
                elif cmd == "recover":
                    if not args:
                        console.print("[bold red][!] Syntax error: specify node ID. Example: 'recover NODE-015'[/]")
                        continue
                    res = self._api_post("/api/containment/recover", {"node_id": args[0], "operator": "TERMINAL_CLI"})
                    if res:
                        console.print(f"[bold green][✓] {res.get('message')}[/]")
                elif cmd == "metrics":
                    self.show_metrics()
                elif cmd == "logs":
                    lim = int(args[0]) if args and args[0].isdigit() else 15
                    self.show_logs(limit=lim)
                else:
                    console.print(f"[bold red][!] Unknown command: '{cmd}'. Type 'help' for instructions.[/]")

            except (KeyboardInterrupt, EOFError):
                console.print("\n[bold yellow]Session cancelled by user.[/]")
                break
            except Exception as e:
                console.print(f"[bold red][!] Unhandled exception: {e}[/]")

if __name__ == "__main__":
    cli = WormXTerminal()
    cli.run_cli_loop()
