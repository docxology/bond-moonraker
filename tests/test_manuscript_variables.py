"""Tests for moonraker.manuscript_variables — token hydration + live cross-ref."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from moonraker.manuscript_variables import (
    UNDATED,
    generate_variables,
    load_mission_config,
    save_variables,
    write_resolved_manuscript_tree,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
_MANUSCRIPT = PROJECT_ROOT / "docs/manuscript"


def _tokens_in(text: str) -> set[str]:
    return set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", text))


class TestGenerateVariables:
    def test_result_tokens_present(self) -> None:
        variables = generate_variables(PROJECT_ROOT)
        for key in (
            "SHUTTLE_TOTAL_MIN",
            "ORBIT_PERIOD_S",
            "CENTRIFUGE_PEAK_G",
            "BOND_TITLE",
            "CONFIG_CODENAME",
        ):
            assert key in variables

    def test_values_are_strings(self) -> None:
        variables = generate_variables(PROJECT_ROOT)
        assert all(isinstance(v, str) for v in variables.values())

    def test_deterministic_across_calls(self) -> None:
        """No injected clock: the map must be a pure function of the config.

        The predecessor of this test passed a fixed ``now`` into both calls,
        which made it structurally incapable of failing on the wall clock the
        module actually read. See ``tests/test_regeneration_determinism.py``.
        """
        v1 = generate_variables(PROJECT_ROOT)
        v2 = generate_variables(PROJECT_ROOT)
        assert v1 == v2

    def test_manuscript_date_is_the_committed_config_date(self) -> None:
        config = yaml.safe_load((_MANUSCRIPT / "config.yaml").read_text(encoding="utf-8"))
        variables = generate_variables(PROJECT_ROOT)
        assert variables["MANUSCRIPT_DATE"] == str(config["paper"]["date"])

    def test_manuscript_date_falls_back_when_config_omits_it(self, tmp_path: Path) -> None:
        manuscript = tmp_path / "docs/manuscript"
        manuscript.mkdir(parents=True)
        (manuscript / "config.yaml").write_text("paper:\n  title: Moonraker\n", encoding="utf-8")
        assert generate_variables(tmp_path)["MANUSCRIPT_DATE"] == UNDATED


class TestLiveCrossReference:
    def test_all_manuscript_tokens_are_generated(self) -> None:
        """Every source token must resolve, and the metric sections must stay live."""
        variables = generate_variables(PROJECT_ROOT)
        tokens = {}
        for section in sorted(_MANUSCRIPT.glob("[0-9]*.md")):
            used = _tokens_in(section.read_text(encoding="utf-8"))
            missing = used - set(variables)
            assert not missing, f"{section.name} uses missing tokens: {sorted(missing)}"
            tokens[section.name] = used

        # The reproducibility instructions and bibliography report no computed values.
        headlines = {
            "SHUTTLE_TOTAL_MIN",
            "ORBIT_PERIOD_S",
            "TRANSFER_PROPELLANT_KG",
            "CENTRIFUGE_ALLOWABLE_S",
        }
        assert headlines <= tokens["00_abstract.md"]
        assert headlines <= tokens["03_results.md"]
        assert "CONFIG_FILM" in tokens["01_introduction.md"]
        assert "CONFIG_DEADLINE_MIN" in tokens["02_methodology.md"]
        assert "CENTRIFUGE_VERDICT" in tokens["04_conclusion.md"]
        assert "CONFIG_STATION_ALTITUDE_KM" in tokens["05_experimental_setup.md"]
        assert "SHUTTLE_TOTAL_MIN" in tokens["07_scope_and_related_work.md"]

    def test_changed_altitude_reaches_setup_and_reported_period(self, tmp_path: Path) -> None:
        """Change a real input and check the rendered prose, including a derived value."""
        source = shutil.copytree(_MANUSCRIPT, tmp_path / "docs" / "manuscript")
        config_path = source / "config.yaml"
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        before = generate_variables(tmp_path)
        config["mission"]["station_altitude_km"] += 25.0
        config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
        after = generate_variables(tmp_path)
        assert before["ORBIT_PERIOD_S"] != after["ORBIT_PERIOD_S"]

        output = write_resolved_manuscript_tree(tmp_path, after)
        setup = (output / "05_experimental_setup.md").read_text(encoding="utf-8")
        assert f"{config['mission']['station_altitude_km']} km" in setup
        for name in ("00_abstract.md", "03_results.md"):
            rendered = (output / name).read_text(encoding="utf-8")
            assert f"{after['ORBIT_PERIOD_S']} s" in rendered
            assert f"{before['ORBIT_PERIOD_S']} s" not in rendered
            assert "{{" not in rendered


class TestStrictMode:
    def test_strict_requires_analysis_outputs(self, tmp_path: Path) -> None:
        manuscript = tmp_path / "docs/manuscript"
        manuscript.mkdir(parents=True)
        (manuscript / "config.yaml").write_text("paper: {}\n", encoding="utf-8")
        with pytest.raises(FileNotFoundError):
            generate_variables(tmp_path, require_analysis_outputs=True)

    def test_strict_mode_proceeds_when_outputs_exist(self, tmp_path: Path) -> None:
        """With `output/data/mission_results.json` present, strict mode builds a
        map instead of raising — the positive half of the strict guard.

        (This is the one branch the subprocess smoke test alone used to cover;
        binding it here inside the coverage window keeps
        `manuscript_variables.py` at 100% line+branch.)
        """
        manuscript = tmp_path / "docs/manuscript"
        manuscript.mkdir(parents=True)
        (manuscript / "config.yaml").write_text(
            yaml.safe_dump(
                {
                    "paper": {"title": "Moonraker", "date": "2026-08-06"},
                    "authors": [{"name": "A"}],
                    "keywords": ["k"],
                    "mission": {"deadline_min": 60.0},
                }
            ),
            encoding="utf-8",
        )
        results_file = tmp_path / "output" / "data" / "mission_results.json"
        results_file.parent.mkdir(parents=True)
        results_file.write_text('{"ok": true}\n', encoding="utf-8")
        variables = generate_variables(tmp_path, require_analysis_outputs=True)
        assert variables["SHUTTLE_FEASIBLE"] == "yes"
        assert variables["MANUSCRIPT_DATE"] == "2026-08-06"

    def test_draft_mode_works_without_outputs(self, tmp_path: Path) -> None:
        manuscript = tmp_path / "docs/manuscript"
        manuscript.mkdir(parents=True)
        (manuscript / "config.yaml").write_text(
            yaml.safe_dump(
                {
                    "paper": {"title": "Moonraker"},
                    "authors": [{"name": "A"}],
                    "keywords": ["k"],
                    "mission": {"deadline_min": 60.0},
                }
            ),
            encoding="utf-8",
        )
        variables = generate_variables(tmp_path, require_analysis_outputs=False)
        assert variables["SHUTTLE_FEASIBLE"] == "yes"
        # Missing keys fall back to defaults.
        assert variables["CONFIG_STATION_ALTITUDE_KM"] == "350.0"


class TestSaveAndResolve:
    def test_save_variables(self, tmp_path: Path) -> None:
        out = save_variables({"A": "1", "B": "2"}, tmp_path / "data" / "vars.json")
        data = json.loads(out.read_text(encoding="utf-8"))
        assert data == {"A": "1", "B": "2"}

    def test_write_resolved_tree(self, tmp_path: Path) -> None:
        manuscript = tmp_path / "docs/manuscript"
        manuscript.mkdir(parents=True)
        (manuscript / "00_x.md").write_text("dur {{SHUTTLE_TOTAL_MIN}} ok\n", encoding="utf-8")
        out = write_resolved_manuscript_tree(tmp_path, {"SHUTTLE_TOTAL_MIN": "57.0"})
        resolved = (out / "00_x.md").read_text(encoding="utf-8")
        assert resolved == "dur 57.0 ok\n"

    def test_load_mission_config_defaults(self, tmp_path: Path) -> None:
        manuscript = tmp_path / "docs/manuscript"
        manuscript.mkdir(parents=True)
        (manuscript / "config.yaml").write_text(
            "mission:\n  deadline_min: 99.0\n", encoding="utf-8"
        )
        cfg = load_mission_config(tmp_path)
        assert cfg["deadline_min"] == 99.0
        assert cfg["capacity_kg"] == 5400.0  # default fallback


class TestResolvedFigureLinks:
    def test_every_image_link_resolves_from_the_render_dir(self, tmp_path: Path) -> None:
        from moonraker import figures

        root = tmp_path / "package"
        shutil.copytree(_MANUSCRIPT, root / "docs" / "manuscript")
        out_figures = root / "output" / "figures"
        out_figures.mkdir(parents=True)
        params = load_mission_config(PROJECT_ROOT)
        for render, filename in (
            (figures.render_timeline_figure, "timeline_critical_path.png"),
            (figures.render_orbit_figure, "orbit_period_windows.png"),
            (figures.render_centrifuge_figure, "centrifuge_g_profile.png"),
            (figures.render_hohmann_figure, "hohmann_transfer.png"),
            (figures.render_training_figure, "training_weekly_load.png"),
        ):
            render(out_figures / filename, params=params)

        out_dir = write_resolved_manuscript_tree(root, generate_variables(PROJECT_ROOT))
        links = [
            link
            for section in sorted(out_dir.glob("[0-9]*.md"))
            for link in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", section.read_text(encoding="utf-8"))
        ]
        assert links, "the manuscript embeds no figures"
        missing = [link for link in links if not (out_dir / link).resolve().is_file()]
        assert not missing, f"figure links do not resolve from {out_dir}: {missing}"


def test_source_check_rejects_unknown_tokens(tmp_path: Path) -> None:
    """Validate real templates, then introduce an unknown token in a real section."""
    source = PROJECT_ROOT / "docs" / "manuscript"
    copy = shutil.copytree(source, tmp_path / "docs" / "manuscript")
    checker = PROJECT_ROOT / ".github" / "scripts" / "check_manuscript.py"

    def check() -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(checker), "--root", str(tmp_path)],
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
            capture_output=True,
            text=True,
            check=False,
        )

    valid = check()
    assert valid.returncode == 0, valid.stdout + valid.stderr
    section = copy / "03_results.md"
    original = section.read_text(encoding="utf-8")
    assert "{{" in original
    section.write_text(original + "\n{{UNKNOWN_RESULT}}\n", encoding="utf-8")
    invalid = check()
    assert invalid.returncode == 1
    assert "manuscript.placeholders" in invalid.stderr
    assert section.name in invalid.stdout
