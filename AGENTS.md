# AGENTS.md

Guidelines for work in this directory, derived from `Cafe refund SOP.pdf`.

## Source of truth

`Cafe refund SOP.pdf` — *Chai Corner Café: Standard Operating Procedure: Customer Refunds* (1 page).

- Treat this SOP as authoritative for all refund eligibility and decision logic.
- If code, tests, or documentation conflict with the SOP, follow the SOP and flag the discrepancy.
- Do not invent additional refund policies (e.g., store credit, partial refunds, gift receipts, or manager overrides beyond rule 4).

## Refund rules

1. A refund is allowed only **within 7 days of purchase**.
2. The customer **must show the bill**.
3. **Opened** food or drink gets **no refund** (items must be unopened).
4. Refunds **above ₹500** need **manager approval**.

All amounts are in Indian rupees (₹ / INR).

## Decision logic

Evaluate in this exact order:

| Condition | Outcome |
| --- | --- |
| Any of rules 1–3 fails | **Reject** |
| Rules 1–3 pass and refund amount > ₹500 | **Ask manager** (pending approval; do not auto-approve or reject) |
| Rules 1–3 pass and refund amount ≤ ₹500 | **Approve** |

Note that rule 4 is an escalation, not a rejection: manager approval is required only after the first three rules pass.

## Payment

Refunds are paid back **the same way the customer paid** — cash or UPI. Never substitute another method.

## Implementation and review guidelines

- Keep the check order above so that an ineligible request is always rejected regardless of amount.
- Handle "above ₹500" strictly: exactly ₹500 does not require manager approval.
- Represent money precisely (avoid floating-point rounding errors for rupee amounts).
- Preserve the original payment method on the refund record.
- Where the SOP is silent (e.g., exact 7-day boundary at day 7, partial-item refunds on a bill, or UPI transaction failures), do not assume a policy — ask for clarification or manager direction instead.
