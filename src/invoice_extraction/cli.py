"""Extract a UTF-8 invoice and write validated JSON to stdout."""

import argparse
import os
import sys
from pathlib import Path

import httpx

from .pipeline import MAX_DOCUMENT_BYTES, ExtractionError, extract_invoice
from .providers import DemoProvider, OpenAIProvider, ProviderError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("--provider", choices=["demo", "openai"], default="demo")
    parser.add_argument("--attempts", choices=range(1, 6), type=int, default=3)
    parser.add_argument("--model", default="gpt-4.1-mini")
    args = parser.parse_args(argv)
    try:
        with args.document.open("rb") as source:
            raw = source.read(MAX_DOCUMENT_BYTES + 1)
        if len(raw) > MAX_DOCUMENT_BYTES:
            raise ExtractionError("document exceeds the byte limit")
        document = raw.decode("utf-8")
        if args.provider == "openai":
            api_key = os.environ.get("OPENAI_API_KEY")
            if not api_key:
                raise ProviderError("OPENAI_API_KEY is required")
            with httpx.Client() as client:
                result = extract_invoice(
                    document,
                    OpenAIProvider(client, api_key, args.model),
                    max_attempts=args.attempts,
                )
        else:
            result = extract_invoice(document, DemoProvider(), max_attempts=args.attempts)
    except (OSError, UnicodeError):
        print("Unable to read a UTF-8 document", file=sys.stderr)
        return 2
    except (ProviderError, ExtractionError) as error:
        print(str(error), file=sys.stderr)
        return 2
    print(result.model_dump_json(indent=2))
    return 3 if result.requires_review else 0
