"""Builds a chat model from a "provider:model" setting."""

from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openrouter import ChatOpenRouter

from nextchair.config import Settings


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
        )
    if provider == "ollama" and name:
        return ChatOllama(
            model=name,
            base_url=settings.ollama_base_url,
            temperature=0,
            # Thinking adds seconds and extraction does not need it (NFR-05).
            reasoning=False,
            client_kwargs={"timeout": seconds},
        )
    raise ValueError(f'unknown model "{spec}": use openrouter:<name> or ollama:<name>')
