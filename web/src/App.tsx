import { useEffect, useMemo, useState } from "react";

type Page = "transactions" | "month" | "inbox" | "safe" | "chat";

type ChatMessage = {
  message_id: string;
  role: "user" | "ai_agent" | "system";
  text: string;
};

type ChatJob = {
  job_id: string;
  status: string;
};

type Transaction = {
  id: string;
  account_id: string;
  posted_on: string;
  merchant: string;
  amount_cents: number;
  direction: "debit" | "credit";
  category: string | null;
  description: string;
  status: "pending" | "posted";
  business_purpose: "unknown" | "business" | "personal";
  refund_of_id: string | null;
  recurring_series_id: string | null;
};

type Summary = {
  month: string;
  income_cents: number;
  spend_cents: number;
  spend_by_category: {
    category: string;
    spend_cents: number;
    deductible_hint_cents: number | null;
  }[];
  unsettled: {
    pending_count: number;
    uncategorized_count: number;
    unknown_purpose_count: number;
  };
};

type AccountMonth = {
  account_id: string;
  kind: string;
  posted_in_cents: number;
  posted_out_cents: number;
  pending_out_cents: number;
};

type RepeatSeries = {
  recurring_series_id: string;
  merchant: string;
  amount_cents: number;
  cadence: string;
};

type SafeToSpend = {
  month: string;
  income_cents: number;
  spend_cents: number;
  pending_out_cents: number;
  repeat_cents: number;
  meals_half_hint_cents: number;
  safe_to_spend_cents: number;
  caveats: string[];
};

const CATEGORIES = ["meals", "income", "software", "travel"];
const DEFAULT_PAGE_SIZE_OPTIONS = [25, 50, 75, 100];
const ERROR_COPY = "oops, something is wrong. plz try again";

function current_browser_month(): string {
  const now = new Date();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  return `${now.getFullYear()}-${month}`;
}

function money(cents: number): string {
  const sign = cents < 0 ? "-" : "";
  return `${sign}$${(Math.abs(cents) / 100).toFixed(2)}`;
}

async function read_json(path: string, init?: RequestInit): Promise<unknown> {
  const response = await fetch(path, init);
  const text = await response.text();
  let body: unknown = null;
  try {
    body = text ? JSON.parse(text) : null;
  } catch {
    throw new Error(`Request failed (${response.status})`);
  }
  if (!response.ok) {
    const error =
      typeof body === "object" && body && "error" in body
        ? String((body as { error: unknown }).error)
        : `Request failed (${response.status})`;
    throw new Error(error);
  }
  return body;
}

export function App() {
  const [page, set_page] = useState<Page>("transactions");
  const [month, set_month] = useState(current_browser_month);
  const [selected_categories, set_selected_categories] = useState<string[]>([]);
  const [category_chips, set_category_chips] = useState<string[]>([]);
  const [page_limit, set_page_limit] = useState("50");
  const [page_size_options, set_page_size_options] = useState<number[]>(
    DEFAULT_PAGE_SIZE_OPTIONS,
  );
  const [posted_from, set_posted_from] = useState("");
  const [posted_to, set_posted_to] = useState("");
  const [account_id, set_account_id] = useState("");
  const [status, set_status] = useState("");
  const [cursor, set_cursor] = useState<string | null>(null);
  const [cursor_stack, set_cursor_stack] = useState<(string | null)[]>([]);
  const [next_cursor, set_next_cursor] = useState<string | null>(null);
  const [rows, set_rows] = useState<Transaction[]>([]);
  const [summary, set_summary] = useState<Summary | null>(null);
  const [accounts, set_accounts] = useState<AccountMonth[]>([]);
  const [repeats, set_repeats] = useState<RepeatSeries[]>([]);
  const [safe, set_safe] = useState<SafeToSpend | null>(null);
  const [inbox_rows, set_inbox_rows] = useState<Transaction[]>([]);
  const [error, set_error] = useState<string | null>(null);
  const [notice, set_notice] = useState<string | null>(null);
  const [loading, set_loading] = useState(false);
  const [month_error, set_month_error] = useState(false);
  const [reload_token, set_reload_token] = useState(0);
  const [chat_stale, set_chat_stale] = useState(false);
  const [conversation_id, set_conversation_id] = useState<string | null>(null);
  const [chat_messages, set_chat_messages] = useState<ChatMessage[]>([]);
  const [chat_text, set_chat_text] = useState("");
  const [chat_busy, set_chat_busy] = useState(false);

  const query = useMemo(() => {
    const params = new URLSearchParams();
    params.set("limit", page_limit);
    if (cursor) params.set("cursor", cursor);
    for (const category of selected_categories) {
      params.append("category", category);
    }
    if (posted_from) params.set("posted_from", posted_from);
    if (posted_to) params.set("posted_to", posted_to);
    if (account_id) params.set("account_id", account_id);
    if (status) params.set("status", status);
    return params.toString();
  }, [
    cursor,
    page_limit,
    selected_categories,
    posted_from,
    posted_to,
    account_id,
    status,
  ]);

  useEffect(() => {
    let cancelled = false;
    set_error(null);
    set_loading(true);
    read_json(`/api/transactions?${query}`)
      .then((body) => {
        if (cancelled) return;
        const page_body = body as {
          transactions: Transaction[];
          next_cursor: string | null;
          categories?: string[];
          page_size_options?: number[];
        };
        set_rows(page_body.transactions);
        set_next_cursor(page_body.next_cursor);
        if (page_body.categories) set_category_chips(page_body.categories);
        if (page_body.page_size_options) {
          set_page_size_options(page_body.page_size_options);
        }
      })
      .catch((caught: unknown) => {
        if (!cancelled) set_error(String(caught));
      })
      .finally(() => {
        if (!cancelled) set_loading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [query, reload_token]);

  useEffect(() => {
    let cancelled = false;
    set_month_error(false);
    Promise.all([
      read_json(`/api/summary?month=${month}`),
      read_json(`/api/accounts?month=${month}`),
      read_json("/api/repeats"),
      read_json(`/api/safe-to-spend?month=${month}`),
      read_json("/api/transactions?limit=100"),
    ])
      .then(([summary_body, accounts_body, repeats_body, safe_body, all_body]) => {
        if (cancelled) return;
        set_summary(summary_body as Summary);
        set_accounts((accounts_body as { accounts: AccountMonth[] }).accounts);
        set_repeats((repeats_body as { repeats: RepeatSeries[] }).repeats);
        set_safe(safe_body as SafeToSpend);
        const all_rows = (all_body as { transactions: Transaction[] }).transactions;
        set_inbox_rows(
          all_rows.filter(
            (row) => row.status === "pending" || row.category === null,
          ),
        );
      })
      .catch(() => {
        if (!cancelled) {
          set_month_error(true);
          set_summary(null);
          set_safe(null);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [month, reload_token]);

  function reset_filters(next: {
    posted_from?: string;
    posted_to?: string;
    account_id?: string;
    status?: string;
    page_limit?: string;
  }) {
    set_cursor(null);
    set_cursor_stack([]);
    if (next.posted_from !== undefined) set_posted_from(next.posted_from);
    if (next.posted_to !== undefined) set_posted_to(next.posted_to);
    if (next.account_id !== undefined) set_account_id(next.account_id);
    if (next.status !== undefined) set_status(next.status);
    if (next.page_limit !== undefined) set_page_limit(next.page_limit);
  }

  function toggle_category(category: string) {
    set_cursor(null);
    set_cursor_stack([]);
    set_selected_categories((current) =>
      current.includes(category)
        ? current.filter((value) => value !== category)
        : [...current, category],
    );
  }

  async function recategorize(
    transaction_id: string,
    next_category: string | null,
  ) {
    set_error(null);
    set_notice(null);
    try {
      await read_json(`/api/transactions/${transaction_id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ category: next_category }),
      });
      set_notice("Category saved to Ledgerly.");
      set_reload_token((value) => value + 1);
      set_chat_stale(true);
      if (conversation_id) {
        try {
          await refresh_chat(conversation_id);
        } catch {
          // Chat refresh is best-effort after a ledger change.
        }
      }
    } catch (caught) {
      set_error(String(caught));
    }
  }

  async function set_purpose(
    transaction_id: string,
    business_purpose: Transaction["business_purpose"],
  ) {
    set_error(null);
    set_notice(null);
    try {
      await read_json(`/api/transactions/${transaction_id}/purpose`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ business_purpose }),
      });
      set_notice("Business purpose saved.");
      set_reload_token((value) => value + 1);
      set_chat_stale(true);
    } catch (caught) {
      set_error(String(caught));
    }
  }

  async function confirm_refund(transaction_id: string, refund_of_id: string) {
    set_error(null);
    set_notice(null);
    try {
      await read_json(`/api/transactions/${transaction_id}/refund-of`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refund_of_id }),
      });
      set_notice("Refund link confirmed.");
      set_reload_token((value) => value + 1);
      set_chat_stale(true);
    } catch (caught) {
      set_error(String(caught));
    }
  }

  useEffect(() => {
    if (page !== "chat" || conversation_id) return;
    let cancelled = false;
    read_json("/agent-api/conversations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: "Money" }),
    })
      .then((body) => {
        if (cancelled) return;
        set_conversation_id((body as { conversation_id: string }).conversation_id);
      })
      .catch((caught: unknown) => {
        if (!cancelled) set_error(String(caught));
      });
    return () => {
      cancelled = true;
    };
  }, [page, conversation_id]);

  async function refresh_chat(next_conversation_id: string) {
    const body = (await read_json(
      `/agent-api/conversations/${next_conversation_id}/messages?limit=50`,
    )) as { messages: ChatMessage[] };
    set_chat_messages(body.messages);
  }

  async function send_chat() {
    if (!conversation_id || !chat_text.trim()) return;
    set_error(null);
    set_notice(null);
    set_chat_busy(true);
    const text = chat_text.trim();
    set_chat_text("");
    try {
      await read_json(`/agent-api/conversations/${conversation_id}/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      for (let attempt = 0; attempt < 40; attempt += 1) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        try {
          const job = (await read_json(
            `/agent-api/conversations/${conversation_id}/job`,
          )) as ChatJob;
          if (job.status === "completed" || job.status === "failed") {
            break;
          }
        } catch {
          // The job row can lag the message write by a moment.
        }
      }
      await refresh_chat(conversation_id);
      set_chat_stale(false);
      set_reload_token((value) => value + 1);
    } catch (caught) {
      set_error(String(caught));
    } finally {
      set_chat_busy(false);
    }
  }

  return (
    <main className="page">
      <style>{css}</style>
      <header className="hero">
        <p className="eyebrow">User money</p>
        <h1>See what you can spend</h1>
        <p>
          Posted income and spend stay separate from pending and uncategorized
          rows. Recategorize writes through to Ledgerly and updates every page.
        </p>
        <div className="toolbar">
          <nav className="tabs">
            {(
              [
                ["transactions", "Transactions"],
                ["month", "Month"],
                ["inbox", "Inbox"],
                ["safe", "Safe to spend"],
                ["chat", "Chat"],
              ] as [Page, string][]
            ).map(([id, label]) => (
              <button
                key={id}
                className={page === id ? "tab active" : "tab"}
                onClick={() => {
                  set_page(id);
                  set_notice(null);
                }}
              >
                {label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      {error ? <p className="banner error">{error}</p> : null}
      {notice ? <p className="banner">{notice}</p> : null}

      {page === "transactions" ? (
        <section>
          <div className="filters">
            <div className="chips">
              <span>Category</span>
              <button
                className={selected_categories.length === 0 ? "chip active" : "chip"}
                onClick={() => {
                  set_cursor(null);
                  set_cursor_stack([]);
                  set_selected_categories([]);
                }}
              >
                All
              </button>
              {category_chips.map((value) => (
                <button
                  key={value}
                  className={
                    selected_categories.includes(value) ? "chip active" : "chip"
                  }
                  onClick={() => toggle_category(value)}
                >
                  {value}
                </button>
              ))}
            </div>
            <label>
              From
              <input
                type="date"
                value={posted_from}
                onChange={(event) =>
                  reset_filters({ posted_from: event.target.value })
                }
              />
            </label>
            <label>
              To
              <input
                type="date"
                value={posted_to}
                onChange={(event) => reset_filters({ posted_to: event.target.value })}
              />
            </label>
            <label>
              Account
              <select
                value={account_id}
                onChange={(event) =>
                  reset_filters({ account_id: event.target.value })
                }
              >
                <option value="">All</option>
                <option value="acc_checking">checking</option>
                <option value="acc_card">card</option>
              </select>
            </label>
            <label>
              Status
              <select
                value={status}
                onChange={(event) => reset_filters({ status: event.target.value })}
              >
                <option value="">All</option>
                <option value="posted">posted</option>
                <option value="pending">pending</option>
              </select>
            </label>
            <label>
              Page size
              <select
                value={page_limit}
                onChange={(event) =>
                  reset_filters({ page_limit: event.target.value })
                }
              >
                {page_size_options.map((value) => (
                  <option key={value} value={String(value)}>
                    {value}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {loading ? <p>Loading transactions…</p> : null}
          {!loading && !error && rows.length === 0 ? (
            <p className="empty">No transactions match these filters.</p>
          ) : (
            <ul className="list">
              {rows.map((row) => (
                <TransactionCard
                  key={row.id}
                  row={row}
                  on_category={recategorize}
                  on_purpose={set_purpose}
                  on_refund={confirm_refund}
                />
              ))}
            </ul>
          )}
          <div className="pager">
            <button
              disabled={cursor_stack.length === 0}
              onClick={() => {
                const previous = cursor_stack[cursor_stack.length - 1] ?? null;
                set_cursor_stack((stack) => stack.slice(0, -1));
                set_cursor(previous);
              }}
            >
              Previous page
            </button>
            <button
              disabled={!next_cursor}
              onClick={() => {
                set_cursor_stack((stack) => [...stack, cursor]);
                set_cursor(next_cursor);
              }}
            >
              Next page
            </button>
          </div>
        </section>
      ) : null}

      {page === "month" ? (
        month_error ? (
          <section className="card">
            <p>{ERROR_COPY}</p>
            <button onClick={() => set_reload_token((value) => value + 1)}>
              Try again
            </button>
          </section>
        ) : (
        <section className="grid">
          <article className="card">
            <h2>Month totals</h2>
            <label>
              Month
              <input
                type="month"
                value={month}
                onChange={(event) => set_month(event.target.value)}
              />
            </label>
            {summary ? (
              <>
                <p>Income {money(summary.income_cents)}</p>
                <p>Spend {money(summary.spend_cents)}</p>
                <p>
                  Pending rows stay out of trusted totals until they post.
                </p>
                <p>
                  Unsettled: {summary.unsettled.pending_count} pending,{" "}
                  {summary.unsettled.uncategorized_count} uncategorized,{" "}
                  {summary.unsettled.unknown_purpose_count} unknown purpose
                </p>
              </>
            ) : (
              <p>Loading month…</p>
            )}
          </article>
          <article className="card">
            <h2>Spend by category</h2>
            <p>Refunds net against the original category. They are not income.</p>
            <ul>
              {(summary?.spend_by_category ?? []).map((row) => (
                <li key={row.category}>
                  {row.category}: {money(row.spend_cents)}
                  {row.deductible_hint_cents !== null
                    ? ` · 50% hint ${money(row.deductible_hint_cents)}`
                    : ""}
                </li>
              ))}
            </ul>
          </article>
          <article className="card">
            <h2>Accounts</h2>
            <ul>
              {accounts.map((row) => (
                <li key={row.account_id}>
                  {row.kind} {row.account_id}: in {money(row.posted_in_cents)}, out{" "}
                  {money(row.posted_out_cents)}, pending {money(row.pending_out_cents)}
                </li>
              ))}
            </ul>
          </article>
        </section>
        )
      ) : null}

      {page === "inbox" ? (
        <section>
          <h2>Unsettled</h2>
          <p>
            Pending and uncategorized rows stay out of trusted totals until you
            settle them. Purpose affects the meals deductible hint.
          </p>
          {inbox_rows.length === 0 ? (
            <p className="empty">Nothing unsettled.</p>
          ) : (
            <ul className="list">
              {inbox_rows.map((row) => (
                <TransactionCard
                  key={row.id}
                  row={row}
                  on_category={recategorize}
                  on_purpose={set_purpose}
                  on_refund={confirm_refund}
                />
              ))}
            </ul>
          )}
        </section>
      ) : null}

      {page === "safe" ? (
        month_error ? (
          <section className="card">
            <p>{ERROR_COPY}</p>
            <button onClick={() => set_reload_token((value) => value + 1)}>
              Try again
            </button>
          </section>
        ) : (
        <section className="grid">
          <article className="card">
            <h2>Safe to spend</h2>
            <label>
              Month
              <input
                type="month"
                value={month}
                onChange={(event) => set_month(event.target.value)}
              />
            </label>
            {safe ? (
              <>
                <p className="big">{money(safe.safe_to_spend_cents)}</p>
                <p>Income {money(safe.income_cents)}</p>
                <p>Spend {money(safe.spend_cents)}</p>
                <p>Pending {money(safe.pending_out_cents)}</p>
                <p>Repeats {money(safe.repeat_cents)}</p>
                <p>Meals 50% hint {money(safe.meals_half_hint_cents)}</p>
              </>
            ) : (
              <p>Loading safe to spend…</p>
            )}
          </article>
          <article className="card">
            <h2>Caveats</h2>
            <ul>
              {(safe?.caveats ?? []).map((caveat) => (
                <li key={caveat}>{caveat}</li>
              ))}
            </ul>
            <h3>Repeats</h3>
            {repeats.length === 0 ? (
              <p className="empty">No repeating charges detected.</p>
            ) : (
              <ul>
                {repeats.map((row) => (
                  <li key={row.recurring_series_id}>
                    {row.merchant} {money(row.amount_cents)} {row.cadence}
                  </li>
                ))}
              </ul>
            )}
          </article>
        </section>
        )
      ) : null}

      {page === "chat" ? (
        <section className="card">
          <h2>Ask about your money</h2>
          <p>
            Ask what is safe to spend, what is unsettled, or recategorize a row
            such as <code>Recategorize txn_000004 as travel</code>.
          </p>
          {chat_stale ? (
            <p className="banner">Ledger updated. Ask again for a fresh answer.</p>
          ) : null}
          {chat_messages.length === 0 ? (
            <p className="empty">No messages yet. Ask for the October summary.</p>
          ) : (
            <ul className="list">
              {chat_messages.map((message) => (
                <li key={message.message_id} className="txn">
                  <div>
                    <strong>{message.role === "user" ? "You" : "Money guide"}</strong>
                    <p className="chat-text">{message.text}</p>
                  </div>
                </li>
              ))}
            </ul>
          )}
          <form
            className="chat-form"
            onSubmit={(event) => {
              event.preventDefault();
              void send_chat();
            }}
          >
            <label>
              Message
              <input
                value={chat_text}
                onChange={(event) => set_chat_text(event.target.value)}
                placeholder="What is my October summary?"
              />
            </label>
            <button type="submit" disabled={chat_busy || !conversation_id}>
              {chat_busy ? "Waiting…" : "Send"}
            </button>
          </form>
        </section>
      ) : null}
    </main>
  );
}

function TransactionCard(props: {
  row: Transaction;
  on_category: (transaction_id: string, category: string | null) => void;
  on_purpose: (
    transaction_id: string,
    purpose: Transaction["business_purpose"],
  ) => void;
  on_refund: (transaction_id: string, refund_of_id: string) => void;
}) {
  const { row } = props;
  return (
    <li className="txn">
      <div>
        <strong>{row.merchant}</strong>
        <p>
          {row.posted_on} · {row.account_id} · {row.description}
        </p>
        <p>
          {row.direction === "debit" ? "-" : "+"}
          {money(row.amount_cents)} · {row.category ?? "uncategorized"}
        </p>
        <p className="badges">
          {row.status === "pending" ? <span>Pending</span> : null}
          {row.category === null ? <span>Uncategorized</span> : null}
          {row.business_purpose === "unknown" ? <span>Purpose unknown</span> : null}
          {row.refund_of_id ? <span>Refund of {row.refund_of_id}</span> : null}
          {row.recurring_series_id ? <span>Repeat</span> : null}
        </p>
        {row.refund_of_id ? (
          <button
            onClick={() => props.on_refund(row.id, row.refund_of_id as string)}
          >
            Confirm refund link
          </button>
        ) : null}
      </div>
      <div className="actions">
        <label>
          Category
          <select
            value={row.category ?? ""}
            onChange={(event) =>
              props.on_category(
                row.id,
                event.target.value === "" ? null : event.target.value,
              )
            }
          >
            <option value="">uncategorized</option>
            {CATEGORIES.map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </label>
        <label>
          Purpose
          <select
            value={row.business_purpose}
            onChange={(event) =>
              props.on_purpose(
                row.id,
                event.target.value as Transaction["business_purpose"],
              )
            }
          >
            <option value="unknown">unknown</option>
            <option value="business">business</option>
            <option value="personal">personal</option>
          </select>
        </label>
      </div>
    </li>
  );
}

const css = `
  :root { color: #1b1b1b; background: #f4f1ea; }
  body { margin: 0; }
  .page { font-family: Georgia, serif; max-width: 960px; margin: 0 auto; padding: 24px; }
  .hero h1 { margin: 0 0 8px; }
  .eyebrow { text-transform: uppercase; letter-spacing: 0.08em; font-size: 12px; }
  .toolbar { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px; margin-top: 16px; }
  .tabs { display: flex; flex-wrap: wrap; gap: 8px; }
  .tab, button { border: 1px solid #1b1b1b; background: white; padding: 8px 12px; cursor: pointer; }
  .tab.active { background: #1b1b1b; color: white; }
  button:disabled { opacity: 0.45; cursor: default; }
  .filters, .actions { display: flex; flex-wrap: wrap; gap: 12px; margin: 16px 0; }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .chip { border-radius: 999px; }
  .chip.active { background: #1b1b1b; color: white; }
  label { display: flex; flex-direction: column; gap: 4px; font-size: 14px; }
  .list { list-style: none; padding: 0; display: grid; gap: 12px; }
  .txn, .card { background: white; border: 1px solid #d7d0c4; padding: 16px; }
  .txn { display: flex; justify-content: space-between; gap: 16px; }
  .badges span { display: inline-block; margin-right: 8px; background: #efe7d6; padding: 2px 8px; }
  .grid { display: grid; gap: 16px; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
  .banner { background: #efe7d6; padding: 8px 12px; }
  .banner.error { background: #f3d0c8; }
  .empty { font-style: italic; }
  .big { font-size: 32px; margin: 8px 0; }
  .pager { display: flex; gap: 8px; }
  .chat-form { display: flex; flex-wrap: wrap; gap: 12px; align-items: end; margin-top: 16px; }
  .chat-form input { min-width: 280px; padding: 8px; }
  .chat-text { white-space: pre-wrap; }
  @media (max-width: 640px) {
    .txn { flex-direction: column; }
    .page { padding: 16px; }
  }
`;
