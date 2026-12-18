"""Offline by default. Live input is limited to hash-checked fixtures."""

import argparse
import hashlib
import json
import os
import resource
import sys
import time
from pathlib import Path

from benchmark import case_text, evaluate_cases
from budget import Budget

from app.config import ROOT
from app.extraction import extract
from app.jobs import engine
from app.model import MODELS, Provider
from app.parser import chunks, parse
from app.quota import require_free_project
from app.verification import assess, compare

MANIFEST = {
    name: sha
    for sha, name in (
        line.split()
        for line in Path(__file__).with_name("fixtures.sha256").read_text().splitlines()
    )
}
SMOKE = "Minimum annual turnover: INR 10 lakh for FY 2025-26."


def fixture(name):
    data = (ROOT / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != MANIFEST[name]:
        raise ValueError(
            "Fixture changed. Review privacy and licensing before updating its hash."
        )
    return data


def run(ai, add, group, gold, documents, cases):
    if gold:
        demo(ai, add, gold, documents)
    return evaluate_cases(ai, add, cases, group)


def demo(ai, add, gold, documents):
    def read(name, tender):
        pages = documents[name]
        return pages, extract(dict(id=name, name=name, project=tender, pages=pages), ai)

    facts = []
    for file in ["Turnover", "ISO", "Experience", "GST"]:
        facts.extend(read(file + ".pdf", False)[1])
    versions = []
    for i in range(2):
        name = f"Electrical-AMC-v{i + 1}.pdf"
        try:
            pages, rows = read(name, True)
        except ValueError as exc:
            if str(exc) != "No requirements recognized":
                raise
            pages, rows = documents[name], []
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
            if cat in ("Turnover", "Experience"):
                add(
                    "numeric threshold with units",
                    row is not None and row["value"] == target[i + 2],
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


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    parser.add_argument("--model", choices=MODELS)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--heldout", action="store_true")
    group.add_argument("--fresh", action="store_true")
    group.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.smoke and not args.live:
        parser.error("Smoke tests require --live")
    if args.model and not (args.live or args.replay):
        parser.error("Model selection requires --live or --replay")
    if args.live:
        require_free_project()
    start = time.perf_counter()
    name, label = (
        ("fresh", "fresh synthetic")
        if args.fresh
        else (("heldout", "held-out synthetic") if args.heldout else ("cases", None))
    )
    cases = [] if args.smoke else json.loads(fixture(f"evaluation/{name}.json"))
    gold = None
    documents = {}
    if not label and not args.smoke:
        gold = json.loads(fixture("evaluation/gold.json"))
        documents = {
            Path(n).name: parse(fixture(n)) for n in MANIFEST if n.startswith("demo/")
        }
    scores = {}

    def add(key, success, total=1):
        hits, count = scores.get(key, (0, 0))
        scores[key] = (hits + int(success), count + total)

    ai = None
    if args.live or args.replay:
        os.umask(0o077)
        facts = []
        tenders = [SMOKE] if args.smoke else [case_text(c) for c in cases]
        for name, pages in documents.items():
            target = tenders if name.startswith("Electrical-AMC-") else facts
            target.extend(text for _, text in chunks(pages))
        if gold:
            tenders.extend(
                "\n".join(q for _, q in ex["clauses"]) for ex in gold["public"]
            )
        budget = Budget(
            ROOT / "backend/.local",
            facts + tenders,
            cache=not args.smoke,
            replay=args.replay,
        )
        ai = Provider(budget, args.model)
    try:
        if args.smoke:
            rows = extract(
                {"id": "smoke", "project": True, "name": "smoke", "pages": [SMOKE]}, ai
            )
            if not any(
                x.get("vector") and x["quote"] in SMOKE and x["value"] == "INR 10 lakh"
                for x in rows
            ):
                raise ValueError("Gemini smoke test failed validation")
            print(
                json.dumps(
                    {
                        "engine": ai.engine,
                        "structured_generation": True,
                        "embedding": True,
                        "usage": budget.summary(),
                    }
                )
            )
            return
        if ai:
            # Batch independent inputs by task. Only quote text is embedded.
            ai.prepare(facts, False)
            ai.prepare(tenders, True)
            ai.embed([item.quote for page in ai.pages.values() for item in page])
        times = run(ai, add, label, gold, documents, cases)
        print(
            json.dumps(
                dict(
                    engine=engine(ai),
                    mode="offline replay"
                    if args.replay
                    else "live"
                    if args.live
                    else "rules",
                    scores=scores,
                    excerpt_latency_ms=times if not ai else None,
                    seconds=round(time.perf_counter() - start, 4),
                    peak_rss_native=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    usage=budget.summary() if ai else {},
                    rejected_quotes=ai.rejected_quotes if ai else 0,
                    invalid_fields=ai.invalid_fields if ai else 0,
                    estimated_usd=0,
                ),
                indent=2,
            )
        )
    finally:
        if ai:
            ai.close()
            print(json.dumps(budget.summary()), file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError) as exc:
        # Pydantic errors may contain provider payloads.
        sys.exit(
            str(exc)
            if type(exc) in (ValueError, RuntimeError) and str(exc)
            else "Validation failed"
        )
