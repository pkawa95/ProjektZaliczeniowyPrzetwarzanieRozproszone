# api_gateway.py
from typing import Optional

import httpx
from fastapi import FastAPI, Request, HTTPException, status, Header
from fastapi.responses import JSONResponse

AUTH_URL = "http://127.0.0.1:8001"
TASK_URL = "http://127.0.0.1:8002"
LOG_URL = "http://127.0.0.1:8003"

app = FastAPI(title="API Gateway")


async def log_action(service: str, action: str, user: Optional[str] = None, details: str = ""):
    async with httpx.AsyncClient() as client:
        try:
            await client.post(
                f"{LOG_URL}/logs",
                json={
                    "service": service,
                    "action": action,
                    "user": user,
                    "details": details,
                },
                timeout=5.0,
            )
        except Exception:
            # w razie problemów z logami – nie blokujemy reszty
            pass


@app.post("/auth/register")
async def gateway_register(request: Request):
    body = await request.body()
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{AUTH_URL}/register", content=body, headers={"Content-Type": "application/json"})
    if resp.status_code == 201:
        data = resp.json()
        await log_action("auth_service", "register", user=data.get("username"), details="User registered")
    return JSONResponse(content=resp.json(), status_code=resp.status_code)


@app.post("/auth/login")
async def gateway_login(request: Request):
    form = await request.form()
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{AUTH_URL}/login", data=form)
    if resp.status_code == 200:
        data = resp.json()
        await log_action("auth_service", "login", details="User logged in (token issued)")
    return JSONResponse(content=resp.json(), status_code=resp.status_code)


@app.get("/auth/me")
async def gateway_me(token: str):
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{AUTH_URL}/me", params={"token": token})
    return JSONResponse(content=resp.json(), status_code=resp.status_code)


# --------- SUBJECTS ---------


@app.post("/subjects")
async def gateway_create_subject(request: Request, authorization: str = Header(None)):
    if authorization is None:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    body = await request.body()
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{TASK_URL}/subjects",
            content=body,
            headers={"Content-Type": "application/json", "Authorization": authorization},
        )
    if resp.status_code == 201:
        await log_action("task_service", "create_subject", details=resp.text)
    return JSONResponse(content=resp.json(), status_code=resp.status_code)


@app.get("/subjects")
async def gateway_list_subjects(authorization: str = Header(None)):
    if authorization is None:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{TASK_URL}/subjects",
            headers={"Authorization": authorization},
        )
    return JSONResponse(content=resp.json(), status_code=resp.status_code)


@app.delete("/subjects/{subject_id}")
async def gateway_delete_subject(subject_id: int, authorization: str = Header(None)):
    if authorization is None:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    async with httpx.AsyncClient() as client:
        resp = await client.delete(
            f"{TASK_URL}/subjects/{subject_id}",
            headers={"Authorization": authorization},
        )
    if resp.status_code == 204:
        await log_action("task_service", "delete_subject", details=f"subject_id={subject_id}")
        return JSONResponse(content={"detail": "Deleted"}, status_code=204)
    return JSONResponse(content=resp.json(), status_code=resp.status_code)


# --------- TASKS ---------


@app.post("/tasks")
async def gateway_create_task(request: Request, authorization: str = Header(None)):
    if authorization is None:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    body = await request.body()
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{TASK_URL}/tasks",
            content=body,
            headers={"Content-Type": "application/json", "Authorization": authorization},
        )
    if resp.status_code == 201:
        await log_action("task_service", "create_task", details=resp.text)
    return JSONResponse(content=resp.json(), status_code=resp.status_code)


@app.get("/tasks")
async def gateway_list_tasks(authorization: str = Header(None)):
    if authorization is None:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{TASK_URL}/tasks",
            headers={"Authorization": authorization},
        )
    return JSONResponse(content=resp.json(), status_code=resp.status_code)


@app.delete("/tasks/{task_id}")
async def gateway_delete_task(task_id: int, authorization: str = Header(None)):
    if authorization is None:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    async with httpx.AsyncClient() as client:
        resp = await client.delete(
            f"{TASK_URL}/tasks/{task_id}",
            headers={"Authorization": authorization},
        )
    if resp.status_code == 204:
        await log_action("task_service", "delete_task", details=f"task_id={task_id}")
        return JSONResponse(content={"detail": "Deleted"}, status_code=204)
    return JSONResponse(content=resp.json(), status_code=resp.status_code)


# --------- LOGS ---------


@app.get("/logs")
async def gateway_list_logs(limit: int = 100):
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{LOG_URL}/logs", params={"limit": limit})
    return JSONResponse(content=resp.json(), status_code=resp.status_code)


@app.get("/")
async def root():
    return {"message": "API Gateway – use /auth, /subjects, /tasks, /logs"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api_gateway:app", host="0.0.0.0", port=8000)
