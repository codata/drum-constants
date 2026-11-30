"""Tests for the static book data pre-processor (utils/book_data.py)."""

from __future__ import annotations

import json
from pathlib import Path

from utils.book_data import generate_book_data
from utils.dataset import load_dataset


def test_generate_book_data_complete_and_valid(tmp_path: Path) -> None:
    dataset = load_dataset()
    written = generate_book_data(out_dir=tmp_path)

    expected_files = {
        "constants.json",
        "groups.json",
        "releases.json",
        "si_redefinition.json",
        "units.json",
        "concepts.json",
        "stats.json",
        "nist_samples.json",
    }
    assert set(written.keys()) == expected_files
    for path in written.values():
        assert path.is_file()

    constants = json.loads((tmp_path / "constants.json").read_text(encoding="utf-8"))
    groups = json.loads((tmp_path / "groups.json").read_text(encoding="utf-8"))
    releases = json.loads((tmp_path / "releases.json").read_text(encoding="utf-8"))
    si_redef = json.loads((tmp_path / "si_redefinition.json").read_text(encoding="utf-8"))
    stats = json.loads((tmp_path / "stats.json").read_text(encoding="utf-8"))

    assert len(constants) == len(dataset.constants)
    assert len(groups) == 12
    assert len(releases) == len(dataset.versions)
    assert stats["validation"]["error_count"] == 0

    # Every constant must belong to at least one group
    for c in constants:
        assert c["groups"], f"Constant {c['id']} has no matching group"

    # Deprecated constants must all appear in the deprecated group
    dep_group = next(g for g in groups if g["slug"] == "deprecated")
    dep_ids = {c["id"] for c in dep_group["constants"]}
    assert dep_ids == set(dataset.deprecated_ids())

    # Check exactness, relative uncertainty, DAG, and SVG charts on key constants
    cmap = {c["id"]: c for c in constants}
    planck = cmap["PlanckConstant"]
    assert planck["current"]["is_exact"] is True
    assert planck["current"]["relative_uncertainty"] is None
    assert planck["evolution_svg"].startswith("<svg ")
    assert planck["evolution_svg"].endswith("</svg>")
    assert any(u["id"] == "ReducedPlanckConstant" for u in planck["used_in"])

    emass = cmap["ElectronMass"]
    assert emass["current"]["is_exact"] is False
    assert emass["current"]["relative_uncertainty"] is not None
    assert emass["uncertainty_svg"].startswith("<svg ")

    faraday = cmap["FaradayConstant"]
    assert faraday["current"]["value_source"] == "computed"
    assert faraday["current"]["is_truncated"] is False
    assert faraday["current"]["is_nist_truncated"] is True

    # SI Redefinition counts
    assert len(si_redef["lost_exact"]) == 6
    assert len(si_redef["terminating_rationals"]) == 10
