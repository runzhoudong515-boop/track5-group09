"""python -m paper_search "machine translation" --venue ACL --limit 5"""
import argparse
import json
import sys
from pathlib import Path

from . import SOURCES, SearchError, search


def main(argv=None):
    parser = argparse.ArgumentParser(description="Track 5 · search a target conference for published papers")
    parser.add_argument("topic", help="Research keywords, preferably English")
    parser.add_argument("--venue", required=True, help="ACL, NeurIPS, ICML, CVPR or exact venue name")
    parser.add_argument("--limit", type=int, default=5, help="1–20 papers (default 5)")
    parser.add_argument("--year-from", type=int)
    parser.add_argument("--year-to", type=int)
    parser.add_argument("--source", choices=SOURCES, default="auto")
    parser.add_argument("--verify", action=argparse.BooleanOptionalAction, default=None,
                        help="Check links and titles (default on for live, off for demo)")
    parser.add_argument("-o", "--output", type=Path, help="Write the JSON list for B here")
    parser.add_argument("--report", type=Path, help="Optional JSON report with query, warnings and papers")
    args = vars(parser.parse_args(argv))
    output, report_path = args.pop("output"), args.pop("report")
    if output and report_path and output.resolve() == report_path.resolve():
        parser.error("Use separate paths for --output and --report.")
    try:
        report = search(**args)
        for message in report["warnings"]:
            print(message, file=sys.stderr)
        for path, value in ((output, report["papers"]), (report_path, report)):
            if path:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if not output:
            print(json.dumps(report["papers"], ensure_ascii=False, indent=2))
        else:
            print(f"{len(report['papers'])} papers → {output}", file=sys.stderr)
    except (SearchError, OSError, ValueError) as exc:
        print(f"Search failed: {exc}", file=sys.stderr)
        return 2
    return 0 if report["papers"] else 1


if __name__ == "__main__":
    sys.exit(main())
