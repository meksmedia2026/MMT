import type { JSX } from "preact";
import { useState } from "preact/hooks";
import type { TabProps } from "../AdminApp";
import { api, useResource } from "../api";
import { useFeedback } from "../components/feedback";
import { AreaField, EmptyState, Icon, Loader, LoadError, Modal, PageTitle, Pager, Pill } from "../components/ui";
import { contactLink, international, moment } from "../format";
import { useDebounced } from "../router";
import type { Message, MessageStatus, Paged } from "../types";

const STATUS: Record<MessageStatus, string> = { new: "New", read: "Read", replied: "Replied" };

export default function Messages({ route }: TabProps): JSX.Element {
  const [q, setQ] = useState("");
  const [status, setStatus] = useState(route.query.get("status") ?? "");
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState<Message | null>(null);
  const search = useDebounced(q);
  const { data, error, reload } = useResource<Paged<Message>>(`/messages?q=${encodeURIComponent(search)}&status=${status}&page=${page}`);
  const { fail, ask, notify } = useFeedback();

  const save = async (message: Message, change: Partial<Pick<Message, "status" | "note">>): Promise<void> => {
    try {
      const saved = await api<Message>(`/messages/${message.id}`, { method: "PATCH", body: { status: message.status, note: message.note, ...change } });
      setOpen((current) => (current?.id === saved.id ? saved : current));
      reload();
    } catch (reason) {
      fail(reason);
    }
  };
  const view = (message: Message): void => {
    setOpen(message);
    if (message.status === "new") void save(message, { status: "read" });
  };
  const remove = async (message: Message): Promise<void> => {
    if (!(await ask({ title: "Delete this message?", text: `The message from ${message.name} will be gone for good.`, action: "Delete", danger: true }))) return;
    try {
      await api(`/messages/${message.id}`, { method: "DELETE" });
      setOpen(null);
      notify("Message deleted");
      reload();
    } catch (reason) {
      fail(reason);
    }
  };

  return (
    <>
      <PageTitle title="Messages" />
      <div class="toolbar">
        <SearchBox value={q} onValue={(v) => { setQ(v); setPage(1); }} label="Search messages" />
        <StatusFilter value={status} options={STATUS} onValue={(v) => { setStatus(v); setPage(1); }} />
      </div>
      {error ? <LoadError message={error} retry={reload} /> : !data ? <Loader /> : !data.items.length ? (
        <EmptyState title={q || status ? "Nothing matches" : "No messages yet"}><p>Messages from the contact page arrive here.</p></EmptyState>
      ) : (
        <>
          <ul class="list">{data.items.map((m) => (
            <li key={m.id} class={m.status === "new" ? "unread" : ""}>
              <button type="button" class="list-main" onClick={() => view(m)}>
                <strong>{m.name}</strong><span class="clip">{m.message}</span><small>{m.contact}, {m.state}</small>
              </button>
              <span class="end"><Pill tone={m.status}>{STATUS[m.status]}</Pill><small>{moment(m.created_at)}</small></span>
            </li>
          ))}</ul>
          <Pager page={data.page} size={data.size} total={data.total} onPage={setPage} />
        </>
      )}
      {open && (
        <Modal title={`Message from ${open.name}`} onClose={() => setOpen(null)}>
          <p class="muted">{open.state}, {moment(open.created_at)}</p>
          <p class="quote">{open.message}</p>
          <ContactActions contact={open.contact} />
          <Note value={open.note} onSave={(note) => save(open, { note })} />
          <footer>
            <button type="button" class="btn danger-text" onClick={() => void remove(open)}><Icon name="trash-2" />Delete</button>
            {open.status !== "replied" && <button type="button" class="btn primary" onClick={() => void save(open, { status: "replied" })}><Icon name="check" />Mark as replied</button>}
          </footer>
        </Modal>
      )}
    </>
  );
}

export function SearchBox({ value, onValue, label }: { value: string; onValue: (v: string) => void; label: string }): JSX.Element {
  return (
    <div class="search">
      <Icon name="search" />
      <input type="search" value={value} aria-label={label} placeholder={label} onInput={(e) => onValue(e.currentTarget.value)} />
      {value && <button type="button" class="icon-btn" aria-label="Clear search" onClick={() => onValue("")}><Icon name="x" /></button>}
    </div>
  );
}

export function StatusFilter({ value, options, onValue }: { value: string; options: Record<string, string>; onValue: (v: string) => void }): JSX.Element {
  return (
    <select class="filter" aria-label="Show" value={value} onChange={(e) => onValue(e.currentTarget.value)}>
      <option value="">All</option>
      {Object.entries(options).map(([key, text]) => <option key={key} value={key}>{text}</option>)}
    </select>
  );
}

export function ContactActions({ contact }: { contact: string }): JSX.Element {
  const email = contact.includes("@");
  return (
    <div class="row">
      <a class="btn" href={contactLink(contact)}><Icon name={email ? "mail" : "phone"} />{contact}</a>
      {!email && <a class="btn" href={`https://wa.me/${international(contact)}`} target="_blank" rel="noopener"><Icon name="brand-whatsapp" />WhatsApp</a>}
    </div>
  );
}

export function Note({ value, onSave }: { value: string; onSave: (note: string) => Promise<void> }): JSX.Element {
  const [note, setNote] = useState(value);
  return (
    <div class="stack tight">
      <AreaField label="Private note" rows={3} value={note} onValue={setNote} hint="Only people with dashboard access see this." />
      {note !== value && <button type="button" class="btn small" onClick={() => void onSave(note)}>Save note</button>}
    </div>
  );
}
