import csv
import io


def export(rows):
    buf = io.StringIO()
    out = csv.writer(buf)
    keys = [
        "title",
        "category",
        "status",
        "value",
        "period",
        "quote",
        "name",
        "page",
        "reason",
        "action",
        "review",
        "proof",
    ]
    out.writerow(keys)
    for r in rows:
        proof = " | ".join(
            f"{x['name']} p.{x['page']} {x['quote']}" for x in r["sources"]
        )
        values = [str({**r, "proof": proof}.get(k) or "") for k in keys]
        out.writerow(
            [
                "'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v
                for v in values
            ]
        )
    return "\ufeff" + buf.getvalue()
