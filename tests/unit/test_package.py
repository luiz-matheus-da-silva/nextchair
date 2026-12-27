import importlib

import pytest


@pytest.mark.parametrize("layer", ["domain", "services", "data", "agent", "channels"])
def test_layer_is_importable(layer: str) -> None:
    assert importlib.import_module(f"nextchair.{layer}").__doc__
