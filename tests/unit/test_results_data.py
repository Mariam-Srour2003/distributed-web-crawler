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


def test_the_committed_files_are_what_the_runs_give():
    script = _script()
    for path, wanted in script.outputs().items():
        assert path.read_text(encoding="utf-8") == wanted, (
            f"{path.name} is out of date: run python scripts/results_data.py"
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


# --- Part 2 of the report, row by row, against the committed data file ------------------

_NAMES = {
    "single_fact": "Single fact",
    "multi_source": "Multi-source",
    "multi_hop": "Multi-hop",
    "listing": "Listing",
}
_ANSWERABLE = ("single_fact", "multi_source", "multi_hop", "listing")


def _pct(part: int, whole: int) -> int:
    """A share as the reports print it (the same formatter as scripts/results_data.py)."""
    return int(f"{part / whole * 100:.0f}")


def _rows_of_part_2(data: dict) -> list[str]:
    """Every row of Part 2's result tables, rebuilt from ui/src/data/results.json."""
    runs = {run["role"]: run for run in data["runs"]}
    rag, small = runs["rag"], runs["small"]
    g1, g2 = runs["graph1"], runs["graph2"]
    off, on = runs["rerankOff"], runs["rerankOn"]
    cat = lambda run, key: run["categories"][key]  # noqa: E731
    rows: list[str] = []

    # Section 11: the two chunk settings.
    for key in _ANSWERABLE:
        a, b = cat(rag, key), cat(small, key)
        rows.append(
            f"| {_NAMES[key]} | {a['questions']} | {a['recall5']}% | {b['recall5']}% "
            f"| {a['score']}% | {b['score']}% |"
        )
    a, b = cat(rag, "unanswerable"), cat(small, "unanswerable")
    rows.append(
        f"| Unanswerable (refused) | {a['questions']} | – | – "
        f"| {a['refusedRight']} of {a['shouldRefuse']} "
        f"| {b['refusedRight']} of {b['shouldRefuse']} |"
    )
    a, b = cat(rag, "all"), cat(small, "all")
    rows.append(
        f"| **All** | {a['questions']} | {a['recall5']}% | {b['recall5']}% "
        f"| **{a['score']}%** | **{b['score']}%** |"
    )

    # Section 14: RAG against the two graph runs.
    trio = (rag, g1, g2)
    for key in _ANSWERABLE:
        cells = " | ".join(f"{cat(r, key)['recall5']}% | {cat(r, key)['score']}%" for r in trio)
        rows.append(f"| {_NAMES[key]} | {cat(rag, key)['questions']} | {cells} |")
    cells = " | ".join(
        f"– | {cat(r, 'unanswerable')['refusedRight']} of {cat(r, 'unanswerable')['shouldRefuse']}"
        for r in trio
    )
    rows.append(f"| Unanswerable, refused | {cat(rag, 'unanswerable')['questions']} | {cells} |")
    cells = " | ".join(f"{cat(r, 'all')['recall5']}% | **{cat(r, 'all')['score']}%**" for r in trio)
    rows.append(f"| **All** | {cat(rag, 'all')['questions']} | {cells} |")
    cells = " | ".join(f" | {cat(r, 'all')['refusedWrongly']}" for r in trio)
    rows.append(
        f"| Answerable questions wrongly refused | {cat(rag, 'all')['shouldAnswer']} |{cells} |"
    )
    cells = " | ".join(f" | {_seconds(r)}" for r in trio)
    rows.append(f"| Seconds per answer, mean / median | |{cells} |")

    # Section 14: the two hand-checked runs.
    h1, h2 = rag["hand"], g1["hand"]

    def verdicts(hand: dict) -> str:
        by = hand["byHand"]
        return f"{by['correct']} correct, {by['partly_correct']} partly, {by['wrong']} wrong"

    rows += [
        f"| Verdicts by hand | {verdicts(h1)} | {verdicts(h2)} |",
        f"| Hand score | {h1['handScore']}% | {h2['handScore']}% |",
        f"| The judge's score on the same ten | {h1['judgeScore']}% | {h2['judgeScore']}% |",
        "| Citation precision | "
        + " | ".join(
            f"{h['citationsHeld']} of {h['citationsChecked']} "
            f"({_pct(h['citationsHeld'], h['citationsChecked'])}%)"
            for h in (h1, h2)
        )
        + " |",
        f"| Period right | {h1['periodRight']} of {h1['periodChecked']} "
        f"| {h2['periodRight']} of {h2['periodChecked']} |",
        f"| Judge agrees with the hand check | {h1['agreeing']} of the {h1['compared']} it graded "
        f"| {h2['agreeing']} of the {h2['compared']} it graded |",
    ]

    # Section 14: the multi-hop citations, with their shares.
    for run in trio:
        hop = run["multiHop"]
        rows.append(
            f"{hop['citedExpected']} of {hop['cited']} "
            f"({_pct(hop['citedExpected'], hop['cited'])}%)"
        )

    # Section 16: the re-ranker, off against on.
    for key in _ANSWERABLE:
        a, b = cat(off, key), cat(on, key)
        rows.append(
            f"| {_NAMES[key]} | {a['questions']} | {a['recall5']}% → {b['recall5']}% "
            f"| {a['score']}% → {b['score']}% | {a['refusedWrongly']} / {b['refusedWrongly']} |"
        )
    a, b = cat(off, "unanswerable"), cat(on, "unanswerable")
    rows.append(
        f"| Unanswerable, refused | {a['questions']} | – "
        f"| {a['refusedRight']} of {a['shouldRefuse']} "
        f"→ {b['refusedRight']} of {b['shouldRefuse']} | – |"
    )
    a, b = cat(off, "all"), cat(on, "all")
    assert a["refusedWrongly"] == b["refusedWrongly"], "the report says the same number both ways"
    rows.append(
        f"| **All** | {a['questions']} | **{a['recall5']}% → {b['recall5']}%** "
        f"| **{a['score']}% → {b['score']}%** | {a['refusedWrongly']} of {a['shouldAnswer']} both |"
    )
    rows.append(
        f"| Time of the job's steps per question, mean | {off['stepSeconds']['mean']} s "
        f"| {on['stepSeconds']['mean']} s |"
    )
    rows.append(
        f"| Of which re-ranking, mean / max | – | {on['rerankSeconds']['mean']} s "
        f"/ {on['rerankSeconds']['max']} s (CPU) |"
    )
    rows.append(
        f"the stored job time of the run without the re-ranker is {off['jobSeconds']['mean']} s"
    )
    return rows


def test_every_row_of_part_2_matches_the_data_file():
    data = json.loads((ROOT / "ui" / "src" / "data" / "results.json").read_text(encoding="utf-8"))
    report = (ROOT / "docs" / "report" / "report.md").read_text(encoding="utf-8")
    part_2 = " ".join(report.split("# Part 2", 1)[1].split()).lower()
    missing = [row for row in _rows_of_part_2(data) if " ".join(row.split()).lower() not in part_2]
    assert not missing, "Part 2 of the report disagrees with results.json:\n" + "\n".join(missing)
