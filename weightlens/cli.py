"""CLI: python3 -m weightlens.cli {demo|analyze} ..."""
import argparse
import json
import sys

from .audit import audit, load_snapshot, weights_from_csv
from .demo_data import synthetic_snapshot
from .report import render_html


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="weightlens",
                                description="Audit a Bittensor subnet "
                                            "snapshot offline.")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="run on labelled synthetic data")
    d.add_argument("--html", default="weightlens-demo.html")
    d.add_argument("--json", default="weightlens-demo.json")
    a = sub.add_parser("analyze", help="audit your exported snapshot JSON")
    a.add_argument("snapshot")
    a.add_argument("--weights-csv",
                   help="optional long-format CSV overriding JSON weights")
    a.add_argument("--html", default="weightlens-report.html")
    a.add_argument("--json", default="weightlens-report.json")
    args = p.parse_args(argv)

    if args.cmd == "demo":
        snap = load_snapshot(json.dumps(synthetic_snapshot()))
        synthetic = True
    else:
        with open(args.snapshot, encoding="utf-8") as fh:
            snap = load_snapshot(fh.read())
        if args.weights_csv:
            with open(args.weights_csv, encoding="utf-8") as fh:
                snap["_weights"] = weights_from_csv(fh.read())
        synthetic = bool(snap.get("synthetic"))

    result = audit(snap)
    with open(args.json, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    with open(args.html, "w", encoding="utf-8") as fh:
        fh.write(render_html(result, synthetic=synthetic))
    print(f"risk_score={result['risk_score']}/100  "
          f"findings={len(result['findings'])}  verdict={result['verdict']}")
    for f in result["findings"]:
        print(f"  [{f['severity'].upper()}] {f['code']}: {f['message']}")
    print(f"wrote {args.json} and {args.html}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
