"""The Results page's data file agrees with the evaluation runs and the report.

`ui/src/data/results.json` is written by `scripts/results_data.py` from
`eval/`. A run, a hand check or the script changed without writing the
file again makes the first test fail; a figure of the report that no
longer matches the runs makes the second fail.
"""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _script():
    spec = importlib.util.spec_from_file_location(
        "results_data", ROOT / "scripts" / "results_data.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _seconds(run: dict) -> str:
    """Mean / median seconds from the question to the stored answer, as the report prints them."""
    both = run["categories"]["all"]["seconds"]
    return f"{both['mean']} / {both['median']}"


def test_the_committed_file_is_what_the_runs_give():
    script = _script()
    committed = script.OUT.read_text(encoding="utf-8")
    assert committed == script.text(script.build()), (
        "ui/src/data/results.json is out of date: run python scripts/results_data.py"
    )


def test_the_report_states_the_figures_the_runs_give():
    data = json.loads((ROOT / "ui" / "src" / "data" / "results.json").read_text(encoding="utf-8"))
    runs = {run["role"]: run for run in data["runs"]}
    report = (ROOT / "docs" / "report" / "report.md").read_text(encoding="utf-8")
    rag, g1, g2 = runs["rag"], runs["graph1"], runs["graph2"]
    off, on = runs["rerankOff"], runs["rerankOn"]

    def everywhere(*figures: str) -> None:
        for figure in figures:
            assert figure in report, f"the report does not state {figure!r}"

    everywhere(
        # Section 14: the comparison table's last row and the seconds.
        f"| **All** | 30 | {rag['categories']['all']['recall5']}% | "
        f"**{rag['categories']['all']['score']}%** | {g1['categories']['all']['recall5']}% | "
        f"**{g1['categories']['all']['score']}%** | {g2['categories']['all']['recall5']}% | "
        f"**{g2['categories']['all']['score']}%** |",
        _seconds(rag),
        _seconds(g1),
        # The multi-hop citations.
        f"{rag['multiHop']['citedExpected']} of {rag['multiHop']['cited']}",
        f"{g1['multiHop']['citedExpected']} of {g1['multiHop']['cited']}",
        f"{g2['multiHop']['citedExpected']} of {g2['multiHop']['cited']}",
        # The noise: two runs of the same setting.
        f"**{rag['categories']['all']['score']}% and {off['categories']['all']['score']}%**",
        # Section 16: the re-ranker, off against on.
        f"**{off['categories']['all']['recall5']}% → {on['categories']['all']['recall5']}%**",
        f"**{off['categories']['all']['score']}% → {on['categories']['all']['score']}%**",
        f"{off['stepSeconds']['mean']} s | {on['stepSeconds']['mean']} s",
        f"{on['rerankSeconds']['mean']} s / {on['rerankSeconds']['max']} s",
    )
    for run, name in ((rag, "RAG"), (g1, "Graph 1")):
        hand = run["hand"]
        everywhere(f"{hand['citationsHeld']} of {hand['citationsChecked']}")
        assert hand["handScore"] is not None, name
