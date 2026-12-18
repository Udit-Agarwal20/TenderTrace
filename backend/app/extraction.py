import re
from datetime import date
from decimal import Decimal

from .clauses import TYPES, classify, segments
from .model import FieldData
from .parser import chunks

MONEY = r"(?:INR|Rs\.?|₹)\s*([\d,]+(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr\b)?"
YEAR = r"(\d+(?:\.\d+)?)\s*years?\b"
DATE = r"\d{4}-\d{2}-\d{2}"
PERIOD = r"FY\s*\d{4}-\d{2,4}"


def first(pattern, s):
    m = re.search(pattern, s, re.IGNORECASE)
    return m[0].strip() if m else None


def amount(s):
    m = re.fullmatch(MONEY, s.strip(), re.IGNORECASE)
    if not m or not re.fullmatch(
        r"(?:\d+|\d{1,3}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", m[1]
    ):
        raise ValueError()
    unit = (m[2] or "").lower()
    return Decimal(m[1].replace(",", "")) * (
        100000 if unit.startswith("l") else 10000000 if unit else 1
    )


def number(s, cat):
    if cat == "Turnover":
        return amount(s)
    m = re.fullmatch(YEAR, s, re.IGNORECASE)
    if not m:
        raise ValueError()
    return Decimal(m[1])


def baseline(text, tender):
    for line in segments(text, tender):
        for cat, title, evidence, mandatory, warning in classify(line, tender):
            val = first(
                {"Turnover": MONEY, "Experience": YEAR, "Deadline": DATE}.get(
                    cat, r"\bactive\b|ISO\s*\d+" if cat in ("GST", "ISO") else MONEY
                ),
                line,
            )
            yield FieldData(
                title=title,
                category=cat,
                quote=line,
                mandatory=mandatory,
                condition=None,
                evidence=evidence,
                value=val,
                op=">=" if tender and first(r"minimum|at least", line) else None,
                period=first(PERIOD, line),
                expires=first(DATE, line) if cat == "ISO" else None,
                warning=warning,
            )


def grounded_fields(obj, tender):
    """Recover only unique, literal source spans. Leave ambiguity for review."""
    q = obj.quote
    row = obj.model_dump()
    for key in ("value", "period", "expires"):
        v = row[key]
        if v and v not in q:
            matches = re.findall(re.escape(v), q, re.I)
            if len(matches) == 1:
                row[key] = matches[0]
    standards = re.findall(r"\bISO\s*\d+\b", q, re.I)
    if (
        obj.category == "Certification"
        and len(standards) == 1
        and row["value"] == standards[0]
        and not first(r"\b(?:or|alternative|equivalent|and|either)\b", q)
    ):
        row["category"] = "ISO"
    periods = re.findall(PERIOD, q, re.I)
    if (
        obj.category == "Turnover"
        and len(periods) == 1
        and row["condition"] == periods[0]
        and row["period"] in (None, periods[0])
    ):
        row["period"] = periods[0]
        row["condition"] = None
    if (
        obj.category == "GST"
        and not tender
        and re.match(r"^GST registration\s*:\s*active\b", q, re.I)
    ):
        status = first(r"\bactive\b", q)
        row["value"] = status
        if re.fullmatch(
            r"(?:registration )?status\s*:\s*active[.]?", obj.warning or "", re.I
        ):
            row["warning"] = None
    missing = [k for k in ("value", "period", "expires") if row[k] and row[k] not in q]
    if missing:
        for key in missing:
            row[key] = None
        row["warning"] = "Confirm unsupported fields against source."
    return FieldData.model_validate(row), len(missing)


def refresh_vectors(items, ai):
    # Re-embed from validated quotes only. Never reuse vectors by length alone.
    if not ai:
        return [{k: v for k, v in item.items() if k != "vector"} for item in items]
    vectors = ai.embed([row["quote"] for row in items])
    return [
        {**item, "vector": vector} for item, vector in zip(items, vectors, strict=True)
    ]


def extract(doc, ai):
    items = []
    for page, text in chunks(doc["pages"]):
        tender = bool(doc["project"])
        for obj in ai.extract(text, tender) if ai else baseline(text, tender):
            if ai:
                obj, invalid = grounded_fields(obj, tender)
                ai.invalid_fields += invalid
            row = obj.model_dump()
            q = obj.quote
            if q not in text:
                raise ValueError("Untraceable quotation")
            if any(v and v not in q for v in [obj.value, obj.period, obj.expires]):
                raise ValueError("Untraceable value")
            if any(
                v and not all(n in q for n in re.findall(r"\d+", v))
                for v in [obj.title, obj.evidence, obj.condition]
            ):
                row["warning"] = "Check unsupported details"
            if first(
                r"\b(or|unless|exempt\w*|average|except|if|either|not|waived|alternative|may|subject to|optional)\b",
                q,
            ):
                row["warning"] = "Check conditions or exceptions"
            if first(
                r"\b(?:withdrawn|revoked|suspended|inactive|superseded|invalid|cancelled|archived)\b",
                q,
            ):
                row["warning"] = "Check current validity."
            if obj.category in TYPES and not first(TYPES[obj.category][2], q):
                row["warning"] = "Check category against source"
            if obj.category in ("Turnover", "Experience"):
                pattern = MONEY if obj.category == "Turnover" else YEAR
                if (
                    first(pattern, q) != obj.value
                    or len(re.findall(pattern, q, re.IGNORECASE)) != 1
                    or first(PERIOD, q) != obj.period
                ):
                    row["warning"] = "Check amounts, units and period"
                if tender and (obj.op != ">=" or not first(r"\bminimum\b|at least", q)):
                    row["warning"] = "Confirm threshold operator"
            if obj.category == "ISO" and (
                not obj.value or first(r"ISO\s*\d+", q) != obj.value
            ):
                row["warning"] = "Verify the standard number."
            if obj.category == "Turnover" and (
                first(
                    r"\b(?:million|billion|thousand|hundred|k|mn|bn|USD|EUR|GBP)\b", q
                )
                or len(re.findall(PERIOD, q, re.I)) > 1
            ):
                row["warning"] = "Review multiple periods or unsupported units."
            if obj.category == "ISO" and len(re.findall(r"\bISO\s*\d+", q, re.I)) != 1:
                row["warning"] = "Confirm each standard individually."
            if obj.category == "Deadline":
                if len(re.findall(DATE, q)) != 1:
                    row["warning"] = "Multiple or unrecognized dates."
                try:
                    date.fromisoformat(obj.value or "")
                except ValueError:
                    row["warning"] = "Confirm date format"
            items.append(
                {
                    **row,
                    "id": f"{doc['id']}:{len(items)}",
                    "doc": str(doc["id"]),
                    "page": page,
                    "name": doc["name"],
                    "reviewed": False,
                }
            )
    if tender and not items:
        raise ValueError("No requirements recognized")
    return refresh_vectors(items, ai) if ai else items
