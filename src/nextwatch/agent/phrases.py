"""Short replies to a yes-or-no question. Code decides them, never a model."""

from nextwatch.services.use_cases.library import plain

# Compared after normalising, which drops accents and punctuation.
YES = {"yes", "y", "yes please", "confirm", "yes erase everything", "si", "si borrar todo",
       "sim", "sim apagar tudo", "confirmo"}  # fmt: skip
NO = {"no", "n", "no thanks", "cancel", "keep it", "no gracias", "cancelar", "conservar",
      "nao", "nao obrigado", "manter"}  # fmt: skip


def normalized(text: str) -> str:
    return plain(text)
