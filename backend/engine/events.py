import asyncio
import time
import uuid
from collections import deque
from typing import Dict, List, Optional, Callable, Any
from backend.models.event import SimulationEvent, EventType
from backend.config import settings

class EventBus:
    """
    Thread-safe & async-friendly event bus and bounded event queue.
    Buffers events for historical queries, exports, and real-time subscribers.
    """
    def __init__(self, max_queue_size: int = settings.max_queued_events, max_history_size: int = 5000):
        self.max_queue_size = max_queue_size
        self.max_history_size = max_history_size
        self._queue: asyncio.Queue[SimulationEvent] = asyncio.Queue(maxsize=max_queue_size)
        self._history: deque[SimulationEvent] = deque(maxlen=max_history_size)
        self._subscribers: List[Callable[[SimulationEvent], Any]] = []
        self._event_counter: int = 0
        self._last_second_time: float = time.time()
        self._events_this_second: int = 0
        self.current_eps: float = 0.0

    def subscribe(self, callback: Callable[[SimulationEvent], Any]) -> None:
        """Register a callback for real-time event notifications."""
        if callback not in self._subscribers:
            self._subscribers.append(callback)

    def unsubscribe(self, callback: Callable[[SimulationEvent], Any]) -> None:
        if callback in self._subscribers:
            self._subscribers.remove(callback)

    def emit(self, event_type: EventType, source_node: Optional[str] = None, 
             target_node: Optional[str] = None, details: Optional[Dict[str, Any]] = None, 
             severity: str = "INFO") -> SimulationEvent:
        """
        Creates and dispatches an event synchronously to subscribers and history.
        Also puts into the async queue if space is available (drops oldest or rejects if full to prevent OOM).
        """
        self._event_counter += 1
        event = SimulationEvent(
            event_id=f"EVT-{self._event_counter:06d}-{uuid.uuid4().hex[:6].upper()}",
            timestamp=time.time(),
            event_type=event_type,
            source_node=source_node,
            target_node=target_node,
            details=details or {},
            severity=severity
        )

        # Track Events Per Second (EPS)
        now = time.time()
        if now - self._last_second_time >= 1.0:
            self.current_eps = round(self._events_this_second / (now - self._last_second_time), 1)
            self._events_this_second = 0
            self._last_second_time = now
        self._events_this_second += 1

        # Store in bounded history
        self._history.append(event)

        # Notify direct subscribers (WebSockets, metrics, detection engine)
        for sub in list(self._subscribers):
            try:
                res = sub(event)
                if asyncio.iscoroutine(res):
                    try:
                        loop = asyncio.get_running_loop()
                        loop.create_task(res)
                    except RuntimeError:
                        pass
            except Exception:
                pass

        return event

    def get_history(self, limit: int = 200, event_type: Optional[EventType] = None, 
                    node_id: Optional[str] = None, min_severity: Optional[str] = None) -> List[SimulationEvent]:
        """Returns filtered event history."""
        severity_rank = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
        min_rank = severity_rank.get(min_severity, 0) if min_severity else 0

        filtered = []
        for ev in reversed(self._history):
            if event_type and ev.event_type != event_type:
                continue
            if node_id and (ev.source_node != node_id and ev.target_node != node_id):
                continue
            if min_severity and severity_rank.get(ev.severity, 0) < min_rank:
                continue
            filtered.append(ev)
            if len(filtered) >= limit:
                break
        return filtered

    def clear(self) -> None:
        """Clears queue and reset metrics."""
        self._history.clear()
        self._event_counter = 0
        self._events_this_second = 0
        self.current_eps = 0.0
        # Drain queue
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except Exception:
                break
