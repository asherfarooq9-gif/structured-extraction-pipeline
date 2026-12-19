# Verification

Local verification recorded on 2026-12-19 UTC.

The dependency audit checks the locked runtime dependencies against PyPI advisory data.

## Locked environment

Command `uv sync --locked`.

Exit status `0`.

```text
Resolved 25 packages in 1ms
Checked 24 packages in 0.85ms
```

## Tests

Command `uv run --locked pytest -q`.

Exit status `0`.

```text
..........................                                               [100%]
26 passed in 0.24s
```

## Lint

Command `uv run --locked ruff check .`.

Exit status `0`.

```text
All checks passed!
```

## Formatting

Command `uv run --locked ruff format --check .`.

Exit status `0`.

```text
9 files already formatted
```

## Static security scan

Command `uv run --locked bandit -r src`.

Exit status `0`.

```text
[main]	INFO	profile include tests: None
[main]	INFO	profile exclude tests: None
[main]	INFO	cli include tests: None
[main]	INFO	cli exclude tests: None
[main]	INFO	running on Python 3.12.14
Run started:2026-12-19 09:22:14.886055+00:00

Test results:
	No issues identified.

Code scanned:
	Total lines of code: 329
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
Files skipped (0):
```

## Runtime dependency audit

Command `uvx --from pip-audit==2.10.0 pip-audit --disable-pip --require-hashes --strict --progress-spinner off -r runtime.txt`.

Exit status `0`.

```text
No known vulnerabilities found
```

## Hardening verification

The following checks ran after the provider input and response handling changes on 2026-12-19 UTC.

```text
uv run --locked pytest -q
32 passed in 0.40s

uv run --locked ruff check .
All checks passed!

uv run --locked ruff format --check .
9 files already formatted

uv run --locked bandit -r src
No issues identified. 339 lines of code scanned. 0 skipped.

Locked runtime dependency export audited with pip-audit 2.10.0
No known vulnerabilities found.
```
