"""Gemeinsame Fixtures: das Handbeispiel mit acht Orten in zwei Haufen (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import kdk_alpha as AL  # noqa: E402
import kdk_constants as C  # noqa: E402


@pytest.fixture
def hand():
    """(Orte, Abstandsmatrix) des Handbeispiels. Haufen A = Orte 0 bis 3, Haufen B = Orte 4 bis 7."""
    return list(C.HAND_ORTE), AL.abstandsmatrix(C.HAND_ORTE)
