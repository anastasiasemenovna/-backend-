from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from uuid import uuid4
from math import radians, sin, cos, atan2, sqrt
from datetime import datetime

app = FastAPI(title="Помощь рядом — MVP")

# ---------- «БД» в памяти ----------
users = {}       # id -> dict
tasks = {}       # id -> dict
responses = {}   # id -> dict

# ---------- модели ----------
class UserIn(BaseModel):
    name: str
    role: str = "customer"           # customer | helper
    lat: Optional[float] = None
    lon: Optional[float] = None
    skills: list[str] = []
    has_transport: bool = False
    is_available: bool = True

class TaskIn(BaseModel):
    customer_id: str
    description: str
    category: str                    # physical | transport | household | tools
    lat: float
    lon: float
    radius_m: int = 3000
    payment_type: str = "free"       # free | paid | barter
    price: Optional[float] = None
    helpers_needed: int = 1

class ResponseIn(BaseModel):
    helper_id: str
    message: str = ""

# ---------- гео ----------
def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    p1, p2 = radians(lat1), radians(lat2)
    dp = radians(lat2 - lat1)
    dl = radians(lon2 - lon1)
    a = sin(dp/2)**2 + cos(p1)*cos(p2)*sin(dl/2)**2
    return 2 * R * atan2(sqrt(a), sqrt(1 - a))

# ---------- статусная модель ----------
ALLOWED = {
    "DRAFT":       {"NOT ASSIGNED": ["customer"], "CANCELLED": ["customer"]},
    "NOT ASSIGNED":   {"ASSIGNED": ["customer"], "CANCELLED": ["customer"]},
    "ASSIGNED":    {"IN_PROGRESS": ["helper"], "PUBLISHED": ["system"],
                    "CANCELLED": ["customer"]},
    "IN_PROGRESS": {"DONE": ["customer"], "CANCELLED": ["customer"]},
    "DONE":        {"CLOSED": ["system"]},
}

def change_status(task, new_status, actor_role):
    allowed = ALLOWED.get(task["status"], {})
    if new_status not in allowed:
        raise HTTPException(400, f"недопустимый переход {task['status']} → {new_status}")
    if actor_role not in allowed[new_status]:
        raise HTTPException(403, "нет прав на переход")
    task["status"] = new_status

# ---------- эндпоинты ----------
@app.post("/users")
def create_user(u: UserIn):
    uid = str(uuid4())
    users[uid] = {"id": uid, **u.dict(), "rating": 0, "is_verified": True}
    return users[uid]

@app.get("/users/{uid}")
def get_user(uid: str):
    if uid not in users:
        raise HTTPException(404, "нет пользователя")
    return users[uid]

@app.post("/tasks")
def create_task(t: TaskIn):
    if t.customer_id not in users:
        raise HTTPException(404, "нет заказчика")
    tid = str(uuid4())
    tasks[tid] = {
        "id": tid, **t.dict(), 'status' : "DRAFT",
        "created_at": datetime.utcnow().isoformat(),
        "assigned_helpers": [],
    }
    return tasks[tid]

@app.get("/tasks/{tid}")
def get_task(tid: str):
    if tid not in tasks:
        raise HTTPException(404, "нет задания")
    return tasks[tid]

@app.post("/tasks/{tid}/publish")
def publish_task(tid: str):
    task = tasks.get(tid) or HTTPException(404)
    change_status(task, 'NOT ASSIGNED', "customer")
    return task

@app.get("/tasks/{tid}/candidates")
def candidates(tid: str):
    task = tasks.get(tid)
    if not task:
        raise HTTPException(404, "нет заявки")
    result = []
    for u in users.values():
        if u["role"] != "helper" or not u["is_available"]:
            continue
        if u["lat"] is None or u["lon"] is None:
            continue
        if task["category"] == "transport" and not u["has_transport"]:
            continue
        dist = haversine(u["lat"], u["lon"], task["lat"], task["lon"])
        if dist <= task["radius_m"]:
            result.append({
                "helper_id": u["id"], "name": u["name"],
                "distance_m": round(dist), "rating": u["rating"],
            })
    result.sort(key=lambda x: (x["distance_m"], -x["rating"]))
    return result[:50]

@app.post("/tasks/{tid}/responses")
def respond(tid: str, r: ResponseIn):
    task = tasks.get(tid)
    if not task:
        raise HTTPException(404, "нет заявки")
    if task["status"] != "NOT ASSIGNED":
        raise HTTPException(400, "заявка не опубликована")
    rid = str(uuid4())
    responses[rid] = {"id": rid, "task_id": tid, "helper_id": r.helper_id,
                      "message": r.message, "status": "pending"}
    return responses[rid]

@app.post("/tasks/{tid}/responses/{rid}/accept")
def accept(tid: str, rid: str):
    task = tasks.get(tid)
    resp = responses.get(rid)
    if not task or not resp:
        raise HTTPException(404, "нет данных")
    if resp["status"] != "pending":
        raise HTTPException(400, "отклик уже обработан")
    resp["status"] = "accepted"
    task["assigned_helpers"].append(resp["helper_id"])
    change_status(task, "ASSIGNED", "customer")
    return {"task": task, "response": resp}

@app.post("/tasks/{tid}/confirm-done")
def confirm_done(tid: str):
    task = tasks.get(tid)
    if not task:
        raise HTTPException(404, "нет заявки")
    change_status(task, "DONE", "customer")
    return task

@app.get("/tasks/{tid}")
def get_task(tid: str):
    if tid not in tasks:
        raise HTTPException(404, "нет заявки")
    return tasks[tid]

@app.get("/tasks")
def list_tasks():
    return list(tasks.values())