# Structured Extraction Pipeline

Convert a UTF-8 invoice into validated, structured JSON. The pipeline checks every line total and reconciles the invoice using exact decimal arithmetic. It independently checks each provided citation against its source line and marks incomplete evidence for review.

## Run the offline demo

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked
uv run --locked extract-invoice examples/standard-invoice.txt
uv run --locked extract-invoice examples/decimal-invoice.txt
```

The default provider reads the sample format deterministically. Header labels use `Label: value` and item lines use `Item: description | quantity | unit price | amount`. The examples contain synthetic data. Source line numbers are one-based and include blank lines.

The JSON contains the invoice, the cited line and match status for each field, the evidence coverage ratio, and the number of attempts. Monetary values are decimal strings. Exit code 0 indicates a validated, fully cited result, 3 indicates valid JSON requiring evidence review, and 2 indicates a failure without result JSON.

## Use a model

The optional OpenAI Responses adapter sends the numbered plain-text document to OpenAI. Set `OPENAI_API_KEY` in the environment and choose a model with JSON mode support.

```sh
uv run --locked extract-invoice examples/standard-invoice.txt --provider openai --model gpt-4.1-mini
```

Keep sensitive invoices with your approved data processor. The client requests `store: false` and omits invoice data from application error messages. Follow your provider's retention terms and protect the resulting JSON.

## Validation and evidence

1. The pipeline bounds document bytes, line count, provider response size, and attempts.
2. A strict Pydantic contract rejects unexpected keys, malformed fields, unsupported currencies, and unreconciled totals. Currency is limited to USD, GBP, and EUR. The demo supports positive integer quantities, nonnegative two-place amounts, itemized invoices, and ISO dates.
3. The evidence checker compares each structured value to the cited source line. A missing citation, invalid line reference, or unmatched value sets the review flag. Unknown evidence field paths are schema errors.
4. Invalid JSON/schema responses can be retried with an error category. Transient provider transport failures and throttling are retried with short backoff. Permanent request failures surface immediately.

Evidence coverage means the fraction of fields with a matching citation. Matching text cannot establish whether a line carries the correct meaning, whether an invoice is authentic, or whether a candidate included every source row. For generic invoices, visually check line meaning and completeness before payment. Invoices that require OCR, discounts, partial quantities, or credits are outside the demo's contract. The pipeline is a local CLI and Python library. It does not provide authentication, durable queues, idempotency, access controls, or payment approval. A deployment must supply those controls, restrict access to input and output files, and retain a human approval step. Provider timeouts bound individual network operations, so an enclosing service must enforce its own end-to-end deadline and concurrency limits.

## Checks

```sh
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked bandit -r src
```

Provider tests use deterministic fakes and HTTP mock transports. Repository checks exercise local behavior without model API credentials. See [interview notes](docs/INTERVIEW_NOTES.md).

See the [local verification report](docs/verification.md) for the recorded checks.
