import type { JSX } from "preact";
import { useState } from "preact/hooks";
import type { TabProps } from "../AdminApp";
import { api, useResource } from "../api";
import { useFeedback } from "../components/feedback";
import { EmptyState, Icon, Loader, LoadError, Modal, PageTitle, Pager, Pill, SelectField } from "../components/ui";
import { day, moment } from "../format";
import { useDebounced } from "../router";
import type { Paged, QuoteRequest, RequestStatus } from "../types";
import { ContactActions, Note, SearchBox, StatusFilter } from "./Messages";

const STATUS: Record<RequestStatus, string> = { new: "New", contacted: "Contacted", quoted: "Quoted", closed: "Closed" };

export default function Requests({ route }: TabProps): JSX.Element {
  const [q, setQ] = useState("");
  const [status, setStatus] = useState(route.query.get("status") ?? "");
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState<QuoteRequest | null>(null);
  const search = useDebounced(q);
  const { data, error, reload } = useResource<Paged<QuoteRequest>>(`/quote-requests?q=${encodeURIComponent(search)}&status=${status}&page=${page}`);
  const { fail, ask, notify } = useFeedback();

  const save = async (request: QuoteRequest, change: Partial<Pick<QuoteRequest, "status" | "note">>): Promise<void> => {
    try {
      const saved = await api<QuoteRequest>(`/quote-requests/${request.id}`, { method: "PATCH", body: { status: request.status, note: request.note, ...change } });
      setOpen(saved);
      reload();
    } catch (reason) {
      fail(reason);
    }
  };
  const remove = async (request: QuoteRequest): Promise<void> => {
    if (!(await ask({ title: "Delete this request?", text: `The request from ${request.fullname} will be gone for good.`, action: "Delete", danger: true }))) return;
    try {
      await api(`/quote-requests/${request.id}`, { method: "DELETE" });
      setOpen(null);
      notify("Request deleted");
      reload();
    } catch (reason) {
      fail(reason);
    }
  };

  return (
    <>
      <PageTitle title="Quote requests" />
      <div class="toolbar">
        <SearchBox value={q} onValue={(v) => { setQ(v); setPage(1); }} label="Search requests" />
        <StatusFilter value={status} options={STATUS} onValue={(v) => { setStatus(v); setPage(1); }} />
      </div>
      {error ? <LoadError message={error} retry={reload} /> : !data ? <Loader /> : !data.items.length ? (
        <EmptyState title={q || status ? "Nothing matches" : "No quote requests yet"}><p>Requests from the website arrive here.</p></EmptyState>
      ) : (
        <>
          <ul class="list">{data.items.map((r) => (
            <li key={r.id} class={r.status === "new" ? "unread" : ""}>
              <button type="button" class="list-main" onClick={() => setOpen(r)}>
                <strong>{r.fullname}</strong><span class="clip">{r.service} in {r.state}{r.details && `: ${r.details}`}</span><small>{r.contact}</small>
              </button>
              <span class="end"><Pill tone={r.status}>{STATUS[r.status]}</Pill><small>{moment(r.created_at)}</small></span>
            </li>
          ))}</ul>
          <Pager page={data.page} size={data.size} total={data.total} onPage={setPage} />
        </>
      )}
      {open && (
        <Modal title={`Request from ${open.fullname}`} onClose={() => setOpen(null)}>
          <dl class="facts">
            <div><dt>Service</dt><dd>{open.service}</dd></div>
            <div><dt>State</dt><dd>{open.state}</dd></div>
            {open.date && <div><dt>Preferred date</dt><dd>{day(open.date)}</dd></div>}
            {open.extras.length > 0 && <div><dt>Also asked for</dt><dd>{open.extras.join(", ")}</dd></div>}
            <div><dt>Sent</dt><dd>{moment(open.created_at)}</dd></div>
          </dl>
          {open.details && <p class="quote">{open.details}</p>}
          <ContactActions contact={open.contact} />
          <SelectField label="Progress" value={open.status} options={Object.entries(STATUS)} onValue={(v) => void save(open, { status: v as RequestStatus })} />
          <Note value={open.note} onSave={(note) => save(open, { note })} />
          <footer>
            <button type="button" class="btn danger-text" onClick={() => void remove(open)}><Icon name="trash-2" />Delete</button>
            {open.quotation_id && <a class="btn" href={`#/quotations/${open.quotation_id}`}>Open {open.quotation_number}</a>}
            <a class="btn primary" href={`#/quotations/new?request=${open.id}`}><Icon name="file-text" />Prepare quotation</a>
          </footer>
        </Modal>
      )}
    </>
  );
}
