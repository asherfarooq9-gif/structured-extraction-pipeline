"""Bound provider retries and verify dollar amounts and field evidence."""

import re
import time
from collections.abc import Callable, Iterator, Sequence
from datetime import date
from decimal import Decimal

from pydantic import ValidationError

from .models import Candidate, Extraction, FieldEvidence, Invoice
from .providers import HEADER_LABELS, ITEM_FIELDS, ExtractionProvider, TransientProviderError

MAX_DOCUMENT_BYTES = 32_768
_MAX_RESULT_CHARS = 80_000
_NUMBER = re.compile(r"(?<![\w.,-])(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?(?![\w.,-])")

FieldValue = str | Decimal | int | date


class ExtractionError(Exception):
    """The pipeline could not produce a structurally valid invoice."""


def _values(invoice: Invoice) -> Iterator[tuple[str, FieldValue]]:
    for key in HEADER_LABELS.values():
        yield key, getattr(invoice, key)
    for index, item in enumerate(invoice.line_items):
        for field in ITEM_FIELDS:
            yield f"line_items.{index}.{field}", getattr(item, field)


def _match(value: FieldValue, line: str) -> bool:
    if isinstance(value, (int, Decimal)):
        values = _NUMBER.findall(line)
        if isinstance(value, int):
            values = [number for number in values if "." not in number]
        else:
            values = [number for number in values if "." in number]
        return any(Decimal(number.replace(",", "")) == value for number in values)

    expected = value.isoformat() if isinstance(value, date) else value
    folded = " ".join(line.casefold().split())
    normalized = " ".join(expected.casefold().split())
    return bool(re.search(rf"(?<!\w){re.escape(normalized)}(?!\w)", folded))


def _evidence_text(field: str, line: str) -> str:
    label, separator, value = line.partition(":")
    if not separator:
        return line
    label = label.strip()
    if label in HEADER_LABELS:
        return value if HEADER_LABELS[label] == field else ""
    if label == "Item":
        parts = value.split("|")
        item_field = field.rsplit(".", 1)[-1]
        if field.startswith("line_items.") and len(parts) == len(ITEM_FIELDS):
            return parts[ITEM_FIELDS.index(item_field)]
        return ""
    return line


def _verify(candidate: Candidate, lines: Sequence[str], attempts: int) -> Extraction:
    values = dict(_values(candidate.invoice))
    if candidate.evidence.keys() - values.keys():
        raise ExtractionError("invalid_evidence_path")
    evidence: list[FieldEvidence] = []
    for field, value in values.items():
        line = candidate.evidence.get(field)
        status = "missing"
        if line is not None:
            cited = _evidence_text(field, lines[line - 1]) if line <= len(lines) else ""
            status = "matched" if _match(value, cited) else "mismatch"
        evidence.append(FieldEvidence(field=field, line=line, status=status))
    matches = sum(item.status == "matched" for item in evidence)
    return Extraction(
        invoice=candidate.invoice,
        evidence=evidence,
        matched_fields=matches,
        total_fields=len(values),
        evidence_coverage=matches / len(values),
        requires_review=matches != len(values),
        attempts=attempts,
    )


def extract_invoice(
    document: str,
    provider: ExtractionProvider,
    *,
    max_attempts: int = 3,
    sleep: Callable[[float], None] = time.sleep,
) -> Extraction:
    """Return a validated invoice or raise a sanitized error after bounded attempts."""
    if type(max_attempts) is not int or not 1 <= max_attempts <= 5:
        raise ValueError("max_attempts must be between 1 and 5")
    try:
        document_bytes = document.encode("utf-8")
    except UnicodeEncodeError:
        raise ExtractionError("document must be valid UTF-8 text") from None
    if len(document_bytes) > MAX_DOCUMENT_BYTES:
        raise ExtractionError("document exceeds the byte limit")
    if not document.strip() or "\x00" in document:
        raise ExtractionError("document must be nonempty plain text")
    lines = tuple(document.splitlines())
    if len(lines) > 1000:
        raise ExtractionError("document exceeds the line limit")

    feedback = None
    for attempt in range(1, max_attempts + 1):
        try:
            raw = provider.extract(lines, feedback)
            if len(raw) > _MAX_RESULT_CHARS:
                raise ExtractionError("output_size_limit")
            candidate = Candidate.model_validate_json(raw)
            return _verify(candidate, lines, attempt)
        except TransientProviderError:
            feedback = "provider_unavailable"
            if attempt < max_attempts:
                sleep(0.25 * 2 ** (attempt - 1))
        except ValidationError:
            feedback = "invalid_json_or_invoice_schema"
        except ExtractionError as error:
            feedback = str(error)
    raise ExtractionError(f"extraction failed after {max_attempts} attempt(s): {feedback}")
