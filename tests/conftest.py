"""Shared session-scoped read-only pytest fixtures with SHA-256 anti-mutation guards."""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest

from ets2_realism.baseline.models import (
    CountriesBaseline,
    FuelBoardsBaseline,
    LocalesBaseline,
    SpeedLimitsBaseline,
)
from ets2_realism.package import BuiltEditionPaths, build_core_editions
from ets2_realism.registry import LawRegistryBundle, load_law_registry
from tests._fixtures import (
    BASELINE_DIR,
    ICONS_DIR,
    LAWS_DIR,
    MAPPINGS_PATH,
    SESSION_PACKAGE_VERSION,
    SessionBaselines,
    clone_workshop,
    rebuild_zip_with_mutations,
    snapshot_edition_integrity,
    snapshot_workshop_integrity,
)

__all__ = [
    "SessionBaselines",
    "clone_workshop",
    "rebuild_zip_with_mutations",
    "session_baselines",
    "session_core_editions",
    "session_law_registry",
    "session_minimal_workshop_summer",
]


@pytest.fixture(scope="session")
def session_baselines() -> SessionBaselines:
    """Load all four ETS2 1.62 clean-room baseline JSON models once per session."""
    return SessionBaselines(
        countries=CountriesBaseline.model_validate_json(
            (BASELINE_DIR / "countries.json").read_text("utf-8")
        ),
        speeds=SpeedLimitsBaseline.model_validate_json(
            (BASELINE_DIR / "speed_limits.json").read_text("utf-8")
        ),
        locales=LocalesBaseline.model_validate_json(
            (BASELINE_DIR / "locales.json").read_text("utf-8")
        ),
        fuel_boards=FuelBoardsBaseline.model_validate_json(
            (BASELINE_DIR / "fuel_boards.json").read_text("utf-8")
        ),
    )


@pytest.fixture(scope="session")
def session_law_registry() -> LawRegistryBundle:
    """Load the canonical 225-country law registry bundle once per session."""
    return load_law_registry(LAWS_DIR, MAPPINGS_PATH)


@pytest.fixture(scope="session")
def session_core_editions(
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[dict[str, BuiltEditionPaths]]:
    """Build Summer and Winter Core editions once per session with teardown SHA-256 guards."""
    out_dir = tmp_path_factory.mktemp("session_core_dist")
    built = build_core_editions(
        out_dir,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        package_version=SESSION_PACKAGE_VERSION,
    )
    editions: dict[str, BuiltEditionPaths] = {
        "summer": built["summer"],
        "winter": built["winter"],
    }
    before = {ed: snapshot_edition_integrity(info) for ed, info in editions.items()}
    yield editions
    for ed, info in editions.items():
        after = snapshot_edition_integrity(info)
        assert after == before[ed], (
            f"Shared session_core_editions[{ed!r}] was mutated during tests! "
            f"(before={before[ed]}, after={after})"
        )


@pytest.fixture(scope="session")
def session_minimal_workshop_summer(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[Path]:
    """Provide a read-only 76-file Summer Workshop clone (no sign boards or locales).

    Intended for ``baseline_dir=None`` negative SCS validation tests that clone into
    function-scoped ``tmp_path`` before mutating. Guarded by teardown SHA-256 checks.
    """
    minimal_dir = tmp_path_factory.mktemp("minimal_ws_summer") / "summer"
    clone_workshop(session_core_editions["summer"].workshop_dir, minimal_dir)
    shutil.rmtree(minimal_dir / "universal" / "def" / "sign" / "board")
    shutil.rmtree(minimal_dir / "universal" / "locale")
    before = snapshot_workshop_integrity(minimal_dir)
    yield minimal_dir
    after = snapshot_workshop_integrity(minimal_dir)
    assert after == before, (
        "Shared session_minimal_workshop_summer was mutated during tests! "
        f"(before={before}, after={after})"
    )
