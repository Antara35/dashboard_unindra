import threading
import time
import uuid

# In-memory dictionary untuk melacak status background task
_TASKS = {}
_LOCK = threading.Lock()


def create_task(name: str = "task") -> str:
    """Membuat task baru dan mengembalikan task_id unik."""
    task_id = f"{name}_{uuid.uuid4().hex[:8]}"
    with _LOCK:
        _TASKS[task_id] = {
            "id": task_id,
            "name": name,
            "status": "pending",  # 'pending', 'running', 'completed', 'error'
            "current": 0,
            "total": 100,
            "percent": 0,
            "message": "Menunggu proses dimulai...",
            "result": None,
            "error": None,
            "created_at": time.time(),
        }
    return task_id


def update_task(task_id: str, current: int = None, total: int = None, message: str = None, status: str = None, result=None, error: str = None):
    """Memperbarui status progress task."""
    with _LOCK:
        if task_id not in _TASKS:
            return
        t = _TASKS[task_id]
        if current is not None:
            t["current"] = current
        if total is not None:
            t["total"] = total
        if t["total"] > 0:
            t["percent"] = min(100, int((t["current"] / t["total"]) * 100))
        if message is not None:
            t["message"] = message
        if status is not None:
            t["status"] = status
        if result is not None:
            t["result"] = result
        if error is not None:
            t["error"] = error
            t["status"] = "error"


def get_task(task_id: str) -> dict:
    """Mengambil status progress task."""
    with _LOCK:
        return _TASKS.get(task_id, {"status": "not_found", "percent": 0, "message": "Task tidak ditemukan."})


def run_in_background(target_func, *args, **kwargs):
    """Menjalankan fungsi target di thread terpisah."""
    t = threading.Thread(target=target_func, args=args, kwargs=kwargs, daemon=True)
    t.start()
    return t
