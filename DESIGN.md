# Design: the solo-owner money gap

Collective members are self-employed. They connect banks through Ledgerly and open this app to understand their money. The starter can list five transactions. That is not enough to run a one-person business.

This note captures the product gap against five questions a solo owner actually asks, then lays out the take-home plan. Implementation has not started.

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

## What the starter and Ledgerly can answer today

The UI at `web/src/App.tsx` fetches `GET /api/transactions` and prints date, merchant, signed amount, and category. There is no filter, no month summary, no recategorize, no account, no status, and no tax view.

The API in `api/config/views.py` proxies the first vendor page and drops `next_cursor`. There is no `GET /api/summary`. There are no Django models.

Ledgerly (`CONTRACT.md`) gives a transaction feed and lets us change `category` and `description` only. It does not give:

- account names, types, or balances
- a tax or deductibility field
- a business-purpose field
- a recurring-series id
- a link from a refund to the original charge
- a pending → posted lifecycle event (a pending row later posts with the same `id` and an updated `updated_at`)

So every one of the five questions is a product layer on top of the feed. Some facts we can derive. Some we must ask the member. Some we cannot know and must say so.

## Seed walkthrough (October 2026)

Five rows in `vendor/seed.json`:

| Id | Account | Date | Amount | Status | Category | What a naive list shows | What the member still cannot tell |
|---|---|---|---|---|---|---|---|
| `txn_000001` | `acc_checking` | 2026-10-28 | −$45.99 | posted | meals | Blue Bottle, meals | Was this a client meal (generally 50% deductible) or personal coffee? |
| `txn_000002` | `acc_checking` | 2026-10-25 | +$8,500.00 | posted | income | Acme invoice | This is income, not a deduction. How much should be reserved for tax? |
| `txn_000003` | `acc_card` | 2026-10-21 | −$24.00 | posted | software | Figma monthly seat | Likely deductible if it is a business tool. Likely repeats. |
| `txn_000004` | `acc_card` | 2026-10-14 | −$312.75 | **pending** | **null** | Delta, uncategorized | Unsettled. Travel vs personal unknown. Amount may still change. |
| `txn_000005` | `acc_card` | 2026-10-14 | +$24.00 | posted | software | Figma refund | This is not income. It should net against the duplicate seat on the card. |

A required monthly summary that treats every debit as spend and every credit as income would report roughly **$382.74 spend** and **$8,524.00 income**. That answers the letter of `GET /api/summary` and still fails the member:

- true posted spend after the Figma refund is closer to **$45.99** on checking plus **$0** net software on the card, with **$312.75** still pending
- income is **$8,500.00**, not $8,524.00
- deductible amount is unknown until meals purpose, software business use, and the Delta trip are settled
- checking and card moved differently; the list never says which

That mismatch is the gap.

### Question-by-question gap

**1. What is safe to spend?**  
Unanswered. No balances, no pending holdout, no tax reserve, no repeating-bill reserve. A cash-flow leftover can be shown. A bank-balance leftover cannot. The UI must say which one it is.

**2. What is deductible?**  
Unanswered. Category is a hint, not a tax determination. Income is not deductible. A same-year software refund reduces the software expense. Meals are generally 50% when they qualify. Uncategorized and pending rows stay out of a deductible total. Ledgerly cannot store a deductible flag, so any member judgment has to live in our database.

**3. What is still unsettled?**  
Unanswered. The starter does not show `status`. It does not filter uncategorized. It does not give the member a queue of rows that block the summary. Seed has one pending uncategorized airfare, which is enough to make October's spend and deductions provisional.

**4. Which account moved?**  
Unanswered. `account_id` is on every Ledgerly row and absent from the starter UI. There is no account filter, no per-account total, and no human label for `acc_checking` vs `acc_card`.

**5. What repeats?**  
Unanswered. Figma "Monthly seat" is the only obvious series in the seed, plus a duplicate that was refunded. There is no merchant grouping, no cadence, and no "this will likely hit again" signal.

## Mapping to the take-home requirements

| Requirement | Closes which gap | Still open after a minimal build |
|---|---|---|
| Transactions page, filter by category and date | Partial (3) and (4) if we also show status and account | Deductible, repeats, safe to spend |
| Monthly summary: spend, income, spend by category | Partial (1) as a cash-flow view | Refunds vs income, pending, tax, repeats |
| Recategorize, saved to Ledgerly | Unblocks (2) and (3) | Business purpose, meal 50%, refunds |
| Your idea | Should pick the member problem the required three leave open | — |

Required work should be built so it serves the five questions, not as three disconnected screens. Recategorize is the write path that makes (2) and (3) movable. Summary is the first draft of (1), and it has to treat refunds and pending honestly or the number will train the member to distrust the app.

## Recommended idea for #4

Build **deductible this month**, gated by **unsettled** and **account**.

Why this idea:

- It matches the interest in (2).
- It forces (3) and (4) into the product: a deduction total that includes pending Delta or ignores the Figma refund is worse than no total.
- It is the piece a generic bank feed never answers for a self-employed member.
- It feeds (1) later: tax reserve is income minus a conservative deductible estimate.

In 1–2 hours, the idea should stay small:

- Show each debit as `unknown` / `likely deductible` / `not deductible` / `partial` (meals).
- Keep pending and uncategorized rows in an unsettled queue; they do not enter the deductible total.
- Net same-account refunds against the matching expense category.
- Let the member confirm or override. Persist that judgment locally. Category still saves to Ledgerly.
- Label the result as a planning estimate, not tax advice.

Safe to spend can be a later composition: posted income − posted spend − pending − tax reserve − known repeats. Without balances, call it **safe to spend from this month's activity**, not **cash you can withdraw**.

## Data we will need

Ledgerly stays the source of truth for the feed and for `category` / `description`.

Our Postgres database should hold what Ledgerly cannot:

- a local transaction cache, synced from the vendor, so filters, summary, and idea queries are not a live full-scan of a third party on every click
- account labels (`acc_checking` → Checking, `acc_card` → Card)
- member tax judgment per transaction: business purpose, deductible treatment, confirmed vs suggested
- optional match from a refund credit to the original debit

Schema lands before API and UI. Recategorize writes through to Ledgerly, then updates the cache.

Suggested treatment rules for the seed, used as defaults the member can override:

| Signal | Default treatment |
|---|---|
| `category = income` and credit | Income. Not deductible. |
| credit whose description or merchant matches a prior debit | Refund. Reduces that category. Not income. |
| `software` debit, posted | Likely deductible if the member confirms business use. |
| `meals` debit, posted | Partial. Suggest 50% only after business purpose is confirmed. |
| `null` category or `pending` | Unsettled. Exclude from deductible and from "settled spend." |
| same merchant + similar amount across months | Repeat candidate. |

These defaults are product heuristics for the take-home. They are not a tax engine.

## Plan and PR stack

Keep the shipped stack: Django, React, Postgres, `docker compose up --build`. Do not edit `vendor/`.

Each PR should be reviewable on its own. Schema first, then read APIs, then write path, then UI, then the idea.

### PR 1 — this document

Capture the gap and the plan. No product code.

### PR 2 — local schema and vendor sync

**Before:** no models, empty `ledger` database, API reads Ledgerly on each request.

```python
# api/config/views.py
def transactions(request):
    page = _vendor_get("/v1/transactions?limit=50")
    return Response({"results": page["data"]})
```

**After:** Django models for cached transactions, accounts, and member judgments. A sync that pages through Ledgerly (`limit` + `cursor`) and upserts by `id` / `updated_at`.

```python
# intended shape, not yet written
class Transaction(models.Model):
    vendor_id = models.CharField(max_length=64, unique=True)
    account_id = models.CharField(max_length=64)
    posted_on = models.DateField()
    amount_cents = models.IntegerField()
    direction = models.CharField(max_length=8)
    merchant = models.CharField(max_length=255)
    category = models.CharField(max_length=64, null=True)
    description = models.TextField()
    status = models.CharField(max_length=16)
    vendor_updated_at = models.DateTimeField()

class MemberJudgment(models.Model):
    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE)
    business_purpose = models.CharField(max_length=32)  # unknown / business / personal
    deductible_treatment = models.CharField(max_length=32)  # unknown / full / partial / none
```

### PR 3 — `GET /api/transactions` and `GET /api/summary`

**Before:** first page only; no summary route.

**After:** filter by category, date range, account, and status. Summary for `month=YYYY-MM` returns spend, income, and spend by category, with refunds kept out of income and pending called out separately so the required fields stay honest.

```http
GET /api/transactions?category=software&from=2026-10-01&to=2026-10-31&account_id=acc_card
GET /api/summary?month=2026-10
```

### PR 4 — recategorize

**Before:** category is display-only.

**After:** member changes category in the app; API `PUT`s Ledgerly; cache updates; list and summary reflect the new category.

```http
PUT /v1/transactions/txn_000004
{"category": "travel"}
```

### PR 5 — transactions UI, summary UI, recategorize UI

**Before:**

```tsx
<li key={t.id}>
  {t.posted_on} · {t.merchant} · {t.direction === "debit" ? "-" : "+"}$
  {(t.amount_cents / 100).toFixed(2)} · {t.category ?? "uncategorized"}
</li>
```

**After:** a member can filter, see which account moved, see pending vs posted, pick a month, and recategorize without leaving the page.

### PR 6 — idea: deductible, gated by unsettled and account

Unsettled queue (pending + uncategorized + unconfirmed purpose). Deductible total for the month that excludes unsettled rows and nets refunds. Member confirm/override stored in `MemberJudgment`.

### PR 7 — `NOTES.md`

What shipped, why this idea, where AI helped or was wrong, what another day would add: safe-to-spend composition, repeat detection, and a balance import if a vendor ever provides one.

Submit the stack with Graphite (`gt sync` before the first PR, `gt submit --stack`, then update PR descriptions).

## Out of scope for the first build

- Live bank balances (Ledgerly has none)
- Full IRS rules, entity type (LLC vs S corp), accountable plans
- Multi-member auth
- Editing `vendor/`
- Treating every credit as income

## Open decisions

1. Idea #4 as **deductible this month** (recommended), or jump straight to a **safe to spend** home that only partially solves (2)–(5).
2. Whether October summary spend includes pending. Recommendation: show posted spend as the headline, pending as unsettled.
3. Whether meal 50% is applied automatically after the member marks a meal as business. Recommendation: yes, labeled as an estimate.

Until those are confirmed, PR 1 is the gap and the plan. Product code waits.
