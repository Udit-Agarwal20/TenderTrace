import operator
import re
from datetime import date
from difflib import SequenceMatcher

from .extraction import DATE, first, number

OPS = {
    ">=": operator.ge,
    ">": operator.gt,
    "=": operator.eq,
    "<": operator.lt,
    "<=": operator.le,
}


def similarity(a, b):
    x, y = a.get("vector"), b.get("vector")
    if x and y and len(x) == len(y):
        return sum(i * j for i, j in zip(x, y))
    return SequenceMatcher(None, a["quote"].lower(), b["quote"].lower()).ratio()


def clean(row):
    return {k: v for k, v in row.items() if k != "vector"}


def verify(r, facts, reference, ai=None):
    cat = r["category"]
    same = [x for x in facts if x["category"].lower() == cat.lower()]
    ranked = sorted(same or facts, key=lambda f: similarity(r, f), reverse=True)
    refs = ranked[:4] if same else []
    advice = None

    def result(status, reason, action):
        return {
            **clean(r),
            "status": status,
            "reason": reason,
            "action": action,
            "sources": [clean(x) for x in refs],
            "advice": advice,
        }

    def review(why):
        return result(
            "Review", why, "Check the original clause and confirm applicability."
        )

    if r["warning"] or r["condition"] or r["mandatory"] is None:
        return review(r["warning"] or r["condition"] or "Confirm applicability")
    if cat == "Deadline":
        return review(
            "Submission date recorded. Confirm the time and portal instructions."
        )
    if ai and ranked:
        j = ai.judge(r["quote"], [f["quote"] for f in ranked[:4]])
        if j.index is not None:
            best = ranked[j.index]
            refs = [best] + [x for x in refs if x != best]
            if not re.search(r"\d", j.reason + j.action):
                advice = j.reason + " " + j.action
            if not same or j.verdict != "candidate":
                return review("Possible semantic match. Confirm scope.")
        elif same or j.verdict != "unrelated":
            return review("Evidence relevance uncertain.")
    if not same:
        return result(
            "Missing",
            "No matching fact found in the available records.",
            "Obtain or check " + r["evidence"] + ".",
        )
    if any(x["warning"] or x["condition"] for x in same):
        return review("Ambiguous evidence. Check source.")
    if r["period"]:
        same = [x for x in same if x["period"] == r["period"]]
        if not same:
            return review("Financial periods do not match.")
        refs = same[:4]
    if len(same) > 4:
        return review("Multiple records. Confirm which one applies.")
    f = same[0]
    try:
        if cat in ("Turnover", "Experience"):
            if cat == "Turnover" and not r["period"]:
                return review("Confirm financial period.")
            if cat == "Experience" and not all(
                first("electrical maintenance", x["quote"]) for x in [r, *same]
            ):
                return review("Confirm experience scope.")
            values = {number(x["value"] or "", cat) for x in same}
            if len(values) > 1:
                return result(
                    "Conflict",
                    "Different amounts or durations for the same criterion.",
                    "Reconcile the records.",
                )
            if r["op"] not in OPS:
                return review("Confirm comparison operator.")
            actual, required = values.pop(), number(r["value"] or "", cat)
            ok = OPS[r["op"]](actual, required)
            reason = f"{f['value']} {'meets' if ok else 'falls outside'} the threshold {r['op']} {r['value']}."
            if not ok and cat == "Turnover" and r["op"] == ">=":
                reason = f"₹{actual:,} is ₹{required - actual:,} below the ₹{required:,} minimum."
            return result(
                "Supported" if ok else "Insufficient",
                reason,
                "Confirm the original record."
                if ok
                else "Check alternative eligibility clauses.",
            )
        if len({(x["value"], x["expires"]) for x in same}) > 1:
            return result(
                "Conflict",
                "Records disagree.",
                "Confirm the latest applicable document.",
            )
        if cat == "ISO":
            if (
                not reference
                or not f["expires"]
                or not r["value"]
                or r["value"] != f["value"]
            ):
                return review("Confirm certificate type and validity.")
            if not f["reviewed"] and (
                first(DATE, f["quote"]) != f["expires"]
                or not first("valid until|expires", f["quote"])
            ):
                return review("Confirm expiry.")
            if date.fromisoformat(f["expires"]) < reference:
                return result(
                    "Expired",
                    f"Expired {f['expires']} before {reference}.",
                    "Request a renewed certificate.",
                )
        elif cat == "GST":
            if not all(
                first(r"\bactive\b", x["quote"])
                and (x["value"] or "").lower() == "active"
                for x in same
            ):
                return review("Confirm active registration.")
            ids = {first(r"GSTIN:\s*[\w-]+", x["quote"]) for x in same}
            if len(ids) > 1:
                return result(
                    "Conflict",
                    "GST identifiers disagree.",
                    "Confirm the correct registration.",
                )
        else:
            return review("Review the suggested evidence against this clause.")
    except (TypeError, ValueError):
        return review("Unrecognized value or date.")
    return result(
        "Supported",
        "Matching registration or certificate text found.",
        "Confirm authenticity and current validity.",
    )


def assess(reqs, facts, ai):
    dates = [r for r in reqs if r["category"] == "Deadline"]
    ref = (
        date.fromisoformat(dates[0]["value"])
        if len(dates) == 1 and not dates[0]["warning"]
        else None
    )
    return [verify(r, facts, ref, ai) for r in reqs]


def compare(old, new):
    remaining = old.copy()
    changes = []
    for item in new:
        candidates = [
            x
            for x in remaining
            if x["category"] == item["category"] or similarity(x, item) > 0.83
        ]
        best = max(candidates, key=lambda x: similarity(x, item), default=None)
        if best is None:
            changes.append(dict(kind="Added", before=None, after=clean(item)))
            continue
        remaining.remove(best)
        if best["quote"] != item["quote"]:
            changes.append(dict(kind="Modified", before=clean(best), after=clean(item)))
    return changes + [
        dict(kind="Removed", before=clean(x), after=None) for x in remaining
    ]
