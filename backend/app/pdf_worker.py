"""Isolated, time-limited text extraction for untrusted uploads."""

import json
import sys


def main():
    if sys.platform == "linux":
        import resource

        limit = 384 * 1024**2
        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        resource.setrlimit(resource.RLIMIT_CPU, (15, 16))
    from app.parser import parse

    try:
        print(json.dumps({"pages": parse(sys.stdin.buffer.read())}))
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}))


if __name__ == "__main__":
    main()
