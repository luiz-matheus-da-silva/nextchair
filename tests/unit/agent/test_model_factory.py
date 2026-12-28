from typing import Any

import pytest
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from langchain_openrouter import ChatOpenRouter
from pydantic import SecretStr

from nextwatch.agent.llm.factory import build_chat_model, build_structured_model
from nextwatch.config import Settings


def settings(**values: Any) -> Settings:
    return Settings(
        _env_file=None,
        database_url=SecretStr("postgresql+psycopg://u:p@localhost/db"),
        **values,
    )


def test_openrouter_timeout_is_in_milliseconds_without_hidden_retries() -> None:
    model = build_chat_model(
        "openrouter:vendor/name:free",
        settings(openrouter_api_key=SecretStr("key"), model_timeout_seconds=10),
    )

    assert isinstance(model, ChatOpenRouter)
    assert model.model_name == "vendor/name:free"
    assert (model.request_timeout, model.max_retries) == (10_000, 0)


def test_ollama_timeout_is_in_seconds() -> None:
    model = build_chat_model("ollama:qwen3.5:4b", settings(model_timeout_seconds=10))

    assert isinstance(model, ChatOllama)
    assert model.model == "qwen3.5:4b"
    assert model.client_kwargs == {"timeout": 10}


@pytest.mark.parametrize("spec", ["openrouter:vendor/name", "other:model", "no-provider"])
def test_invalid_configuration_fails_at_start(spec: str) -> None:
    with pytest.raises(ValueError):
        build_chat_model(spec, settings(openrouter_api_key=None))


def test_google_makes_one_request_only() -> None:
    model = build_chat_model(
        "google:gemini-3.5-flash-lite",
        settings(gemini_api_key=SecretStr("key"), model_timeout_seconds=10),
    )

    assert isinstance(model, ChatGoogleGenerativeAI)
    # 0 would mean the SDK's default of several retries.
    assert (model.timeout, model.max_retries) == (10, 1)


@pytest.mark.parametrize(
    ("spec", "method"),
    [("openrouter:vendor/name", "function_calling"), ("ollama:qwen3.5:4b", "json_schema")],
)
def test_each_provider_gets_the_output_method_that_works_for_it(spec: str, method: str) -> None:
    model = build_structured_model(spec, settings(openrouter_api_key=SecretStr("key")))

    assert model.method == method


def test_fallbacks_form_a_chain_in_order() -> None:
    chain = settings(model="a:1", fallback_model=" b:2 , c:3 ").model_chain

    assert chain == ("a:1", "b:2", "c:3")


def test_no_fallback_is_allowed() -> None:
    assert settings(model="a:1", fallback_model="").model_chain == ("a:1",)
