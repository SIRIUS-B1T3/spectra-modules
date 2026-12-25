"""`scheduler` modülü: uygulama içi arka plan zamanlayıcı (`after`, `every`, `cancel`, `list_jobs`)."""
from __future__ import annotations

import threading
import time
import uuid
from typing import Any, Callable

__version__ = "1.0.0"
_LOCK = threading.RLock()
_JOBS: dict[str, dict[str, Any]] = {}
_EMIT: Callable[[str, dict[str, Any]], None] | None = None


def set_emitter(fn: Callable[[str, dict[str, Any]], None] | None) -> None:
    global _EMIT
    _EMIT = fn


def _fire(job_id: str, name: str, payload: Any) -> None:
    if _EMIT is not None:
        try:
            _EMIT("scheduler:tick", {"id": job_id, "name": name, "payload": payload, "ts": round(time.time(), 3)})
        except Exception:
            pass


def after(delay_seconds: float, name: str, payload: Any = None) -> str:
    delay = max(0.01, float(delay_seconds))
    job_id = uuid.uuid4().hex[:12]
    stop_ev = threading.Event()

    def _run():
        if not stop_ev.wait(delay):
            _fire(job_id, name, payload)
        with _LOCK:
            _JOBS.pop(job_id, None)

    th = threading.Thread(target=_run, daemon=True, name=f"sched-{job_id}")
    with _LOCK:
        _JOBS[job_id] = {"id": job_id, "name": name, "kind": "once", "interval": delay, "stop": stop_ev}
    th.start()
    return job_id


def every(interval_seconds: float, name: str, payload: Any = None) -> str:
    interval = max(0.05, float(interval_seconds))
    job_id = uuid.uuid4().hex[:12]
    stop_ev = threading.Event()

    def _run():
        while not stop_ev.wait(interval):
            _fire(job_id, name, payload)
        with _LOCK:
            _JOBS.pop(job_id, None)

    th = threading.Thread(target=_run, daemon=True, name=f"sched-{job_id}")
    with _LOCK:
        _JOBS[job_id] = {"id": job_id, "name": name, "kind": "interval", "interval": interval, "stop": stop_ev}
    th.start()
    return job_id


def cancel(job_id: str) -> bool:
    with _LOCK:
        job = _JOBS.pop(job_id, None)
    if job is None:
        return False
    job["stop"].set()
    return True


def list_jobs() -> list[dict[str, Any]]:
    with _LOCK:
        return [{"id": j["id"], "name": j["name"], "kind": j["kind"], "interval": j["interval"]} for j in _JOBS.values()]


def register(api) -> None:
    set_emitter(lambda ev, data: api.app.emit(ev, data))
    for fn in (after, every, cancel, list_jobs):
        api.bind(fn)
