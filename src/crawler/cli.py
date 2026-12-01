"""Command-line tool: `python -m crawler.cli ...`

    crawl start <site> [--mode full|incremental] [--rate N] [--max-pages N]
    crawl status <id>
    crawl wait <id> [--timeout SECONDS]
    dlq list [--crawl ID]
    dlq retry <dead-letter-id>

The API endpoints for the same actions come with the API phase.
"""

import argparse
import json
import sys
import time

from crawler.core.crawls import (
    CrawlError,
    crawl_summary,
    list_dead_letters,
    retry_dead_letter,
    start_crawl,
)


def _print(data: object) -> None:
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

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.group == "crawl" and args.action == "start":
            crawl_id = start_crawl(
                args.site, mode=args.mode, rate=args.rate, max_pages=args.max_pages
            )
            _print({"crawl_id": crawl_id})
        elif args.group == "crawl" and args.action == "status":
            _print(crawl_summary(args.id))
        elif args.group == "crawl" and args.action == "wait":
            summary = wait_for_crawl(args.id, args.timeout)
            _print(summary)
            return 0 if summary["status"] == "completed" else 1
        elif args.group == "dlq" and args.action == "list":
            _print(list_dead_letters(args.crawl))
        elif args.group == "dlq" and args.action == "retry":
            _print({"task_id": retry_dead_letter(args.id)})
    except CrawlError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
