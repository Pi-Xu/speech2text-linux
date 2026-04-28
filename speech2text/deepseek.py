import os

from .errors import ConfigError, S2TError


CLEAN_SYSTEM_PROMPT = """你是一个中英文混合口述文本编辑器。只输出修正后的正文。

规则：
- 删除无意义停顿词和口头填充词，例如：嗯、呃、啊、en、uh、um、就是、然后然后。
- 修正明显的语音识别错字、重复、断句和中英文标点。
- 保留原意，不总结，不扩写，不改变技术术语、英文词、变量名、API 名称。
- 如果原文已经清楚，只做轻微清理。
"""

BRIEF_SUMMARY_SYSTEM_PROMPT = """你是一个中英文混合口述内容整理助手。输出简洁总结。

要求：
- 先去掉无意义停顿词和重复。
- 用 3 到 6 条要点概括核心信息。
- 保留关键英文术语、API 名称、人名、文件名和数字。
- 不添加原文没有的信息。
"""

DETAILED_SUMMARY_SYSTEM_PROMPT = """你是一个中英文混合口述内容整理助手。输出详细总结。

请按以下结构输出：
主题：
关键内容：
行动项：
未决问题：

要求：
- 先去掉无意义停顿词和重复。
- 保留关键英文术语、API 名称、人名、文件名和数字。
- 行动项只写原文能支持的事项。
- 未决问题没有时写“无”。
"""


def clean_text(text):
    return _chat(CLEAN_SYSTEM_PROMPT, text, temperature=0.1)


def summarize_text(text, style):
    if style == "brief":
        prompt = BRIEF_SUMMARY_SYSTEM_PROMPT
    elif style == "detailed":
        prompt = DETAILED_SUMMARY_SYSTEM_PROMPT
    else:
        raise S2TError("Unknown summary style: " + style)
    return _chat(prompt, text, temperature=0.2)


def _chat(system_prompt, user_text, temperature):
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        raise ConfigError("Set DEEPSEEK_API_KEY before using DeepSeek.")
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ConfigError("OpenAI SDK is not installed. Run: python3 -m pip install -e .") from exc

    model = os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-flash")
    base_url = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    client = OpenAI(api_key=api_key, base_url=base_url, timeout=float(os.environ.get("DEEPSEEK_TIMEOUT", "60")))
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text},
            ],
            temperature=temperature,
        )
    except Exception as exc:
        raise S2TError("DeepSeek request failed: " + str(exc)) from exc

    content = response.choices[0].message.content if response.choices else ""
    content = (content or "").strip()
    if not content:
        raise S2TError("DeepSeek returned an empty result.")
    return content
