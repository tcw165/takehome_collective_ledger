# Design: the solo-owner money gap

Collective members are self-employed. They connect banks through Ledgerly and open this app to understand their money. The starter can list five transactions. That is not enough to run a one-person business.

This note captures the product gap against five questions a solo owner actually asks. The shipped extra idea is safe to spend: one number for a chosen month, with pending charges, repeats, refunds, and missing balances called out.

## Who this is for

A solo entrepreneur mixes business and personal cash, often across a checking account and a card. They need to know what they can spend without creating a tax or cash surprise, which costs they can defend as business, what is still in flux, which account moved, and which charges will hit again.

The take-home in `PROMPT.md` asks for a usable transactions page, a monthly summary, recategorize, and one extra idea. Those required pieces are the floor. The five questions below are the gap between that floor and a product a member can use without explanation.

## The five questions

| # | Question | Why a solo owner asks it |
|---|---|---|
| 1 | What is safe to spend? | Cash in the account is not spendable cash. Pending charges, tax on income, unsettled items, and repeating bills all sit on top of the balance. |
| 2 | What is deductible? | Business cost lowers taxable income. Personal cost does not. Meals, travel, software, refunds, and income each follow different rules. Getting this wrong changes both tax and "safe to spend." |
| 3 | What is still unsettled? | Pending rows can change amount or disappear. Uncategorized rows cannot be trusted in a summary. Unknown business purpose blocks a deduction. |
| 4 | Which account moved? | Checking and card are different cash stories. A card charge is not the same as cash leaving checking. A refund lands on the account that was charged. |
| 5 | What repeats? | A monthly seat, rent, or software plan is committed future spend. A one-off client coffee is not. Repeats also make deductibility easier to confirm once the first charge is classified. |

## How the questions nest

**(1) is the super-space of (2) through (5).**

Safe to spend is the decision. Deductible, unsettled, account movement, and repeats are the inputs that make that decision honest.

A naive "safe to spend" for October from the seed would be: income minus spend. That number is wrong for this member, because:

- the Figma credit is a refund, not income
- the Delta charge is pending and uncategorized
- meals are not 100% deductible even when they are business
- a $24 Figma seat is likely to repeat
- Ledgerly never returns account balances, so we cannot see cash on hand

So (1) cannot be answered by a monthly spend/income total. It needs the other four questions to be at least partially solved, plus an explicit caveat about missing balances.

**(2) is the most interesting question, and it depends on (3) and (4).**

Deductibility is a judgment about a settled, identified business cost:

- If the row is still **unsettled** — pending, uncategorized, or missing a business-purpose call — we should not treat it as deductible. Seed example: Delta `txn_000004` is `pending`, `category: null`, description "AUS to SFO". Airfare can be deductible travel or a personal trip. Until the member settles category, status, and purpose, (2) is unknown.
- If we do not know **which account moved**, we cannot tell a business-card charge from a mixed checking debit, and we cannot net a refund against the original expense on the same account. Seed example: Figma charge `txn_000003` and refund `txn_000005` both sit on `acc_card`. The refund reduces software cost; it is not income. That netting is an account-level fact.

(5) supports (2) as well: once "Figma monthly seat" is confirmed as a business software cost, later repeats can inherit that treatment until the member says otherwise. Repeats are useful, and they are not a prerequisite in the same way (3) and (4) are.

Dependency sketch:

```
(3) unsettled  ─┐
                ├─► (2) deductible  ─┐
(4) account    ─┘                    │
                                     ├─► (1) safe to spend
(5) repeats    ──────────────────────┘
```

(5) also feeds (1) directly: repeating bills reduce safe-to-spend even when they are fully deductible.
