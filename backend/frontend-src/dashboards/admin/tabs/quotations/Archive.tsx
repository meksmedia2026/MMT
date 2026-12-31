import type { JSX } from "preact";
import { useEffect, useState } from "preact/hooks";
import { api, useResource } from "../../api";
import { useFeedback } from "../../components/feedback";
import { EmptyState, Icon, Loader, LoadError, PageTitle, Pager, Pill } from "../../components/ui";
import { DOCUMENTS, MONTHS, STATUSES, count, day } from "../../format";
import { shortNaira } from "../../money";
import { replaceQuery, useDebounced, type Route } from "../../router";
import type { Archive as Folders, Paged, QuotationSummary } from "../../types";
import { SearchBox, StatusFilter } from "../Messages";

export function Archive({ route }: { route: Route }): JSX.Element {
  const [q, setQ] = useState(route.query.get("q") ?? "");
  const settled = useDebounced(q);
  const year = route.query.get("year") ?? "";
  const month = route.query.get("month") ?? "";
  const status = route.query.get("status") ?? "";
  const bin = route.query.get("bin") === "1";
  const page = Number(route.query.get("page") ?? 1);
  const { ask, fail, notify } = useFeedback();

  const show = (change: Record<string, string>): void => {
    const next = new URLSearchParams();
    Object.entries({ q: settled, year, month, status, bin: bin ? "1" : "", page: "", ...change }).forEach(([k, v]) => v && next.set(k, v));
    replaceQuery(`quotations${next.size ? `?${next}` : ""}`);
  };
  useEffect(() => {
    if (settled !== (route.query.get("q") ?? "")) show({ q: settled });
  }, [settled]);

  const query = new URLSearchParams({ q: settled, status, deleted: String(bin), page: String(page) });
  if (year) query.set("year", year);
  if (month) query.set("month", month);
  const folders = useResource<Folders>("/quotations/archive");
  const results = useResource<Paged<QuotationSummary>>(`/quotations?${query}`);
  const place = bin ? "Bin" : month ? `${MONTHS[Number(month) - 1]} ${year}` : year || "All quotations";

  const act = async (quotation: QuotationSummary, restore: boolean): Promise<void> => {
    if (!restore && !(await ask({ title: `Delete ${quotation.number} for good?`, text: "This cannot be undone.", action: "Delete for good", danger: true }))) return;
    try {
      await api(`/quotations/${quotation.id}${restore ? "/restore" : "?forever=true"}`, { method: restore ? "POST" : "DELETE" });
      notify(restore ? `${quotation.number} is back in the archive` : `${quotation.number} deleted`);
      folders.reload();
      results.reload();
    } catch (error) {
      fail(error);
    }
  };

  return (
    <>
      <PageTitle title="Quotations"><a class="btn primary" href="#/quotations/new"><Icon name="plus" />New quotation</a></PageTitle>
      <div class="archive">
        <nav class="folders" aria-label="Archive folders">
          {folders.error ? <LoadError message={folders.error} retry={folders.reload} /> : !folders.data ? <Loader /> : (
            <ul>
              <li><button type="button" aria-current={!year && !bin ? "true" : undefined} onClick={() => show({ year: "", month: "", bin: "" })}><Icon name="archive" /><span>All quotations</span><small>{folders.data.years.reduce((n, y) => n + y.count, 0)}</small></button></li>
              {folders.data.years.map((y) => {
                const open = String(y.year) === year;
                return (
                  <li key={y.year}>
                    <button type="button" aria-expanded={open} aria-current={open && !month ? "true" : undefined} title={shortNaira(y.total)} onClick={() => show({ year: String(y.year), month: "", bin: "" })}><Icon name={open ? "folder-open" : "folder"} /><span>{y.year}</span><small>{y.count}</small></button>
                    {open && <ul>{y.months.map((m) => <li key={m.month}><button type="button" aria-current={String(m.month) === month ? "true" : undefined} title={shortNaira(m.total)} onClick={() => show({ year: String(y.year), month: String(m.month), bin: "" })}><Icon name={String(m.month) === month ? "folder-open" : "folder"} /><span>{MONTHS[m.month - 1]}</span><small>{m.count}</small></button></li>)}</ul>}
                  </li>
                );
              })}
              {(folders.data.deleted > 0 || bin) && <li><button type="button" aria-current={bin ? "true" : undefined} onClick={() => show({ year: "", month: "", bin: "1" })}><Icon name="trash-2" /><span>Bin</span><small>{folders.data.deleted}</small></button></li>}
            </ul>
          )}
        </nav>
        <section class="results" aria-label={place}>
          <div class="toolbar">
            <SearchBox value={q} onValue={setQ} label={`Search ${year || bin ? place : "any word in any quotation"}`} />
            <StatusFilter value={status} options={STATUSES} onValue={(v) => show({ status: v })} />
          </div>
          {results.error ? <LoadError message={results.error} retry={results.reload} /> : !results.data ? <Loader /> : !results.data.items.length ? (
            settled || status || year ? <EmptyState title="Nothing matches"><p>Try fewer letters{(year || status) && ", or look in all quotations"}.</p>{(year || status) && <button type="button" class="btn" onClick={() => show({ year: "", month: "", status: "" })}>Search everything</button>}</EmptyState>
            : <EmptyState title={bin ? "The bin is empty" : "No quotations yet"}>{!bin && <><p>Saved quotations are filed here by year and month. They never appear on the website.</p><a class="btn primary" href="#/quotations/new">Write the first one</a></>}</EmptyState>
          ) : (
            <div aria-busy={results.loading}>
              <p class="muted" aria-live="polite">{place}: {count(results.data.total, "document")}</p>
              <ul class="docs">{results.data.items.map((d) => (
                <li key={d.id}>
                  <a href={`#/quotations/${d.id}`}>
                    <span class="grow"><strong>{d.client_company || d.client_name}</strong><small>{[d.number, DOCUMENTS[d.document_type], d.project_title, day(d.issue_date)].filter(Boolean).join(", ")}</small>
                      {d.matches.map((m, i) => <span class="match" key={i}><b>{m.label}</b> {m.before}<mark>{m.match}</mark>{m.after}</span>)}</span>
                    <span class="end"><strong>{shortNaira(d.totals.total)}</strong><Pill tone={d.status}>{STATUSES[d.status]}</Pill></span>
                  </a>
                  {bin && <span class="row"><button type="button" class="btn small" onClick={() => void act(d, true)}>Restore</button><button type="button" class="btn small danger-text" onClick={() => void act(d, false)}>Delete for good</button></span>}
                </li>
              ))}</ul>
              <Pager page={results.data.page} size={results.data.size} total={results.data.total} onPage={(p) => show({ page: String(p) })} />
            </div>
          )}
        </section>
      </div>
    </>
  );
}
