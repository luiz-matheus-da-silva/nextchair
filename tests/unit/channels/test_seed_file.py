from pathlib import Path

import pytest

from nextchair.channels.cli.seed_file import read_catalog
from nextchair.domain.errors import ValidationFailed


def test_professional_cannot_perform_an_unknown_service(tmp_path: Path) -> None:
    seed = tmp_path / "shop.toml"
    seed.write_text(
        'currency = "BRL"\nservices = []\n[[professionals]]\nname = "Sam"\nservices = ["Perm"]\n',
        encoding="utf-8",
    )

    with pytest.raises(ValidationFailed, match="Perm"):
        read_catalog(seed)
