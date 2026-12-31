import type { JSX } from "preact";
import { useState } from "preact/hooks";
import { api, useResource } from "../api";
import { ImproveWording, Sortable } from "../components/content";
import { useFeedback } from "../components/feedback";
import { AreaField, Busy, EmptyState, Icon, Loader, LoadError, Modal, PageTitle, Pill, SelectField, TextField, Toggle } from "../components/ui";
import type { Faq, Service } from "../types";

export default function Questions(): JSX.Element {
  const { data, error, reload, setData } = useResource<Faq[]>("/faqs");
  const services = useResource<Service[]>("/services").data ?? [];
  const [editing, setEditing] = useState<Faq | "new" | null>(null);
  const { ask, fail, notify } = useFeedback();
  const remove = async (faq: Faq): Promise<void> => {
    if (!(await ask({ title: "Delete this question?", text: faq.question, action: "Delete", danger: true }))) return;
    try {
      await api(`/faqs/${faq.id}`, { method: "DELETE" });
      notify("Question deleted");
      reload();
    } catch (reason) {
      fail(reason);
    }
  };
  return (
    <>
      <PageTitle title="Questions"><button type="button" class="btn primary" onClick={() => setEditing("new")}><Icon name="plus" />Add question</button></PageTitle>
      {error ? <LoadError message={error} retry={reload} /> : !data ? <Loader /> : !data.length ? <EmptyState title="No questions yet"><p>Add the things customers ask before they book.</p></EmptyState> : (
        <Sortable items={data} path="/faqs/order" name={(f) => f.question} onItems={setData}>
          {(f) => (
            <>
              <span class="grow"><strong>{f.question}</strong><small>{f.answer}</small></span>
              {f.service_id && <Pill tone="read">{services.find((s) => s.id === f.service_id)?.title ?? "Service"}</Pill>}
              {!f.published && <Pill tone="draft">Hidden</Pill>}
              <span class="row tight">
                <button type="button" class="icon-btn" aria-label={`Edit ${f.question}`} onClick={() => setEditing(f)}><Icon name="pencil" /></button>
                <button type="button" class="icon-btn" aria-label={`Delete ${f.question}`} onClick={() => void remove(f)}><Icon name="trash-2" /></button>
              </span>
            </>
          )}
        </Sortable>
      )}
      {editing && <Editor faq={editing === "new" ? null : editing} services={services} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />}
    </>
  );
}

function Editor({ faq, services, onClose, onSaved }: { faq: Faq | null; services: Service[]; onClose: () => void; onSaved: () => void }): JSX.Element {
  const [form, setForm] = useState({ question: faq?.question ?? "", answer: faq?.answer ?? "", service_id: faq?.service_id ?? "", published: faq?.published ?? true });
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  const save = async (event: Event): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    try {
      await api(faq ? `/faqs/${faq.id}` : "/faqs", { method: faq ? "PUT" : "POST", body: form });
      notify("Question saved");
      onSaved();
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal title={faq ? "Edit question" : "Add a question"} onClose={onClose}>
      <form class="stack" onSubmit={(e) => void save(e)}>
        <TextField label="Question" value={form.question} onValue={(question) => setForm({ ...form, question })} required maxLength={600} />
        <AreaField label="Answer" rows={6} value={form.answer} onValue={(answer) => setForm({ ...form, answer })} required />
        <ImproveWording text={form.answer} kind="faq" onText={(answer) => setForm({ ...form, answer })} />
        <SelectField label="Where it appears" value={form.service_id} options={[["", "Home, services and questions pages"], ...services.map((s): [string, string] => [s.id, `${s.title} page`])]} onValue={(service_id) => setForm({ ...form, service_id })} />
        <Toggle label="Show on the website" checked={form.published} onChange={(published) => setForm({ ...form, published })} />
        <footer><button type="button" class="btn" onClick={onClose}>Cancel</button><Busy busy={busy} type="submit">Save question</Busy></footer>
      </form>
    </Modal>
  );
}
