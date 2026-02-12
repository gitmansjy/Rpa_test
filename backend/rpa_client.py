import os
import logging
from typing import Optional, Dict, Any
import requests
from dotenv import load_dotenv

load_dotenv()

# 环境配置
YINGDAO_ACCESS_KEY_ID = os.getenv("YINGDAO_ACCESS_KEY_ID", os.getenv("ACCESS_KEY_ID", ""))
YINGDAO_ACCESS_KEY_SECRET = os.getenv("YINGDAO_ACCESS_KEY_SECRET", os.getenv("ACCESS_KEY_SECRET", ""))
YINGDAO_API_DOMAIN = os.getenv("YINGDAO_API_DOMAIN", "https://api.yingdao.com")

# 日志配置：同时输出到控制台和文件，便于调试
LOG_PATH = os.path.join(os.path.dirname(__file__), "rpa_client.log")
logger = logging.getLogger("rpa_client")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    fh = logging.FileHandler(LOG_PATH, encoding="utf-8")
    fh.setLevel(logging.INFO)
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    fmt = logging.Formatter("[%(asctime)s] %(levelname)s %(message)s")
    fh.setFormatter(fmt)
    ch.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(ch)


class RpaClient:
    def __init__(self, access_key_id: Optional[str] = None, access_key_secret: Optional[str] = None, api_domain: Optional[str] = None):
        self.access_key_id = access_key_id or YINGDAO_ACCESS_KEY_ID
        self.access_key_secret = access_key_secret or YINGDAO_ACCESS_KEY_SECRET
        self.api_domain = api_domain or YINGDAO_API_DOMAIN

    def _get_access_token(self) -> Optional[str]:
        """调用影刀 token 接口获取 accessToken。"""
        if not (self.access_key_id and self.access_key_secret):
            logger.warning("access key/secret 未配置，无法获取 access token")
            return None
        token_api = f"{self.api_domain}/oapi/token/v2/token/create"
        try:
            logger.info(f"请求 token 接口: {token_api}")
            resp = requests.get(token_api, params={"accessKeyId": self.access_key_id, "accessKeySecret": self.access_key_secret}, timeout=15)
            logger.info(f"token 接口返回状态: {resp.status_code}")
            resp.raise_for_status()
            data = resp.json()
            logger.info(f"token 接口返回 JSON: {data}")
            if data.get("code") == 200 and data.get("success"):
                return data["data"].get("accessToken")
            logger.warning("token 接口返回非成功状态")
            return None
        except Exception as e:
            logger.exception(f"获取 access token 异常: {e}")
            return None

    def trigger_task(self, *args, **kwargs) -> dict:
        return {"ok": False, "error": "trigger_task 已禁用：仅允许查询记录"}

    def list_run_records(self, start_time: Optional[int] = None, end_time: Optional[int] = None, page: int = 1, size: int = 20) -> dict:
        """查询影刀运行记录并记录请求/响应日志。"""
        token = self._get_access_token()
        if not token:
            return {"ok": False, "error": "无法获取 access token，请配置 access key/secret"}

        def to_ms(ts: Optional[int]):
            if ts is None:
                return None
            s = int(ts)
            if s < 1e11:
                return s * 1000
            return s

        s_ms = to_ms(start_time)
        e_ms = to_ms(end_time)

        url = f"{self.api_domain}/oapi/app/open/query/use/record/list"
        payload: Dict[str, Any] = {"page": page, "size": size}
        if s_ms:
            payload["startTime"] = s_ms
        if e_ms:
            payload["endTime"] = e_ms

        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json;charset=UTF-8"}
        try:
            logger.info(f"[RPA CLIENT] CALL URL: {url}")
            logger.info(f"[RPA CLIENT] PAYLOAD: {payload}")
            resp = requests.post(url, json=payload, headers=headers, timeout=20)
            logger.info(f"[RPA CLIENT] RESPONSE STATUS: {resp.status_code}")
            raw_text = resp.text
            logger.info(f"[RPA CLIENT] RESPONSE TEXT: {raw_text}")
            resp.raise_for_status()
            data = resp.json()
            logger.info(f"[RPA CLIENT] RESPONSE JSON: {data}")
            return {"ok": True, "response": data, "raw_response": raw_text}
        except Exception as e:
            logger.exception(f"[RPA CLIENT] ERROR: {e}")
            try:
                return {"ok": False, "error": str(e), "raw_response": resp.text}
            except Exception:
                return {"ok": False, "error": str(e)}


