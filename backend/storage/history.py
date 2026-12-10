import csv
import io
import json
from typing import Dict, List, Any
from backend.storage.database import DatabaseManager

class ForensicsExporter:
    """
    Generates detailed post-simulation forensic reports and exports in CSV and JSON formats.
    """
    def __init__(self, db: DatabaseManager):
        self.db = db

    def export_events_csv(self, session_id: str) -> str:
        """Exports all recorded simulation events for a session to CSV string."""
        with self.db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT event_id, timestamp, wall_time, event_type, source_node, target_node, severity, details_json
                FROM event_logs WHERE session_id = ? ORDER BY id ASC
            """, (session_id,))
            rows = cursor.fetchall()

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Event ID", "Timestamp", "Wall Time", "Event Type", "Source Node", "Target Node", "Severity", "Details"])
        for r in rows:
            writer.writerow([r["event_id"], r["timestamp"], r["wall_time"], r["event_type"], 
                             r["source_node"] or "", r["target_node"] or "", r["severity"], r["details_json"]])
        return output.getvalue()

    def export_session_json(self, session_id: str) -> str:
        """Exports complete session forensics including parameters, metrics, alerts and events."""
        session_info = self.db.get_session_report(session_id) or {}
        
        with self.db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM alert_logs WHERE session_id = ? ORDER BY id ASC", (session_id,))
            alerts = [dict(r) for r in cursor.fetchall()]

            cursor.execute("SELECT * FROM event_logs WHERE session_id = ? ORDER BY id ASC", (session_id,))
            events = [dict(r) for r in cursor.fetchall()]

        data = {
            "session_summary": session_info,
            "alerts": alerts,
            "events": events
        }
        return json.dumps(data, indent=2)
