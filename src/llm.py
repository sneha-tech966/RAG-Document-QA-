"""Provider-pluggable LLM interface."""

import os
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()


@dataclass
class LLMResponse:
    """Standardized response from any LLM provider."""

    text: str
    input_tokens: int = 0
    output_tokens: int = 0


class BaseLLM(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    def generate(self, prompt: str, temperature: float = 0.0, max_tokens: int = 512) -> LLMResponse:
        """Generate a text response for the given prompt."""


class GeminiLLM(BaseLLM):
    """Google Gemini API implementation using the official google-genai SDK."""

    def __init__(self, model_name: str = "gemini-3.5-flash-lite") -> None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set in environment or .env file.")
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name

    def generate(self, prompt: str, temperature: float = 0.0, max_tokens: int = 512) -> LLMResponse:
        for attempt in range(4):
            try:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=temperature,
                        max_output_tokens=max_tokens,
                    ),
                )
                usage = response.usage_metadata
                return LLMResponse(
                    text=(response.text or "").strip(),
                    input_tokens=getattr(usage, "prompt_token_count", 0) or 0,
                    output_tokens=getattr(usage, "candidates_token_count", 0) or 0,
                )
            except Exception as exc:
                err_str = str(exc)
                if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "503" in err_str or "UNAVAILABLE" in err_str:
                    wait_s = 20 * (attempt + 1)
                    time.sleep(wait_s)
                    continue
                raise
        raise RuntimeError("Gemini API rate limit exceeded after retries.")


def get_llm(provider: str | None = None, model_name: str = "gemini-3.5-flash-lite") -> BaseLLM:
    """Factory to instantiate the configured LLM provider."""
    selected = (provider or os.getenv("LLM_PROVIDER", "gemini")).lower()
    if selected == "gemini":
        return GeminiLLM(model_name=model_name)
    raise ValueError(
        f"Unsupported LLM provider '{selected}'. Currently implemented: 'gemini'. "
        "Add additional providers in src/llm.py."
    )
