"""Builds a chat model from a "provider:model" setting."""

from dataclasses import dataclass
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import Runnable
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from langchain_openrouter import ChatOpenRouter

from nextchair.config import Settings

# Extraction and replies are short. Without a cap, a provider may reserve the price of a very
# long answer and refuse the request.
MAX_OUTPUT_TOKENS = 500

# How each provider is asked for structured data. Through OpenRouter, Claude rejects or never
# answers a JSON schema of this size, while a tool call takes about a second.
OUTPUT_METHODS = {
    "openrouter": "function_calling",
    "google": "json_schema",
    "ollama": "json_schema",
}


@dataclass(frozen=True, slots=True)
class StructuredChatModel:
    """A chat model together with the output method that works for its provider."""

    model: BaseChatModel
    method: str

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Runnable[Any, Any]:
        return self.model.with_structured_output(schema, method=self.method, **kwargs)


def build_structured_model(spec: str, settings: Settings) -> StructuredChatModel:
    model = build_chat_model(spec, settings)
    return StructuredChatModel(model, OUTPUT_METHODS[spec.partition(":")[0]])


def build_chat_model(spec: str, settings: Settings) -> BaseChatModel:
    # Only the first colon separates: model names have their own, such as "qwen3.5:4b".
    provider, _, name = spec.partition(":")
    seconds = settings.model_timeout_seconds

    if provider == "openrouter" and name:
        if settings.openrouter_api_key is None:
            raise ValueError("OPENROUTER_API_KEY is required for an openrouter model")
        return ChatOpenRouter(
            model_name=name,
            api_key=settings.openrouter_api_key,
            temperature=0,
            timeout=seconds * 1000,  # This library counts in milliseconds.
            max_retries=0,
            max_tokens=MAX_OUTPUT_TOKENS,
        )
    if provider == "google" and name:
        if settings.gemini_api_key is None:
            raise ValueError("GEMINI_API_KEY is required for a google model")
        return ChatGoogleGenerativeAI(
            model=name,
            api_key=settings.gemini_api_key,
            timeout=seconds,
            # One request and no retry: the SDK reads 0 as "use the default".
            max_retries=1,
            max_tokens=MAX_OUTPUT_TOKENS,
            thinking_level="minimal",
        )
    if provider == "ollama" and name:
        return ChatOllama(
            model=name,
            base_url=settings.ollama_base_url,
            temperature=0,
            # Thinking adds seconds and extraction does not need it (NFR-05).
            reasoning=False,
            num_predict=MAX_OUTPUT_TOKENS,
            client_kwargs={"timeout": seconds},
        )
    raise ValueError(
        f'unknown model "{spec}": use openrouter:<name>, google:<name> or ollama:<name>'
    )
