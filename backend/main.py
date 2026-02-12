from fastapi import FastAPI, HTTPException, BackgroundTasks
from typing import Optional
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlmodel import select
from datetime import datetime

from .database import init_db, get_session
from .models import Shop, Task, TaskRun
from .rpa_client import RpaClient

app = FastAPI(title="RPA 管理后台 API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

rpa_client = RpaClient()


class RerunResult(BaseModel):
    ok: bool
    message: str
    run_id: Optional[int] = None


@app.on_event("startup")
def on_startup():
    init_db()
    # seed sample data when empty
    with get_session() as s:
        shops = s.exec(select(Shop)).all()
        if not shops:
            shop = Shop(name="示例店铺", code="demo_shop_1")
            s.add(shop)
            s.commit()
            s.refresh(shop)
            # 示例任务包含 YingDao 所需的 schedule_uuid 与 robot_uuid，便于本地测试
            t = Task(
                name="抓取商品销量",
                schedule_uuid="decb6eed-3733-427a-9131-c33686649bf8",
                robot_uuid="a6551812-f256-4e1b-b5ce-e56b90b1ade4",
                shop_id=shop.id,
                last_status="never",
            )
            s.add(t)
            s.commit()


@app.get("/tasks")
def list_tasks():
    with get_session() as s:
        tasks = s.exec(select(Task)).all()
        result = []
        for t in tasks:
            shop = s.get(Shop, t.shop_id) if t.shop_id else None
            last_run = s.exec(select(TaskRun).where(TaskRun.task_id == t.id).order_by(TaskRun.started_at.desc())).first()
            result.append({
                "id": t.id,
                "name": t.name,
                "shop_id": t.shop_id,
                "shop_name": shop.name if shop else None,
                "last_status": t.last_status,
                "last_run_at": t.last_run_at,
                "last_run": last_run and {
                    "status": last_run.status,
                    "started_at": last_run.started_at,
                    "finished_at": last_run.finished_at,
                },
            })
        return result


def _do_rerun(run_db_id: int):
    with get_session() as s:
        run = s.get(TaskRun, run_db_id)
        if not run:
            return {"ok": False, "message": "Run record 不存在"}
        task = s.get(Task, run.task_id)
        if not task:
            run.status = "failed"
            run.detail = "关联任务不存在"
            run.finished_at = datetime.utcnow()
            s.add(run)
            s.commit()
            return {"ok": False, "message": "任务不存在"}

        # 标记开始
        run.started_at = datetime.utcnow()
        run.status = "running"
        s.add(run)
        s.commit()

        # build payload for RPA using task schedule_uuid and robot_uuid
        if not task.schedule_uuid or not task.robot_uuid:
            run.status = "failed"
            run.detail = "缺少 schedule_uuid 或 robot_uuid，无法触发影刀任务"
            run.finished_at = datetime.utcnow()
            s.add(run)
            s.commit()
            return {"ok": False, "message": run.detail}

        payload = {
            "schedule_uuid": task.schedule_uuid,
            "robot_uuid": task.robot_uuid,
            "params": [{"name": "shop_id", "value": str(task.shop_id), "type": "str"}]
        }
        res = rpa_client.trigger_task(payload)

        run.finished_at = datetime.utcnow()
        if res.get("ok"):
            run.status = "success"
            run.detail = str(res.get("response"))
            # 保存外部 run id（若有）
            if res.get("run_id"):
                run.external_run_id = str(res.get("run_id"))
            task.last_status = "success"
            task.last_run_at = run.finished_at
        else:
            run.status = "failed"
            run.detail = res.get("error")
            task.last_status = "failed"
            task.last_run_at = run.finished_at

        s.add(run)
        s.add(task)
        s.commit()
        return {"ok": res.get("ok", False), "message": run.detail or "finished"}


@app.post("/tasks/{task_id}/rerun", response_model=RerunResult)
def rerun_task(task_id: int, background_tasks: BackgroundTasks):
    with get_session() as s:
        task = s.get(Task, task_id)
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")
        # 创建本地 run 记录为 queued
        run = TaskRun(task_id=task.id, started_at=datetime.utcnow(), status="queued")
        s.add(run)
        s.commit()
        s.refresh(run)

    # 加入后台执行并传入本地 run id，后台函数会更新 run 记录
    background_tasks.add_task(_do_rerun, run.id)
    return {"ok": True, "message": "任务已加入重试队列", "run_id": run.id}


@app.get("/tasks/{task_id}/runs")
def list_task_runs(task_id: int):
    with get_session() as s:
        task = s.get(Task, task_id)
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")
        runs = s.exec(select(TaskRun).where(TaskRun.task_id == task_id).order_by(TaskRun.started_at.desc())).all()
        result = []
        for r in runs:
            result.append({
                "id": r.id,
                "task_id": r.task_id,
                "started_at": r.started_at,
                "finished_at": r.finished_at,
                "status": r.status,
                "detail": r.detail,
                "external_run_id": r.external_run_id,
            })
        return result


@app.get("/external/runs")
def external_runs(start: Optional[int] = None, end: Optional[int] = None, page: int = 1, size: int = 20):
    """代理查询影刀运行记录，时间戳支持秒或毫秒（默认近一天）。"""
    # 默认近一天
    import time
    if start is None and end is None:
        end = int(time.time() * 1000)
        start = end - 24 * 3600 * 1000

    res = rpa_client.list_run_records(start_time=start, end_time=end, page=page, size=size)
    # 打印调试信息到后端控制台
    print(f"[MAIN] external_runs result: {res}")
    if not res.get("ok"):
        # 包含 raw_response 如果有的话
        detail = res.get("error")
        if res.get("raw_response"):
            detail = f"{detail} | raw_response: {res.get('raw_response')[:200]}"
        raise HTTPException(status_code=500, detail=detail)
    # 返回 response（并附上原始文本以便前端查看）
    out = res.get("response")
    if isinstance(out, dict):
        out["_raw_response"] = res.get("raw_response")
    return out
