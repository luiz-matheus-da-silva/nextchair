"""How well each model reads the phrases: uv run python evals/run.py <provider:model>..."""

import sys

from langchain_core.messages import HumanMessage, SystemMessage
from phrases import CASES, GENRES, SHOWN

from nextwatch.agent.errors import ModelUnavailable
from nextwatch.agent.llm.client import FallbackModelClient
from nextwatch.agent.llm.factory import build_structured_model
from nextwatch.agent.prompts.understand import build_understand_context, build_understand_prompt
from nextwatch.agent.schemas.understanding import Understanding
from nextwatch.config import Settings


def main(specs: list[str]) -> None:
    settings = Settings()
    system = SystemMessage(build_understand_prompt(GENRES))
    context = HumanMessage(build_understand_context(SHOWN, ""))
    for spec in specs:
        model = FallbackModelClient(
            [build_structured_model(spec, settings)], deadline=settings.model_timeout_seconds
        )
        wrong: list[tuple[str, object]] = []
        print(f"{spec}...", flush=True)
        for text, expected in CASES:
            try:
                said = model.generate(
                    [system, context, HumanMessage(text)], Understanding
                ).model_dump(mode="json")
            except ModelUnavailable:
                wrong.append((text, "no answer"))
                continue
            if any(said.get(key) != value for key, value in expected.items()):
                wrong.append((text, {k: v for k, v in said.items() if v not in (None, [], False)}))
        print(f"{spec}: {len(CASES) - len(wrong)}/{len(CASES)}")
        for text, said in wrong:
            print(f"    {text!r} -> {said}")


if __name__ == "__main__":
    main(sys.argv[1:])
