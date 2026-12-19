"""The provider output contract and the independently checked result."""

import re
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

_MONEY = re.compile(r"(?:0|[1-9][0-9]{0,8})\.[0-9]{2}")


def parse_money(value: object) -> Decimal:
    if not isinstance(value, str) or not _MONEY.fullmatch(value):
        raise ValueError("money must be a nonnegative decimal string with two places")
    return Decimal(value)


Money = Annotated[Decimal, BeforeValidator(parse_money)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
EvidenceLine = Annotated[int, Field(ge=1, le=1000)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class LineItem(Contract):
    description: ShortText
    quantity: int = Field(ge=1, le=1000)
    unit_price: Money
    amount: Money

    @model_validator(mode="after")
    def check_line_total(self) -> "LineItem":
        if self.quantity * self.unit_price != self.amount:
            raise ValueError("line amount must equal quantity times unit price")
        return self


class Invoice(Contract):
    invoice_number: ShortText
    supplier: ShortText
    issue_date: date
    currency: Literal["USD", "EUR", "GBP"]
    line_items: list[LineItem] = Field(min_length=1, max_length=100)
    subtotal: Money
    tax: Money
    total: Money

    @model_validator(mode="after")
    def check_totals(self) -> "Invoice":
        if sum(item.amount for item in self.line_items) != self.subtotal:
            raise ValueError("subtotal must equal the sum of line amounts")
        if self.subtotal + self.tax != self.total:
            raise ValueError("total must equal subtotal plus tax")
        return self


class Candidate(Contract):
    invoice: Invoice
    evidence: dict[str, EvidenceLine] = Field(max_length=407)


class FieldEvidence(Contract):
    field: str
    line: int | None
    status: Literal["matched", "missing", "mismatch"]


class Extraction(Contract):
    invoice: Invoice
    evidence: list[FieldEvidence]
    matched_fields: int
    total_fields: int
    evidence_coverage: float
    requires_review: bool
    attempts: int
