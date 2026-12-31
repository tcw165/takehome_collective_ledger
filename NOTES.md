# Notes

## What I built

The app lists a user's transactions, filters them by category chips and date range, shows a chosen month's income, spend, and spend by category, and recategorize writes through to Ledgerly. Category chips come from categories registered in the database, including uncategorized. Page size defaults to 50, and the API offers 25, 50, 75, and 100. A user can clear a category back to uncategorized.

Posted uncategorized spend now counts in month spend under `uncategorized`. Pending rows stay out of trusted totals until they post.

## Idea #4: safe to spend

The problem: a self-employed user cannot treat income minus spend as cash they can use. Pending charges, repeating bills, refunds, and missing account balances all sit on top of that naive number.

Why it matters: spending the posted balance can create a cash or tax surprise before the next invoice lands.

How to tell it worked: for a chosen month, the Safe to spend page shows one number with income, spend, pending, repeats, and caveats. After the October seed sync, income is $8,500.00, trusted spend is $45.99, pending Delta is $312.75, and the Figma seat already posted this month so it is not subtracted again. The user can recategorize, settle Inbox rows, and see the same facts on Month, Inbox, and Chat.

Inbox lists pending or uncategorized rows. Purpose stays on the row because it changes the meals deductible hint, not the trusted spend total.

## Where AI helped, and where it was wrong

AI helped map the Ledgerly contract, keep vendor code untouched, and wire recategorize through to every page. It was wrong when it treated unknown purpose as if it kept posted categorized spend out of trusted totals, and when it subtracted the Figma repeat after that month's software already posted.

## What I would do with another day

Add a tax reserve percent, show cash-on-hand caveats next to account movement, and page Inbox from the API instead of a 100-row client filter.
