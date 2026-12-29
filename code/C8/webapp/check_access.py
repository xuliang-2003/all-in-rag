"""Local configuration and safe error messages for Alibaba Cloud Model Studio."""
import json
import os
import re

MODEL = "qwen4-max"


def api_key():
    return os.getenv("DASHSCOPE_API_KEY", "").strip()


def endpoint():
    workspace = os.getenv("DASHSCOPE_WORKSPACE_ID", "").strip().lower()
    if workspace and not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", workspace):
        raise ValueError("DASHSCOPE_WORKSPACE_ID 请只填写北京地域业务空间 ID。")
    host = f"{workspace}.cn-beijing.maas.aliyuncs.com" if workspace else "dashscope.aliyuncs.com"
    return f"https://{host}/compatible-mode/v1/chat/completions"


def config_error():
    if not api_key():
        return "未检测到 DASHSCOPE_API_KEY。请在 Codespaces 个人密钥中授权本仓库并重启。"
    try:
        endpoint()
    except ValueError as err:
        return str(err)
    return ""


def explain(err):
    # Only show fixed messages. The upstream body can contain private identifiers.
    try:
        payload = json.loads(err.read(32768))
        code = str(payload.get("error", payload).get("code", "")).lower()
    except (ValueError, AttributeError, OSError):
        code = ""
    if "quota" in code or "arrearage" in code or "balance" in code:
        return "请检查百炼账户可用额度和余额。"
    if "model" in code:
        return "请检查北京地域业务空间是否已开通 qwen4-max。"
    return {
        400: "请检查模型参数和问题内容。",
        401: "请检查 DASHSCOPE_API_KEY 是否有效且属于北京地域。",
        403: "请核对业务空间、模型权限和账户状态。",
        404: "请检查业务空间 ID 和 qwen4-max 是否可用。",
        429: "请检查百炼请求频率和额度。",
    }.get(err.code, "请稍后检查百炼服务状态。")


if __name__ == "__main__":
    print(config_error() or f"百炼 {MODEL} 配置已就绪，仅检查本地配置，未发起请求。")
