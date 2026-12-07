"""Gemeinsames: der Demo-Ordner im Suchpfad, die vorgerechneten Werte einmal geladen."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(scope="session")
def vorgerechnet():
    import ges_evaluation

    return ges_evaluation.lade_precomputed()
