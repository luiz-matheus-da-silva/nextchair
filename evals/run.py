"""How well each model reads the phrases: uv run python evals/run.py <provider:model>..."""

import sys

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from phrases import CASES, HISTORY, PROFILE_CASES

from nextchair.agent.llm.client import FallbackModelClient
from nextchair.agent.llm.factory import build_structured_model
from nextchair.agent.prompts.understand import build_system_prompt
from nextchair.agent.schemas.understanding import Understanding
from nextchair.config import Settings


def main(specs: list[str]) -> None:
    settings = Settings()
    system = build_system_prompt(["Haircut", "Beard trim", "Haircut and beard"], ["Sam", "Alex"])
    history = [(HumanMessage if who == "customer" else AIMessage)(text) for who, text in HISTORY]
    cases = CASES + (PROFILE_CASES if "change" in Understanding.model_fields else [])
    for spec in specs:
        model = FallbackModelClient(
            [build_structured_model(spec, settings)], deadline=settings.model_timeout_seconds
        )
        wrong = []
        print(f"{spec}...", flush=True)
        for text, expected in cases:
            messages = [SystemMessage(system), *history, HumanMessage(text)]
            said = model.generate(messages, Understanding).model_dump(
                mode="json", exclude_none=True
            )
            if any(said.get(key) != value for key, value in expected.items()):
                wrong.append((text, said))
        print(f"{spec}: {len(cases) - len(wrong)}/{len(cases)}")
        for text, said in wrong:
            print(f"    {text!r} -> {said}")


if __name__ == "__main__":
    main(sys.argv[1:])
