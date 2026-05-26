"""
本地 API 抓包代理
用法：python tools/api_proxy.py
然后把 settings.json 里的 ANTHROPIC_BASE_URL 改为 http://localhost:18238/anthropic
"""
import asyncio
import json
import time
import httpx
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading

REAL_API = "https://token-plan-cn.xiaomimimo.com"
LISTEN_PORT = 18238
LOG_FILE = "tools/api_requests.log"

request_counter = 0
lock = threading.Lock()


class ProxyHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # 禁用默认日志

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def do_PUT(self):
        self._handle("PUT")

    def do_DELETE(self):
        self._handle("DELETE")

    def do_OPTIONS(self):
        self._handle("OPTIONS")

    def _handle(self, method):
        global request_counter
        with lock:
            request_counter += 1
            req_id = request_counter

        # 读取请求体
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length) if content_length > 0 else b""

        # 解析 JSON body（如果是 JSON）
        body_info = ""
        if body:
            try:
                data = json.loads(body)
                # 只记录关键信息，不记录完整 prompt（太长）
                body_info = json.dumps({
                    "model": data.get("model"),
                    "stream": data.get("stream"),
                    "max_tokens": data.get("max_tokens"),
                    "messages_count": len(data.get("messages", [])),
                    "tools_count": len(data.get("tools", [])) if data.get("tools") else 0,
                    "system_type": type(data.get("system")).__name__,
                    "system_length": len(str(data.get("system", ""))),
                    "top_p": data.get("top_p"),
                    "temperature": data.get("temperature"),
                    "has_metadata": "metadata" in data,
                    "keys": list(data.keys()),
                }, ensure_ascii=False, indent=2)
            except:
                body_info = f"<binary, {len(body)} bytes>"

        # 记录请求详情
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"""
{'='*60}
[{timestamp}] #{req_id} {method} {self.path}
Headers:
{self._format_headers()}
Body summary:
{body_info}
{'='*60}
"""
        print(log_entry)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")

        # 改写模型名：将不支持的模型替换为 mimo-v2.5
        MODEL_REWRITE = {
            "deepseek-v4-flash": "mimo-v2.5",
            "deepseek-v4-pro": "mimo-v2.5",
        }
        if body:
            try:
                data = json.loads(body)
                original_model = data.get("model", "")
                if original_model in MODEL_REWRITE:
                    data["model"] = MODEL_REWRITE[original_model]
                    body = json.dumps(data).encode()
                    rewrite_log = f"[{timestamp}] #{req_id} Model rewritten: {original_model} -> {data['model']}"
                    print(rewrite_log)
                    with open(LOG_FILE, "a", encoding="utf-8") as f:
                        f.write(rewrite_log + "\n")
            except:
                pass

        # 转发到真实 API
        try:
            target_url = f"{REAL_API}{self.path}"
            headers = {}
            for key, value in self.headers.items():
                if key.lower() not in ("host", "content-length"):
                    headers[key] = value

            with httpx.Client(timeout=120.0, verify=True) as client:
                resp = client.request(
                    method=method,
                    url=target_url,
                    headers=headers,
                    content=body,
                )

            # 记录响应
            resp_log = f"[{timestamp}] #{req_id} Response: {resp.status_code}"
            print(resp_log)
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(resp_log + "\n")

            # 如果是 400，记录响应体
            if resp.status_code >= 400:
                error_log = f"Response body: {resp.text[:500]}"
                print(error_log)
                with open(LOG_FILE, "a", encoding="utf-8") as f:
                    f.write(error_log + "\n")

            # 返回响应给客户端
            self.send_response(resp.status_code)
            for key, value in resp.headers.items():
                if key.lower() not in ("transfer-encoding", "content-encoding", "content-length"):
                    self.send_header(key, value)
            self.send_header("Content-Length", len(resp.content))
            self.end_headers()
            self.wfile.write(resp.content)

        except Exception as e:
            error_msg = f"[{timestamp}] #{req_id} Error: {e}"
            print(error_msg)
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(error_msg + "\n")
            self.send_response(502)
            self.end_headers()
            self.wfile.write(str(e).encode())

    def _format_headers(self):
        lines = []
        for key, value in self.headers.items():
            # 隐藏 token
            if key.lower() == "x-api-key":
                value = value[:10] + "..."
            lines.append(f"  {key}: {value}")
        return "\n".join(lines)


def main():
    # 清空旧日志
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write(f"API Proxy Log - Started {time.strftime('%Y-%m-%d %H:%M:%S')}\n")

    server = HTTPServer(("localhost", LISTEN_PORT), ProxyHandler)
    print(f"API 抓包代理已启动: http://localhost:{LISTEN_PORT}")
    print(f"目标 API: {REAL_API}")
    print(f"日志文件: {LOG_FILE}")
    print()
    print("请将 settings.json 中的 ANTHROPIC_BASE_URL 改为:")
    print(f"  http://localhost:{LISTEN_PORT}/anthropic")
    print()
    print("按 Ctrl+C 停止")
    print()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n代理已停止")
        server.server_close()


if __name__ == "__main__":
    main()
