"""
mitmproxy 抓包脚本
记录所有发往 xiaomimimo 的请求详情，对比主 Agent 和子 Agent 的差异
"""
import json
import time

LOG_FILE = "tools/api_requests.log"
TARGET = "token-plan-cn.xiaomimimo.com"

request_counter = 0


def request(flow):
    global request_counter
    if TARGET not in flow.request.host:
        return

    request_counter += 1
    req_id = request_counter
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

    # 请求头（隐藏 token）
    headers_str = ""
    for name, value in flow.request.headers.items():
        if name.lower() == "x-api-key":
            value = value[:10] + "..."
        headers_str += f"  {name}: {value}\n"

    # 请求体分析
    body_info = ""
    if flow.request.content:
        try:
            data = json.loads(flow.request.content)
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
                "keys": list(data.keys()),
            }, ensure_ascii=False, indent=2)
        except:
            body_info = f"<binary, {len(flow.request.content)} bytes>"

    entry = f"""
{'='*60}
[{timestamp}] #{req_id} {flow.request.method} {flow.request.path}
Host: {flow.request.host}:{flow.request.port}
Headers:
{headers_str}Body summary:
{body_info}
{'='*60}
"""
    print(entry)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(entry + "\n")

    # 存储 req_id 用于 response 关联
    flow.metadata["req_id"] = req_id
    flow.metadata["timestamp"] = timestamp


def response(flow):
    if TARGET not in flow.request.host:
        return

    req_id = flow.metadata.get("req_id", "?")
    timestamp = flow.metadata.get("timestamp", "")
    status = flow.response.status_code

    resp_log = f"[{timestamp}] #{req_id} Response: {status}"
    print(resp_log)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(resp_log + "\n")

    if status >= 400:
        body_text = flow.response.text[:500]
        error_log = f"Response body: {body_text}"
        print(error_log)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(error_log + "\n")
