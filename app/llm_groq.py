"""Chat model adapter for Groq (openai/gpt-oss-120b), used by the RAG pipeline.

Returns the raw JSON string; the pipeline parses and validates it. Provider errors are raised
unchanged so main.py can map them to 502/503.

FIX (likely cause of cut-off / empty answers): gpt-oss-120b is a REASONING model. Its hidden reasoning
tokens are counted inside max_completion_tokens. With the old limit of 1500 the model could spend most of
the budget thinking and the JSON answer was cut in the middle -> json.loads failed -> retry failed ->
the user saw the "I can't show an answer" fallback. Now: low reasoning effort + a much bigger budget, and
every call logs finish_reason / token usage so truncation is visible instead of silent.
"""
from __future__ import annotations

import logging
import os

from app import config  # noqa: F401  (loads .env)

if not logging.getLogger().handlers:        # uvicorn does not configure the root logger; make INFO logs visible
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(levelname)s %(name)s: %(message)s")

log = logging.getLogger("llm_groq")


def make_groq_generate(model: str | None = None, timeout_s: float = 60.0):
    from groq import Groq

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set")
    model = model or os.getenv("GROQ_CHAT_MODEL", "openai/gpt-oss-120b")
    effort = os.getenv("GROQ_REASONING_EFFORT", "low").strip().lower()      # low | medium | high
    max_tokens = int(os.getenv("GROQ_MAX_TOKENS", "4096"))
    client = Groq(api_key=api_key, timeout=timeout_s, max_retries=1)

    def generate(system: str, user: str) -> str:
        kwargs = dict(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format={"type": "json_object"},
            temperature=0.4,
            max_completion_tokens=max_tokens,
        )
        if "gpt-oss" in model and effort:
            kwargs["extra_body"] = {"reasoning_effort": effort}      # version-safe way to pass it
        resp = client.chat.completions.create(**kwargs)
        choice = resp.choices[0]
        text = (choice.message.content or "").strip()
        usage = getattr(resp, "usage", None)
        log.info("groq finish_reason=%s prompt_tokens=%s completion_tokens=%s reply_chars=%d",
                 choice.finish_reason, getattr(usage, "prompt_tokens", "?"),
                 getattr(usage, "completion_tokens", "?"), len(text))
        if choice.finish_reason == "length":
            log.warning("groq output was CUT at the token limit (%d). Raise GROQ_MAX_TOKENS or lower reasoning effort.",
                        max_tokens)
        return text

    generate.model_name = model  # type: ignore[attr-defined]
    return generate