import json
import re
import time
from openai import OpenAI
from backend.config import settings, get_model

def get_llm_client() -> OpenAI:
    return OpenAI(api_key=settings.api_key, base_url=settings.base_url)

def llm_chat(
    system_prompt: str,
    user_message: str,
    response_format: dict = None,
    model: str = None,
    mode: str = None,
    max_retries: int = 3,
) -> str:
    client = get_llm_client()
    model = model or get_model(mode)
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]
    kwargs = {"model": model, "messages": messages, "temperature": 0.8}
    if response_format:
        kwargs["response_format"] = response_format

    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(**kwargs)
            content = response.choices[0].message.content
            if response_format and response_format.get("type") == "json_object":
                parsed = _parse_json(content)
                # Validate it's actually parseable
                json.loads(parsed)
                return parsed
            return content
        except (json.JSONDecodeError, ValueError) as e:
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
            else:
                raise

def _parse_json(text: str) -> str:
    """Try to parse JSON from response, handling markdown code blocks and extraneous text."""
    text = text.strip()

    # Extract first { ... } block
    first = text.find("{")
    last = text.rfind("}")
    if first != -1 and last != -1 and last > first:
        candidate = text[first : last + 1]
        try:
            json.loads(candidate)
            return candidate
        except json.JSONDecodeError:
            pass

    # Try extracting from markdown code block
    match = re.search(r"```(?:json)?\s*\n(.*?)\n```", text, re.DOTALL)
    if match:
        candidate = match.group(1).strip()
        try:
            json.loads(candidate)
            return candidate
        except json.JSONDecodeError:
            pass

    return text


def list_models() -> list[dict]:
    """获取 API 可用模型列表，不支持则返回空列表。"""
    try:
        client = get_llm_client()
        models = client.models.list()
        return [{"id": m.id, "name": m.id} for m in models.data]
    except Exception:
        return []
