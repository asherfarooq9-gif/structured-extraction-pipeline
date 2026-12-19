# Interview notes

**Walk through one request.** The CLI reads a bounded UTF-8 invoice and hands immutable numbered lines to a provider. The candidate goes through strict Pydantic validation and financial reconciliation. The evidence checker verifies each cited value and the CLI returns a review status where appropriate.

**Why use decimals?** Invoice amounts require exact arithmetic. Requiring two-place strings at the JSON boundary prevents binary floating-point artifacts and ambiguous precision. The decimal example includes small products that exercise this rule.

**What does coverage measure?** Coverage counts extracted fields whose value appears on the cited line. It gives reviewers a practical way to locate gaps. A phrase or amount may occur in multiple contexts. Evidence can match an incomplete invoice, so payment authorization requires review of the original document and the full line-item list.

**What gets retried?** The model gets a short, sanitized status after an invalid result. Network failure, throttling, and server errors use bounded exponential delay. Client failures stop immediately. Each retry may incur provider cost. The offline provider is deterministic and useful for contract tests.

**What would you measure before deploying?** Assemble a labeled, permitted dataset with varied layouts, currencies, and document quality. Compare per-field exact match, line-item recall, reconcile rate, evidence precision, human review rate, and latency by provider and document size. The included fixtures demonstrate behavior at known inputs.
