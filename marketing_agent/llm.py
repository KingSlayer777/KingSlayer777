"""Claude calls that return validated, structured data."""
from __future__ import annotations

from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLM(Protocol):
    def structured(self, system: str, prompt: str, schema: type[T]) -> T: ...


class RefusalError(RuntimeError):
    pass


class ClaudeLLM:
    def __init__(self, api_key: str, model: str = "claude-haiku-5-5", effort: str = "medium"):
        import anthropic

        self._client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.effort = effort

    def structured(self, system: str, prompt: str, schema: type[T]) -> T:
        request = dict(
            model=self.model,
            max_tokens=16000,
            output_config={"effort": self.effort},
            output_format=schema,
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        if self.model.startswith("claude-haiku"):
            # Haiku has no server-side refusal fallback; a refusal is reported below.
            response = self._client.messages.parse(**request)
        else:
            # If a safety classifier declines, the API retries on a fallback model.
            response = self._client.beta.messages.parse(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", **request)
        if response.stop_reason == "refusal":
            raise RefusalError(f"Claude declined the request: {response.stop_details}")
        if response.parsed_output is None:
            raise RuntimeError(f"No structured output (stop_reason={response.stop_reason})")
        return response.parsed_output
