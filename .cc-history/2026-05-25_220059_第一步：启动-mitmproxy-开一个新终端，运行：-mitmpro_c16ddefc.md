# Claude Code Session

| Field | Value |
|---|---|
| **Project** | `C:\Users-hh\Desktop-work-text-writter` |
| **Session ID** | `c16ddefc-fa5c-4930-bead-cc4289472cbf` |
| **Working Dir** | `C:\Users\hh\Desktop\work\text\writter` |
| **Started** | 2026/5/25 22:00:59 |
| **Last Updated** | 2026/5/25 22:00:59 |
| **Messages** | 1 |

---

## User <sup>2026/5/25 22:00:59</sup>

第一步：启动 mitmproxy

  开一个新终端，运行：
  mitmproxy -p 8080 --set confdir=~/.mitmproxy -s C:\Users\hh\Desktop\work\text\writter\tools\mitm_logger.py

  启动后它会自动生成证书，先保持运行。

  第二步：安装 mitmproxy 证书

  mitmproxy 启动后会生成 CA 证书，需要信任它才能解密 HTTPS。

  certutil -addstore -f "ROOT" %USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem

  第三步：配置 Claude Code 走代理

  在 settings.json 的 env 里加两个代理变量：

  "HTTP_PROXY": "http://127.0.0.1:8080",
  "HTTPS_PROXY": "http://127.0.0.1:8080"全部由你来操作C:\Windows\System32>certutil -addstore -f "ROOT" %USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem
ROOT "受信任的根证书颁发机构"
签名与公钥匹配
证书 "mitmproxy" 添加到存储。
CertUtil: -addstore 命令成功完成。


---
