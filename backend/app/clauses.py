"""Conservative discovery of English obligations. Exact slices stay citable."""

import re

TYPES = {
    "Exemption": (
        "Possible exemption",
        "Exemption documentation",
        r"\b(?:exempt\w*|waiv\w*)\b",
    ),
    "Turnover": ("Annual turnover", "Audited statement", r"\bturnover\b"),
    "GST": (
        "GST registration",
        "GST certificate",
        r"\bGST(?:IN|\s+registration|\s+certificate)\b",
    ),
    "Experience": (
        "Relevant experience",
        "Completion letter",
        r"\b(?:experience|similar (?:works?|projects?|contracts?)|contract examples?|past performance|completed projects?)\b",
    ),
    "ISO": ("ISO certification", "Valid ISO certificate", r"\bISO\s*\d+\b"),
    "Authorization": (
        "Manufacturer authorization",
        "Manufacturer letter",
        r"\b(?:manufacturer(?:'s)?|OEM)\s+authori[sz]ation\b",
    ),
    "Deadline": (
        "Submission deadline",
        "Submission confirmation",
        r"\b(?:submission deadline|closing date|last date for submission|due date|(?:bids?|tenders?|responses?)\b.{0,45}\b(?:received|submitted) by)\b",
    ),
    "Registration": (
        "Business registration",
        "Registration certificate",
        r"\b(?:Udyam|MSME|incorporation|registration certificate)\b",
    ),
    "Security": (
        "Bid security",
        "Security instrument",
        r"\b(?:EMD|earnest money|bid security|performance guarantee)\b",
    ),
    "Fee": (
        "Procurement fee",
        "Payment record",
        r"\b(?:application|processing|tender|bid) fees?\b",
    ),
    "Insurance": (
        "Insurance coverage",
        "Policy schedule",
        r"\b(?:insurance|indemnity cover|liability cover|policy coverage)\b",
    ),
    "Declaration": (
        "Bid declaration",
        "Signed declaration",
        r"\b(?:declaration|undertaking|affidavit)\b",
    ),
    "Certification": (
        "Professional qualification",
        "Certification record",
        r"\b(?:licen[cs]e|accreditation|certification|permit)\b",
    ),
    "Financial": (
        "Financial standing",
        "Financial statements",
        r"\b(?:liquidity|net worth|solvency|gearing|financial standing|financial probity)\b",
    ),
    "Submission": (
        "Submission instructions",
        "Submission record",
        r"\b(?:submit\w*|filed|lodged)\b",
    ),
}

OBLIGATION = re.compile(
    r"\b(?:must|shall|required|mandatory|minimum|at least|maximum|compulsory|optional|exempt\w*|waiv\w*|should|obliged)\b|^(?:please\s+)?(?:submit|attach|provide|include|enclose|furnish|supply)\b",
    re.I,
)
OPTIONAL = re.compile(
    r"\b(?:optional|voluntary|not (?:required|mandatory)|may choose)\b", re.I
)
UNCERTAIN = re.compile(
    r"\b(?:should|may|unless|where applicable|if|either|or|subject to|except\w*)\b",
    re.I,
)
BOUNDARY = re.compile(r"(?<=[;.!?])\s+(?=[A-Z])|\n(?=\s*(?:[A-Z0-9•*-]|\n))")


def segments(text, tender):
    # Keep lowercase line wraps with their parent clause. Never synthesize source text.
    for line in BOUNDARY.split(text) if tender else text.splitlines():
        line = line.strip()
        if len(line.split()) < 2 or re.match(
            r"^(?:contents?|index|table of contents)\b", line, re.I
        ):
            continue
        yield line


def classify(line, tender):
    kinds = [
        name
        for name, (_, _, pattern) in TYPES.items()
        if re.search(pattern, line, re.I)
    ]
    if len(line) > 1500:
        raise ValueError("Clause too long for reliable rule extraction")
    cue = OBLIGATION.search(line)
    if tender:
        if not cue and not (kinds and re.search(r"\d|[:=]|\bdue\b", line, re.I)):
            return
        if not kinds and not re.search(
            r"\b(?:must|shall|required|mandatory)\b", line, re.I
        ):
            return
        if not kinds:
            kinds = ["Requirement"]
    elif (
        not kinds
        or (line.isupper() and not re.search(r"\d|[:=]", line))
        or len(line.split()) < 2
    ):
        return
    # A payment exemption, e.g., is not proof of a payment obligation.
    if "Exemption" in kinds:
        kinds = ["Exemption"]
    # Distinguish the object of a requirement from its descriptive terms.
    if "ISO" in kinds and "Certification" in kinds:
        other_qualifications = re.sub(
            r"\bISO\s*\d+\s+certification\b", "", line, flags=re.I
        )
        if not re.search(TYPES["Certification"][2], other_qualifications, re.I):
            kinds.remove("Certification")
    if (
        len(kinds) > 1
        and "Deadline" in kinds
        and re.search(
            r"\b(?:on|until|at|through|before|by|as of) (?:the )?(?:bid )?(?:closing date|submission deadline|due date)\b",
            line,
            re.I,
        )
        and not re.search(
            r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}[ /.-]\w+[ /.-]\d{4})\b", line
        )
    ):
        kinds.remove("Deadline")
    if len(kinds) > 1 and "Submission" in kinds:
        kinds.remove("Submission")
    for kind in kinds:
        title, evidence, _ = TYPES.get(
            kind, ("Other obligation", "Proof requested in the clause", None)
        )
        mandatory = None
        warning = None
        if tender:
            mandatory = (
                False
                if OPTIONAL.search(line)
                else True
                if (cue or kind == "Deadline") and not UNCERTAIN.search(line)
                else None
            )
            if mandatory is not True:
                warning = "Check applicability against the full terms."
            if len(kinds) > 1 or kind in ("Requirement", "Exemption"):
                warning = "Review scope and conditions manually."
        elif cue or re.search(
            r"\b(?:previous|archived|suspended|cancelled|revoked|withdrawn|inactive|invalid|expired|superseded|terminated)\b",
            line,
            re.I,
        ):
            warning = "Confirm this is current company evidence, not a requirement or historical statement."
        yield kind, title, evidence, mandatory, warning
