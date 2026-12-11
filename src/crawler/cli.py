"""Command-line tool: `python -m crawler.cli ...`

    crawl start <site> [--mode full|incremental] [--rate N] [--max-pages N]
    crawl status <id>
    crawl wait <id> [--timeout SECONDS]
    dlq list [--crawl ID]
    dlq retry <dead-letter-id>
    places seed | rematch | unmatched
    extract rerun [--site SITE]
    contacts clean-versions
    export [--out DIR] [--per-site N]
    prices [--site SITE]
    pipeline backfill [--site SITE]
    pipeline reindex --generation N [--site SITE]
    pipeline stats
    pipeline dlq list [--status open|retried]
    pipeline dlq retry <dead-letter-id>
    eval prepare [--dir DIR] [--force]
    eval run --setting large|small [--mode rag|graph] [--only S01,M02] [--api URL]
             [--commit SHA] [--no-judge]
    eval report RUN_DIR [RUN_DIR ...] [--dir DIR]
    graph seed | build [--site SITE] | stats
    graph seed-check [--out FILE]
    graph extract [--limit N] [--generation N]
    graph read [--out FILE]
    graph reapply | resolve | merges-check [--out FILE] [--count N] | unmerge ID [--redo]
    graph reading [--out FILE] [--count N]
    graph lacking [--out FILE] | place-names-check [--out FILE]

The API endpoints for the same actions come with the API phase.
"""

import argparse
import json
import sys
import time
from pathlib import Path

from crawler.core import maintenance
from crawler.core.crawls import (
    CrawlError,
    crawl_summary,
    list_dead_letters,
    retry_dead_letter,
    start_crawl,
)
from crawler.core.export import ExportError, write_export
from crawler.core.settings import get_settings
from crawler.evaluation import commands as evaluation
from crawler.graph import commands as graph
from crawler.graph import lacking as graph_lacking_file
from crawler.graph import reading as graph_reading_file
from crawler.pipeline import admin as pipeline_admin


def _print(data: object) -> None:
    # The output may hold Arabic text; a Windows console may not be UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(data, indent=2, ensure_ascii=False))


def wait_for_crawl(crawl_id: int, timeout: float, poll_seconds: float = 1.0) -> dict:
    """Block until the crawl is no longer running, or the time is up."""
    deadline = time.monotonic() + timeout
    while True:
        summary = crawl_summary(crawl_id)
        if summary["status"] != "running" or time.monotonic() >= deadline:
            return summary
        time.sleep(poll_seconds)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="crawler", description=__doc__.split("\n")[0])
    groups = parser.add_subparsers(dest="group", required=True)

    crawl = groups.add_parser("crawl").add_subparsers(dest="action", required=True)
    start = crawl.add_parser("start", help="start a crawl of one site")
    start.add_argument("site")
    start.add_argument("--mode", default="full", choices=["full", "incremental"])
    start.add_argument("--rate", type=float, help="pages per second, for this crawl only")
    start.add_argument("--max-pages", type=int)
    status = crawl.add_parser("status", help="show the state of a crawl")
    status.add_argument("id", type=int)
    wait = crawl.add_parser("wait", help="wait until a crawl has ended")
    wait.add_argument("id", type=int)
    wait.add_argument("--timeout", type=float, default=600)

    dlq = groups.add_parser("dlq").add_subparsers(dest="action", required=True)
    listing = dlq.add_parser("list", help="list the dead letters")
    listing.add_argument("--crawl", type=int)
    retry = dlq.add_parser("retry", help="retry one dead letter")
    retry.add_argument("id", type=int)

    places = groups.add_parser("places").add_subparsers(dest="action", required=True)
    places.add_parser("seed", help="insert the governorates and districts")
    places.add_parser("rematch", help="match every listing to a place again")
    places.add_parser("unmatched", help="show location texts that match no place")

    extract = groups.add_parser("extract").add_subparsers(dest="action", required=True)
    rerun = extract.add_parser("rerun", help="run extraction again on stored pages")
    rerun.add_argument("--site")

    contacts = groups.add_parser("contacts").add_subparsers(dest="action", required=True)
    contacts.add_parser(
        "clean-versions", help="remove contact details from every stored version, in place"
    )

    export = groups.add_parser("export", help="write the sample export of cleaned documents")
    export.add_argument("--out", default="export")
    export.add_argument("--per-site", type=int, default=100)

    prices = groups.add_parser("prices", help="prices per site, type and period")
    prices.add_argument("--site")

    pipeline = groups.add_parser("pipeline").add_subparsers(dest="action", required=True)
    backfill = pipeline.add_parser(
        "backfill", help="add an index job for every indexed document's current version"
    )
    backfill.add_argument("--site")
    reindex = pipeline.add_parser(
        "reindex", help="index every current version again, as a new generation"
    )
    reindex.add_argument("--generation", type=int, required=True)
    reindex.add_argument("--site")
    pipeline.add_parser("stats", help="chunks, embeddings, model calls and job states")
    pipeline_dlq = pipeline.add_parser("dlq").add_subparsers(dest="dlq_action", required=True)
    pipeline_dlq_list = pipeline_dlq.add_parser("list", help="list the pipeline's dead letters")
    pipeline_dlq_list.add_argument("--status", choices=["open", "retried"])
    pipeline_dlq_retry = pipeline_dlq.add_parser("retry", help="retry one pipeline dead letter")
    pipeline_dlq_retry.add_argument("id", type=int)

    evaluation_group = groups.add_parser("eval").add_subparsers(dest="action", required=True)
    prepare = evaluation_group.add_parser(
        "prepare", help="check the questions' passages and write the check file"
    )
    prepare.add_argument("--dir", type=Path, default=Path("eval"))
    prepare.add_argument("--force", action="store_true", help="rewrite a marked check file")
    run = evaluation_group.add_parser("run", help="ask the questions through the API")
    run.add_argument("--setting", choices=["large", "small"], required=True)
    run.add_argument("--only", help="question ids, comma-separated")
    run.add_argument("--dir", type=Path, default=Path("eval"))
    run.add_argument("--api", default="http://localhost:8000")
    run.add_argument("--commit", default="unknown", help="the commit of the checkout")
    run.add_argument("--no-judge", action="store_true")
    run.add_argument("--mode", choices=["rag", "graph"], default="rag")
    report = evaluation_group.add_parser("report", help="write the reports and compare runs")
    report.add_argument("runs", type=Path, nargs="+")
    report.add_argument("--dir", type=Path, default=Path("eval"))

    graph_group = groups.add_parser("graph").add_subparsers(dest="action", required=True)
    graph_group.add_parser("seed", help="places, sites, amenities and landmarks as nodes")
    graph_build = graph_group.add_parser(
        "build", help="every listing's node and field edges (no model)"
    )
    graph_build.add_argument("--site")
    graph_group.add_parser("stats", help="nodes, edges, extractions, rejects and model time")
    seed_check = graph_group.add_parser("seed-check", help="write the landmark seed's check file")
    seed_check.add_argument("--out", type=Path, default=Path("graph/check-landmarks.md"))
    graph_extract = graph_group.add_parser(
        "extract", help="add an extract job for each prefiltered chunk"
    )
    graph_extract.add_argument("--limit", type=int, help="a trial: only this many chunks")
    graph_extract.add_argument("--generation", type=int, default=0)
    graph_read = graph_group.add_parser(
        "read", help="write the model's edges with their evidence, for reading"
    )
    graph_read.add_argument("--out", type=Path, default=Path("graph/read-edges.md"))
    graph_group.add_parser("resolve", help="apply the resolver's rules (no model)")
    graph_group.add_parser(
        "reapply", help="apply the cached model answers again, after a seed or rule change"
    )
    merges_check = graph_group.add_parser("merges-check", help="write the check file of merges")
    merges_check.add_argument("--out", type=Path, default=Path("graph/check-merges.md"))
    merges_check.add_argument("--count", type=int, default=20)
    graph_reading = graph_group.add_parser(
        "reading", help="write the sample of model edges to read by hand"
    )
    graph_reading.add_argument("--out", type=Path, default=Path("graph/reading-edges.md"))
    graph_reading.add_argument("--count", type=int, default=20)
    graph_lacking = graph_group.add_parser(
        "lacking", help="write the check file of names the seed lacks"
    )
    graph_lacking.add_argument("--out", type=Path, default=Path("graph/check-landmarks-2.md"))
    graph_places = graph_group.add_parser(
        "place-names-check", help="write the check file of the Arabic place names"
    )
    graph_places.add_argument("--out", type=Path, default=Path("graph/check-place-names.md"))
    graph_links = graph_group.add_parser(
        "links", help="build the optional link layer (CO_LISTED edges) from the link table"
    )
    graph_links.add_argument("--remove", action="store_true", help="take the layer out")
    graph_unmerge = graph_group.add_parser("unmerge", help="undo one merge by hand")
    graph_unmerge.add_argument("merge_id", type=int)
    graph_unmerge.add_argument("--redo", action="store_true", help="make it again")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    action = getattr(args, "action", None)
    try:
        if args.group == "crawl" and action == "start":
            crawl_id = start_crawl(
                args.site, mode=args.mode, rate=args.rate, max_pages=args.max_pages
            )
            _print({"crawl_id": crawl_id})
        elif args.group == "crawl" and action == "status":
            _print(crawl_summary(args.id))
        elif args.group == "crawl" and action == "wait":
            summary = wait_for_crawl(args.id, args.timeout)
            _print(summary)
            return 0 if summary["status"] == "completed" else 1
        elif args.group == "dlq" and action == "list":
            _print(list_dead_letters(args.crawl))
        elif args.group == "dlq" and action == "retry":
            _print({"task_id": retry_dead_letter(args.id)})
        elif args.group == "places" and action == "seed":
            _print({"places_in_seed": maintenance.seed()})
        elif args.group == "places" and action == "rematch":
            _print(maintenance.rematch_places())
        elif args.group == "places" and action == "unmatched":
            _print(maintenance.unmatched_locations())
        elif args.group == "extract" and action == "rerun":
            _print(maintenance.reextract(args.site))
        elif args.group == "contacts" and action == "clean-versions":
            _print(maintenance.clean_stored_versions())
        elif args.group == "export":
            _print(write_export(args.out, per_site=args.per_site))
        elif args.group == "prices":
            _print(maintenance.price_report(args.site))
        elif args.group == "pipeline" and action == "backfill":
            _print(pipeline_admin.enqueue_current(generation=0, site_key=args.site))
        elif args.group == "pipeline" and action == "reindex":
            if args.generation < 1:
                print("error: a re-index needs a generation of 1 or more", file=sys.stderr)
                return 2
            _print(pipeline_admin.enqueue_current(generation=args.generation, site_key=args.site))
        elif args.group == "pipeline" and action == "stats":
            _print(pipeline_admin.stats())
        elif args.group == "pipeline" and action == "dlq" and args.dlq_action == "list":
            _print(pipeline_admin.list_dead_letters(args.status))
        elif args.group == "pipeline" and action == "dlq" and args.dlq_action == "retry":
            _print({"job_id": pipeline_admin.retry_dead_letter(args.id)})
        elif args.group == "eval" and action == "prepare":
            result = evaluation.prepare(args.dir, force=args.force)
            _print(result)
            return 1 if result["passages_not_found"] else 0
        elif args.group == "eval" and action == "run":
            only = [part.strip() for part in args.only.split(",")] if args.only else None
            _print(
                evaluation.run(
                    args.dir,
                    setting=args.setting,
                    only=only,
                    api_url=args.api,
                    commit=args.commit,
                    judge=not args.no_judge,
                    mode=args.mode,
                )
            )
        elif args.group == "eval" and action == "report":
            sys.stdout.reconfigure(encoding="utf-8")
            print(evaluation.write_reports(args.dir, args.runs))
        elif args.group == "graph" and action == "seed":
            _print(graph.seed_graph())
        elif args.group == "graph" and action == "build":
            _print(graph.build_graph(args.site))
        elif args.group == "graph" and action == "stats":
            _print(graph.stats())
        elif args.group == "graph" and action == "seed-check":
            _print(graph.seed_check(args.out))
        elif args.group == "graph" and action == "extract":
            _print(graph.enqueue_extract(limit=args.limit, generation=args.generation))
        elif args.group == "graph" and action == "read":
            _print(graph.read_file(args.out))
        elif args.group == "graph" and action == "reapply":
            _print(graph.reapply())
        elif args.group == "graph" and action == "resolve":
            _print(graph.resolve_graph())
        elif args.group == "graph" and action == "merges-check":
            _print(graph.merges_check(args.out, args.count))
        elif args.group == "graph" and action == "reading":
            _print(graph_reading_file.write(args.out, args.count))
        elif args.group == "graph" and action == "lacking":
            _print(graph_lacking_file.write(args.out))
        elif args.group == "graph" and action == "place-names-check":
            _print(graph_lacking_file.write_place_names(args.out, get_settings().place_names_file))
        elif args.group == "graph" and action == "links":
            _print(graph.link_layer(remove=args.remove))
        elif args.group == "graph" and action == "unmerge":
            _print(graph.unmerge(args.merge_id, redo=args.redo))
    except (CrawlError, ExportError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
