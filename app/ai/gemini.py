"""Async wrapper around the Google Gen AI SDK, with retries and clear errors."""

from __future__ import annotations

import asyncio
import logging
import random

from google import genai
from google.genai import errors, types

from .models import is_text_model, normalize, pick_model

logger = logging.getLogger(__name__)


class AIError(Exception):
    """Base class for every failure the handlers know how to explain."""


class AIKeyError(AIError):
    """The API key is missing, invalid or not allowed."""


class AIRateLimitError(AIError):
    """Gemini is rate limiting us right now."""


class AIModelError(AIError):
    """The requested model does not exist on this key."""


class AISafetyError(AIError):
    """The model refused the request."""


class AIEmptyError(AIError):
    """The model returned no text."""


class AIResult:
    __slots__ = ("text", "model", "truncated")

    def __init__(self, text: str, model: str, truncated: bool = False) -> None:
        self.text = text
        self.model = model
        self.truncated = truncated

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"AIResult(model={self.model!r}, chars={len(self.text)}, truncated={self.truncated})"


class GeminiService:
    """One place that talks to Gemini so handlers only deal with AIError."""

    def __init__(
        self,
        api_key: str,
        default_model: str,
        fallback_model: str = "",
        temperature: float = 0.8,
        timeout_seconds: float = 45.0,
        client: object | None = None,
    ) -> None:
        self._client = client or genai.Client(
            api_key=api_key, http_options=types.HttpOptions(timeout=int(timeout_seconds * 1000))
        )
        self.default_model = default_model
        self.fallback_model = fallback_model
        self.temperature = temperature

    # ------------------------------------------------------------------ public
    async def generate(
        self,
        contents: list[types.Content],
        system_instruction: str,
        max_output_tokens: int = 4096,
        temperature: float | None = None,
        model: str | None = None,
    ) -> AIResult:
        if not contents:
            raise AIEmptyError("no contents to send")

        models = [model or self.default_model]
        if self.fallback_model and self.fallback_model not in models:
            models.append(self.fallback_model)

        last_error: Exception | None = None
        for index, model_name in enumerate(models):
            attempts = 3 if index == 0 else 2
            for attempt in range(attempts):
                try:
                    response = await self._client.aio.models.generate_content(
                        model=model_name,
                        contents=contents,
                        config=types.GenerateContentConfig(
                            system_instruction=system_instruction,
                            temperature=self.temperature if temperature is None else temperature,
                            max_output_tokens=max_output_tokens,
                        ),
                    )
                    try:
                        return self._read_response(response, model_name)
                    except AIEmptyError:
                        # Thinking models can spend the whole budget before writing a word.
                        if max_output_tokens >= 4096:
                            raise
                        response = await self._client.aio.models.generate_content(
                            model=model_name,
                            contents=contents,
                            config=types.GenerateContentConfig(
                                system_instruction=system_instruction,
                                temperature=self.temperature if temperature is None else temperature,
                                max_output_tokens=4096,
                            ),
                        )
                        return self._read_response(response, model_name)
                except AIError:
                    # Safety blocks, key problems and model errors are final; never retried.
                    raise
                except errors.ClientError as exc:
                    last_error = exc
                    code = int(getattr(exc, "code", 0) or 0)
                    message = str(getattr(exc, "message", exc))
                    if code == 429:
                        await self._sleep(attempt)
                        continue
                    if code in (401, 403) or "API key not valid" in message or "API_KEY_INVALID" in message:
                        raise AIKeyError(message) from exc
                    if code == 404:
                        raise AIModelError(f"{model_name}: {message}") from exc
                    if code == 400:
                        raise AIError(f"400: {message}") from exc
                    raise AIError(f"{code}: {message}") from exc
                except errors.ServerError as exc:
                    last_error = exc
                    await self._sleep(attempt)
                    continue
                except (asyncio.TimeoutError, TimeoutError) as exc:
                    last_error = exc
                    await self._sleep(attempt)
                    continue
                except Exception as exc:  # network hiccups from httpx and friends
                    last_error = exc
                    logger.warning("Gemini call failed (%s): %s", model_name, exc)
                    await self._sleep(attempt)
                    continue

        if isinstance(last_error, errors.ClientError) and int(getattr(last_error, "code", 0) or 0) == 429:
            raise AIRateLimitError(str(last_error))
        raise AIError(str(last_error) if last_error else "unknown Gemini failure")

    async def available_models(self) -> list[str]:
        """Every model this key can actually call, straight from the API."""
        names: list[str] = []
        pager = await self._client.aio.models.list()
        async for model in pager:
            actions = getattr(model, "supported_actions", None) or []
            if actions and "generateContent" not in actions:
                continue
            names.append(normalize(getattr(model, "name", "") or ""))
        return [name for name in names if name]

    async def resolve_model(self, preferred: str) -> tuple[str, list[str]]:
        """Use the configured model when the key has it, otherwise the best free text model."""
        available = await self.available_models()
        chosen = pick_model(available, preferred)
        if chosen is None:
            raise AIModelError("no text model available on this key")
        return chosen, available

    async def health_check(self) -> tuple[bool, str]:
        """Small round trip used by the setup script and the owner panel."""
        try:
            result = await self.generate(
                contents=[types.Content(role="user", parts=[types.Part.from_text(text="قول تمام")])],
                system_instruction="رد بكلمة واحدة.",
                max_output_tokens=32,
            )
            return True, f"{result.model}: {result.text[:60]}"
        except AIError as exc:
            return False, str(exc)

    # ----------------------------------------------------------------- private
    @staticmethod
    async def _sleep(attempt: int) -> None:
        delay = min(2.0 * (attempt + 1), 6.0) + random.uniform(0, 0.6)
        await asyncio.sleep(delay)

    @staticmethod
    def _read_response(response: object, model_name: str) -> AIResult:
        feedback = getattr(response, "prompt_feedback", None)
        if feedback is not None and getattr(feedback, "block_reason", None):
            raise AISafetyError(f"blocked: {feedback.block_reason}")

        text = ""
        try:
            text = getattr(response, "text", "") or ""
        except Exception:  # .text raises when there is no text part
            text = ""

        truncated = False
        candidates = getattr(response, "candidates", None) or []
        if not text and candidates:
            parts = getattr(candidates[0], "content", None)
            parts = getattr(parts, "parts", None) or []
            text = "".join(getattr(part, "text", "") or "" for part in parts)
        if candidates:
            reason = getattr(candidates[0], "finish_reason", None)
            if reason is not None and "MAX_TOKENS" in str(reason):
                truncated = True

        if not text.strip():
            raise AIEmptyError("empty response")
        return AIResult(text=text.strip(), model=model_name, truncated=truncated)
