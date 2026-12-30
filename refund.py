"""Chai Corner Café — customer refund decision tool.

Implements the rules in ``Cafe refund SOP.pdf``. Run with ``python refund.py``;
pass all flags to run without interactive prompts, or ``python refund.py --help``.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import sys
from typing import Callable, TypeVar

REFUND_WINDOW_DAYS = 7
MANAGER_APPROVAL_THRESHOLD = Decimal("500")
PAYMENT_METHODS = ("cash", "UPI")

T = TypeVar("T")


class InputError(ValueError):
    """Raised when supplied data is invalid, rather than SOP-ineligible."""


@dataclass(frozen=True)
class RefundRequest:
    purchase_date: date
    request_date: date
    bill_shown: bool
    is_opened: bool
    amount: Decimal
    payment_method: str

    @property
    def days_elapsed(self) -> int:
        return (self.request_date - self.purchase_date).days


@dataclass(frozen=True)
class Decision:
    outcome: str  # "Reject", "Ask manager", or "Approve"
    reasons: tuple[str, ...]


def format_money(amount: Decimal) -> str:
    return f"₹{amount:f}"


def decide_refund(request: RefundRequest) -> Decision:
    """Apply the SOP rules in order: eligibility first, then approval threshold."""
    failures: list[str] = []

    if request.days_elapsed > REFUND_WINDOW_DAYS:
        failures.append(
            f"Purchased {request.days_elapsed} days ago; "
            f"refunds are allowed only within {REFUND_WINDOW_DAYS} days of purchase"
        )
    if not request.bill_shown:
        failures.append("The customer must show the bill")
    if request.is_opened:
        failures.append("Opened food or drink gets no refund")

    if failures:
        return Decision("Reject", tuple(failures))

    if request.amount > MANAGER_APPROVAL_THRESHOLD:
        return Decision(
            "Ask manager",
            (
                f"Refund of {format_money(request.amount)} is above "
                f"{format_money(MANAGER_APPROVAL_THRESHOLD)} and needs manager approval",
            ),
        )

    return Decision(
        "Approve",
        (f"Refund of {format_money(request.amount)} meets all SOP rules",),
    )


def parse_date(text: str) -> date:
    raw = text.strip()
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise InputError("expected a date in YYYY-MM-DD format") from exc


def parse_yes_no(text: str) -> bool:
    raw = text.strip().lower()
    if raw in ("y", "yes"):
        return True
    if raw in ("n", "no"):
        return False
    raise InputError("answer y/yes or n/no")


def parse_amount(text: str) -> Decimal:
    raw = text.strip().lstrip("₹").replace(",", "").strip()
    try:
        amount = Decimal(raw)
    except InvalidOperation as exc:
        raise InputError("expected a numeric amount in rupees") from exc
    if not amount.is_finite() or amount <= 0:
        raise InputError("amount must be a positive finite number")
    return amount


def parse_method(text: str) -> str:
    raw = text.strip().lower()
    if raw == "cash":
        return "cash"
    if raw == "upi":
        return "UPI"
    raise InputError("choose cash or UPI")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Decide a Chai Corner Café refund according to Cafe refund SOP.pdf."
    )
    parser.add_argument(
        "--purchase-date",
        type=parse_date,
        default=None,
        help="Purchase date (YYYY-MM-DD); prompted if omitted",
    )
    parser.add_argument(
        "--request-date",
        type=parse_date,
        default=None,
        help="Refund request date (YYYY-MM-DD; defaults to today)",
    )
    parser.add_argument(
        "--bill",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Whether the customer showed the bill (--bill / --no-bill)",
    )
    parser.add_argument(
        "--opened",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Whether the food or drink was opened (--opened / --no-opened)",
    )
    parser.add_argument(
        "--amount",
        type=parse_amount,
        default=None,
        help="Refund amount in rupees, e.g. 500 or 500.50; prompted if omitted",
    )
    parser.add_argument(
        "--method",
        type=parse_method,
        choices=PAYMENT_METHODS,
        default=None,
        help="Original payment method (cash or UPI); prompted if omitted",
    )
    return parser


def prompt_until_valid(prompt: str, parser: Callable[[str], T]) -> T:
    while True:
        try:
            raw = input(prompt)
        except EOFError:
            print()
            raise SystemExit(2) from None
        except KeyboardInterrupt:
            print()
            raise SystemExit(130) from None
        try:
            return parser(raw)
        except InputError as exc:
            print(f"Invalid input: {exc}", file=sys.stderr)


def resolve(value: T | None, prompt: str, parser: Callable[[str], T]) -> T:
    return value if value is not None else prompt_until_valid(prompt, parser)


def print_decision(request: RefundRequest, decision: Decision) -> None:
    print("Chai Corner Café — Refund Decision")
    checks = (
        ("Within 7 days of purchase", request.days_elapsed <= REFUND_WINDOW_DAYS),
        ("Bill shown", request.bill_shown),
        ("Item unopened", not request.is_opened),
    )
    for label, passed in checks:
        print(f"  {label}: {'PASS' if passed else 'FAIL'}")

    print(f"\nDecision: {decision.outcome.upper()}")
    if decision.outcome == "Reject":
        for reason in decision.reasons:
            print(f"  - {reason}")
    else:
        for reason in decision.reasons:
            print(f"  {reason}")
        print(f"  Payout method: {request.payment_method} (same as original payment)")


def configure_utf8_output() -> None:
    """Allow the ₹ symbol to print on Windows consoles."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8")
            except (OSError, ValueError):
                pass


def main(argv: list[str] | None = None) -> int:
    configure_utf8_output()
    args = build_parser().parse_args(argv)

    request_date = args.request_date or date.today()
    purchase_date = resolve(
        args.purchase_date, "Purchase date (YYYY-MM-DD): ", parse_date
    )
    if purchase_date > request_date:
        print(
            "Invalid input: purchase date cannot be after the request date",
            file=sys.stderr,
        )
        return 2

    request = RefundRequest(
        purchase_date=purchase_date,
        request_date=request_date,
        bill_shown=resolve(args.bill, "Was the bill shown? (y/n): ", parse_yes_no),
        is_opened=resolve(
            args.opened, "Has the food or drink been opened? (y/n): ", parse_yes_no
        ),
        amount=resolve(args.amount, "Refund amount (₹): ", parse_amount),
        payment_method=resolve(
            args.method, "Original payment method (cash/UPI): ", parse_method
        ),
    )

    print_decision(request, decide_refund(request))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
