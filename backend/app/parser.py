from io import BytesIO

from pypdf import PdfReader

from .config import cfg


def parse(raw: bytes) -> list[str]:
    if len(raw) > cfg.max_mb * 1024**2 or not raw.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF or file too large")
    try:
        pdf = PdfReader(BytesIO(raw))
        if pdf.is_encrypted or not 1 <= len(pdf.pages) <= cfg.max_pages:
            raise ValueError()
        pages = []
        size = 0
        for page in pdf.pages:
            text = page.extract_text().strip().replace("\x00", "")
            size += len(text)
            pages.append(text)
            if size > 350000:
                break
    except Exception as e:
        raise ValueError(f"Use an unlocked PDF with 1–{cfg.max_pages} pages") from e
    if any(len("".join(t.split())) < 20 for t in pages):
        raise ValueError(
            "Insufficient text on one or more pages. Run OCR first or remove blank pages."
        )
    if sum(map(len, pages)) > 350000:
        raise ValueError("Too much text. Split the document first.")
    return pages


def chunks(pages):
    for page, body in enumerate(pages, 1):
        block = ""
        for line in body.splitlines(keepends=True):
            if len(line) > 6000:
                raise ValueError("Review long unstructured text manually")
            if len(block) + len(line) > 6000:
                yield page, block
                block = ""
            block += line
        if block.strip():
            yield page, block


def parse_upload(raw: bytes) -> list[str]:
    import json
    import os
    import subprocess
    import sys

    if len(raw) > cfg.max_mb * 1024**2 or not raw.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF or file too large")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "app.pdf_worker"],
            input=raw,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=20,
            env={
                "PATH": os.defpath,
                "MAX_MB": str(cfg.max_mb),
                "MAX_PAGES": str(cfg.max_pages),
            },
        )
        data = json.loads(result.stdout)
    except (subprocess.SubprocessError, ValueError, OSError) as exc:
        raise ValueError(
            "Could not safely read this PDF. Split the file or export a new text PDF."
        ) from exc
    if "error" in data:
        raise ValueError(data["error"])
    return data["pages"]
