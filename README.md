# RPA 管理后台（示例）

包含一个简单的后端（FastAPI + SQLModel）和前端（Vue3 + Vite）示例，演示如何记录影刀任务的店铺数据完成情况，并支持调用影刀重试任务。

运行说明：

后端（Python）

1. 进入 `backend` 目录。
2. 建议创建虚拟环境并安装依赖：

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
```

3. 设置环境变量（可选）：

在 `backend/.env` 中添加：

```
YINGDAO_API_URL=https://yingdao.example/api/run
YINGDAO_API_KEY=your_api_key_here
```

4. 启动后端：

```bash
uvicorn backend.main:app --reload --port 8000
```

前端（Vue3 + Vite）

1. 进入 `frontend` 目录并安装依赖：

```bash
cd frontend
npm install
npm run dev
```

前端默认会在 `http://localhost:5173`，前端会调用 `http://localhost:8000/tasks`。

说明
- `backend/rpa_client.py` 是调用影刀的占位实现，请根据实际影刀 API 文档调整请求格式与鉴权。
- 当前示例使用 SQLite 存储在 `backend/rpa_admin.db`。
