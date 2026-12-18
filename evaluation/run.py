"""Offline by default. Run from backend with PYTHONPATH=. and optionally --live."""

import json
import resource
import sys
import time
from pathlib import Path

from benchmark import evaluate_cases
from budget import Budget

from app.config import ROOT, cfg
from app.extraction import extract
from app.jobs import engine
from app.model import Provider
from app.parser import parse
from app.verification import assess, compare

gold = json.loads(Path(__file__).with_name("gold.json").read_text())


def run(ai):
    start = time.perf_counter()
    scores = {}

    def add(k, a, b=1):
        correct, total = scores.get(k, (0, 0))
        scores[k] = correct + int(a), total + b

    heldout = "--heldout" in sys.argv
    if not heldout:
        demo(ai, add)
    times = evaluate_cases(ai, add, heldout)
    print(
        json.dumps(
            dict(
                engine=engine(ai),
                excerpt_latency_ms=times,
                estimated_usd=ai.estimated_cost() if ai else 0,
                scores=scores,
                seconds=round(time.perf_counter() - start, 4),
                peak_rss_native=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                usage=ai.usage if ai else {},
            ),
            indent=2,
        )
    )


def demo(ai, add):
    def read(name, tender):
        pages = parse((ROOT / "demo" / name).read_bytes())
        return pages, extract(dict(id=name, name=name, project=tender, pages=pages), ai)

    facts = []
    for file in ["Turnover", "ISO", "Experience", "GST"]:
        facts.extend(read(file + ".pdf", False)[1])
    versions = []
    for i in range(2):
        pages, rows = read(f"Electrical-AMC-v{i + 1}.pdf", True)
        versions.append(rows)
        results = assess(rows, facts, ai)
        hits = 0
        for cat, page, proof, *target in gold["demo"]:
            row = next((r for r in results if r["category"] == cat), None)
            hits += bool(row)
            add(
                "page and exact quote",
                row is not None
                and row["page"] == page
                and row["quote"] in pages[page - 1],
            )
            add("status", row is not None and row["status"] == target[i])
            add(
                "top evidence including absence",
                row is not None
                and (row["sources"][0]["name"] if row["sources"] else None) == proof,
            )
            if target[i + 2]:
                add(
                    "threshold or date exact",
                    row is not None and row["value"] == target[i + 2],
                )
        add("demo precision", hits, len(rows))
        add("demo recall", hits, len(gold["demo"]))
    changes = compare(*versions)
    hits = len(
        {
            (x["after"] or x["before"])["category"]
            for x in changes
            if x["kind"] == "Modified"
        }
        & set(gold["changes"])
    )
    add("change precision", hits, len(changes))
    add("change recall", hits, len(gold["changes"]))
    for example in gold["public"]:
        text = "\n".join(q for _, q in example["clauses"])
        try:
            rows = extract(
                dict(id="notice", name=example["source"], project=True, pages=[text]),
                ai,
            )
        except ValueError as e:
            if str(e) != "No requirements recognized":
                raise
            rows = []
        hits = sum(
            any(x["quote"] == q and x["category"] == cat for x in rows)
            for cat, q in example["clauses"]
        )
        add("public exact precision", hits, len(rows))
        add("public exact recall", hits, len(example["clauses"]))


if "--live" not in sys.argv:
    run(None)
else:
    if not cfg.ai_key:
        sys.exit("Configure AI_KEY first")
    if not cfg.live_evaluation:
        sys.exit("Set LIVE_EVALUATION=true explicitly for this command only")
    budget = Budget(
        ROOT / "backend/.local/evaluation.sqlite", cfg.evaluation_budget_usd
    )
    ai = Provider(budget)
    try:
        run(ai)
    finally:
        print(json.dumps(budget.summary()), file=sys.stderr)
