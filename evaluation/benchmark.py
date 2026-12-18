"""Run the same independent reference labels against either engine."""

from time import perf_counter

from app.extraction import extract


def case_text(case):
    return "\n".join(text for _, text in case["lines"])


def evaluate_cases(ai, add, cases, group_name=None):
    times = []
    for case in cases:
        group = (
            "extended synthetic"
            if case["id"].startswith("synthetic")
            else "extended public"
        )
        if group_name:
            group = group_name
        # Only unlabeled source text is passed to the pipeline.
        page = case_text(case)
        gold = {(category, text) for category, text in case["lines"] if category}
        start = perf_counter()
        try:
            rows = extract(
                {"id": case["id"], "name": "extract", "project": True, "pages": [page]},
                ai,
            )
        except ValueError as exc:
            if str(exc) != "No requirements recognized":
                raise
            rows = []
        times.append(perf_counter() - start)
        found = {(r["category"], r["quote"]) for r in rows}
        exact = len(found & gold)
        spans = len({q for _, q in gold} & {q for _, q in found})
        add(group + " precision", exact, len(rows))
        add(group + " recall", exact, len(gold))
        add(group + " span recall", spans, len(gold))
        add(
            group + " grounded quotes",
            sum(r["page"] == 1 and r["quote"] in page for r in rows),
            len(rows),
        )
        add(
            group + " negative lines flagged",
            sum(
                any(r["quote"] == q for r in rows)
                for cat, q in case["lines"]
                if not cat
            ),
            sum(not cat for cat, _ in case["lines"]),
        )
    return sorted(round(t * 1000, 3) for t in times)
