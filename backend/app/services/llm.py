"""The AI. Three interchangeable providers behind one small interface:

  ChatCompletionsLLM  Gemini or Groq, via the widely used "chat completions" API shape
  BedrockLLM          Claude on Amazon Bedrock (kept for when the AWS account allows it)

All of them expose text() and structured(); the rest of the app never knows which one it has.
"""

import json
import re
import time
from abc import ABC, abstractmethod
from typing import TypeVar

import boto3
import httpx
from pydantic import BaseModel, ValidationError

from app.config import Settings, get_settings

T = TypeVar("T", bound=BaseModel)

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/openai"
GROQ_BASE = "https://api.groq.com/openai/v1"


class LLMError(RuntimeError):
    pass


def extract_json(text: str) -> dict:
    """Pull a JSON object out of a model reply, tolerating code fences and extra prose."""
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    candidate = fenced.group(1) if fenced else text[text.find("{") : text.rfind("}") + 1]
    if not candidate:
        raise LLMError("no JSON object in model reply")
    try:
        return json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise LLMError(f"invalid JSON from model: {exc}") from exc


class LLM(ABC):
    @abstractmethod
    def text(
        self,
        model_id: str,
        system: str,
        messages: list[dict],
        max_tokens: int = 2000,
        temperature: float = 0.2,
    ) -> str:
        """`messages` use one neutral format: [{"role": "user", "content": [{"text": "..."}]}]."""

    def structured(
        self,
        model_id: str,
        system: str,
        user_text: str,
        schema: type[T],
        max_tokens: int = 3000,
        retries: int = 1,
    ) -> T:
        """Ask for JSON matching `schema`. On a bad reply, retry once showing the error.

        Models are not trusted to return valid JSON, so the reply is always validated here.
        """
        messages = [{"role": "user", "content": [{"text": user_text}]}]
        last_error = ""
        for _ in range(retries + 1):
            reply = self.text(model_id, system, messages, max_tokens=max_tokens)
            try:
                return schema.model_validate(extract_json(reply))
            except (LLMError, ValidationError) as exc:
                last_error = str(exc)
                messages += [
                    {"role": "assistant", "content": [{"text": reply}]},
                    {
                        "role": "user",
                        "content": [
                            {"text": f"Invalid reply: {last_error}\nReturn only corrected JSON."}
                        ],
                    },
                ]
        raise LLMError(f"model did not return valid JSON after retry: {last_error}")


def _require_model(model_id: str) -> None:
    if not model_id:
        raise LLMError("model id is empty; set LLM_MODEL_FAST / LLM_MODEL_SMART in .env")


class BedrockLLM(LLM):
    def __init__(self, settings: Settings | None = None, client=None):
        self._settings = settings or get_settings()
        self._client = client or boto3.client(
            "bedrock-runtime", region_name=self._settings.aws_region
        )

    def text(self, model_id, system, messages, max_tokens=2000, temperature=0.2) -> str:
        if not model_id:
            raise LLMError(
                "model id is empty; set BEDROCK_MODEL_FAST / BEDROCK_MODEL_SMART in .env"
            )
        response = self._client.converse(
            modelId=model_id,
            system=[{"text": system}],
            messages=messages,
            inferenceConfig={"maxTokens": max_tokens, "temperature": temperature},
        )
        return "".join(
            block["text"] for block in response["output"]["message"]["content"] if "text" in block
        )


class ChatCompletionsLLM(LLM):
    """Any provider that speaks the "chat completions" API (Gemini, Groq and many others)."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        client: httpx.Client | None = None,
        max_retries: int = 4,
    ):
        if not api_key:
            raise LLMError("API key is empty; set GEMINI_API_KEY or GROQ_API_KEY in .env")
        self._http = client or httpx.Client(timeout=90)
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._max_retries = max_retries

    def text(self, model_id, system, messages, max_tokens=2000, temperature=0.2) -> str:
        _require_model(model_id)
        body = {
            "model": model_id,
            "messages": [{"role": "system", "content": system}]
            + [
                {"role": m["role"], "content": "".join(b["text"] for b in m["content"])}
                for m in messages
            ],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        for attempt in range(self._max_retries + 1):
            response = self._http.post(self._url, json=body, headers=self._headers)
            if response.status_code == 429 and attempt < self._max_retries:
                # Free tiers limit tokens per minute. Back off longer each time (capped), and
                # never wait less than the provider asked for.
                asked = float(response.headers.get("retry-after", 0))
                time.sleep(min(max(asked, 3 * 2**attempt), 20))
                continue
            if response.is_error:
                # Show the provider's reason, never the request (it holds the API key header).
                raise LLMError(f"provider error {response.status_code}: {response.text[:300]}")
            try:
                return response.json()["choices"][0]["message"]["content"] or ""
            except (KeyError, IndexError, ValueError) as exc:
                raise LLMError(f"unexpected reply shape: {response.text[:200]}") from exc
        raise LLMError("provider kept rate-limiting; wait a minute and try again")


def make_llm(settings: Settings | None = None) -> LLM:
    s = settings or get_settings()
    if s.llm_provider == "bedrock":
        return BedrockLLM(s)
    if s.llm_provider == "groq":
        return ChatCompletionsLLM(GROQ_BASE, s.groq_api_key)
    return ChatCompletionsLLM(GEMINI_BASE, s.gemini_api_key)
