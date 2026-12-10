import sqlite3
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Any
from backend.config import settings

class DatabaseManager:
    """
    Manages SQLite database storage for simulation sessions, events, alerts, and audit logs.
    """
    def __init__(self, db_path: str = settings.database_path):
        self.db_path = db_path
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Simulation Sessions Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS simulation_sessions (
                    session_id TEXT PRIMARY KEY,
                    start_time REAL,
                    end_time REAL,
                    duration_seconds REAL,
                    topology TEXT,
                    node_count INTEGER,
                    seed INTEGER,
                    propagation_probability REAL,
                    patient_zero_id TEXT,
                    max_infected INTEGER DEFAULT 0,
                    total_attempts INTEGER DEFAULT 0,
                    successful_infections INTEGER DEFAULT 0,
                    failed_attempts INTEGER DEFAULT 0,
                    alerts_count INTEGER DEFAULT 0,
                    containment_actions_count INTEGER DEFAULT 0,
                    peak_actual_cpu REAL DEFAULT 0.0,
                    peak_actual_ram REAL DEFAULT 0.0,
                    status TEXT
                )
            """)

            # Event Logs Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS event_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    event_id TEXT,
                    timestamp REAL,
                    wall_time TEXT,
                    event_type TEXT,
                    source_node TEXT,
                    target_node TEXT,
                    severity TEXT,
                    details_json TEXT
                )
            """)

            # Alerts Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alert_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    alert_id TEXT,
                    timestamp REAL,
                    wall_time TEXT,
                    rule_name TEXT,
                    severity TEXT,
                    affected_node TEXT,
                    description TEXT,
                    action TEXT
                )
            """)

            # Audit Logs Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    timestamp REAL,
                    action TEXT,
                    operator TEXT,
                    target_node TEXT,
                    details_json TEXT
                )
            """)
            conn.commit()

    def save_session_start(self, session_id: str, topology: str, node_count: int, 
                           seed: int, propagation_prob: float, patient_zero_id: Optional[str]) -> None:
        with self._get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO simulation_sessions (
                    session_id, start_time, topology, node_count, seed, 
                    propagation_probability, patient_zero_id, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (session_id, time.time(), topology, node_count, seed, propagation_prob, patient_zero_id, "RUNNING"))
            conn.commit()

    def save_session_end(self, session_id: str, metrics: Dict[str, Any], status: str = "COMPLETED") -> None:
        now = time.time()
        with self._get_connection() as conn:
            conn.execute("""
                UPDATE simulation_sessions SET
                    end_time = ?,
                    duration_seconds = ?,
                    max_infected = ?,
                    total_attempts = ?,
                    successful_infections = ?,
                    failed_attempts = ?,
                    alerts_count = ?,
                    containment_actions_count = ?,
                    peak_actual_cpu = ?,
                    peak_actual_ram = ?,
                    status = ?
                WHERE session_id = ?
            """, (
                now,
                metrics.get("elapsed_seconds", 0.0),
                metrics.get("infected_count", 0),
                metrics.get("total_propagation_attempts", 0),
                metrics.get("successful_infections", 0),
                metrics.get("failed_infections", 0),
                metrics.get("total_alerts", 0),
                metrics.get("total_containment_actions", 0),
                metrics.get("actual_cpu_percent", 0.0),
                metrics.get("actual_ram_mb", 0.0),
                status,
                session_id
            ))
            conn.commit()

    def log_event(self, session_id: str, event_id: str, timestamp: float, wall_time: str,
                  event_type: str, source_node: Optional[str], target_node: Optional[str],
                  severity: str, details: Dict[str, Any]) -> None:
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO event_logs (
                    session_id, event_id, timestamp, wall_time, event_type, 
                    source_node, target_node, severity, details_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (session_id, event_id, timestamp, wall_time, event_type, source_node, target_node, severity, json.dumps(details)))
            conn.commit()

    def log_alert(self, session_id: str, alert_id: str, timestamp: float, wall_time: str,
                  rule_name: str, severity: str, affected_node: Optional[str],
                  description: str, action: str) -> None:
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO alert_logs (
                    session_id, alert_id, timestamp, wall_time, rule_name,
                    severity, affected_node, description, action
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (session_id, alert_id, timestamp, wall_time, rule_name, severity, affected_node, description, action))
            conn.commit()

    def get_session_report(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM simulation_sessions WHERE session_id = ?", (session_id,))
            session = cursor.fetchone()
            if not session:
                return None
            
            cursor.execute("SELECT COUNT(*) FROM event_logs WHERE session_id = ?", (session_id,))
            event_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM alert_logs WHERE session_id = ?", (session_id,))
            alert_count = cursor.fetchone()[0]

            return {
                **dict(session),
                "total_events_logged": event_count,
                "total_alerts_logged": alert_count
            }
