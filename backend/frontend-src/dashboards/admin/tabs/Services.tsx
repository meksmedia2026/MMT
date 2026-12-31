import type { JSX } from "preact";
import { useState } from "preact/hooks";
import { ApiError, api, useResource } from "../api";
import { ImageField, ImproveWording, Sortable } from "../components/content";
import { useFeedback } from "../components/feedback";
import { AreaField, Busy, EmptyState, Icon, LinesField, Loader, LoadError, Modal, PageTitle, Pill, TextField, Toggle } from "../components/ui";
import { thumb } from "../format";
import type { Service } from "../types";

const ICONS = ["sun", "solar-panel", "battery-charging", "battery-full", "plug-zap", "zap", "plug", "cable", "gauge", "lightbulb", "cctv", "shield-check", "lock", "camera", "satellite-dish", "tv", "radio-tower", "wifi", "router", "speaker", "wrench", "house", "building-2", "factory", "fan", "thermometer", "droplets", "car"];
const BLANK: Omit<Service, "id" | "slug"> = {
  title: "", category: "", icon: "zap", summary: "", description: "", features: [], cover_url: "", cover_alt: "", published: true, seo_title: "", seo_description: "", keywords: [],
};

export default function Services(): JSX.Element {
  const { data, error, reload, setData } = useResource<Service[]>("/services");
  const [editing, setEditing] = useState<Service | "new" | null>(null);
  const { ask, fail, notify } = useFeedback();
  const remove = async (service: Service): Promise<void> => {
    if (!(await ask({ title: `Delete ${service.title}?`, text: "Its page leaves the website. To take it down for a while, edit it and switch off “Show on the website” instead.", action: "Delete", danger: true }))) return;
    try {
      await api(`/services/${service.id}`, { method: "DELETE" });
      notify("Service deleted");
      reload();
    } catch (reason) {
      fail(reason);
    }
  };
  return (
    <>
      <PageTitle title="Services"><button type="button" class="btn primary" onClick={() => setEditing("new")}><Icon name="plus" />Add service</button></PageTitle>
      <p class="muted intro">Each service gets its own page and appears on the home page, the services page, the menu and the quote form.</p>
      {error ? <LoadError message={error} retry={reload} /> : !data ? <Loader /> : !data.length ? <EmptyState title="No services yet"><p>Add the first one and it appears on the website at once.</p></EmptyState> : (
        <Sortable items={data} path="/services/order" name={(s) => s.title} onItems={setData}>
          {(s) => (
            <>
              {s.cover_url ? <img class="thumb" src={thumb(s.cover_url)} alt="" loading="lazy" /> : <span class="thumb blank"><Icon name={s.icon} /></span>}
              <span class="grow"><strong>{s.title}</strong><small>{s.category}{s.summary && `: ${s.summary}`}</small></span>
              {!s.published && <Pill tone="draft">Hidden</Pill>}
              <span class="row tight">
                {s.published && <a class="icon-btn" href={`/services/${s.slug}`} target="_blank" rel="noopener" aria-label={`View ${s.title}`}><Icon name="external-link" /></a>}
                <button type="button" class="icon-btn" aria-label={`Edit ${s.title}`} onClick={() => setEditing(s)}><Icon name="pencil" /></button>
                <button type="button" class="icon-btn" aria-label={`Delete ${s.title}`} onClick={() => void remove(s)}><Icon name="trash-2" /></button>
              </span>
            </>
          )}
        </Sortable>
      )}
      {editing && <Editor service={editing === "new" ? null : editing} categories={[...new Set((data ?? []).map((s) => s.category))]} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />}
    </>
  );
}

function Editor({ service, categories, onClose, onSaved }: { service: Service | null; categories: string[]; onClose: () => void; onSaved: () => void }): JSX.Element {
  const [form, setForm] = useState<Omit<Service, "id" | "slug">>(() => {
    if (!service) return BLANK;
    return Object.fromEntries(Object.keys(BLANK).map((k) => [k, service[k as keyof typeof BLANK]])) as unknown as typeof BLANK;
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  const set = (change: Partial<typeof BLANK>): void => setForm((f) => ({ ...f, ...change }));
  const save = async (event: Event): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    try {
      await api(service ? `/services/${service.id}` : "/services", { method: service ? "PUT" : "POST", body: form });
      notify(service ? "Service saved" : `${form.title} is ${form.published ? "live on the website" : "saved but hidden"}`);
      onSaved();
    } catch (error) {
      if (error instanceof ApiError) setErrors(error.fields);
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal title={service ? `Edit ${service.title}` : "Add a service"} onClose={onClose} wide>
      <form class="stack" onSubmit={(e) => void save(e)}>
        <div class="pair">
          <TextField label="Service name" value={form.title} onValue={(title) => set({ title })} required maxLength={160} error={errors.title} />
          <TextField label="Category" value={form.category} onValue={(category) => set({ category })} required maxLength={160} list="service-categories" hint="Services in the same category are grouped together." error={errors.category} />
          <datalist id="service-categories">{categories.map((c) => <option key={c} value={c} />)}</datalist>
        </div>
        <AreaField label="Short summary" rows={2} maxLength={600} value={form.summary} onValue={(summary) => set({ summary })} hint="One or two sentences for the cards and the top of the page." error={errors.summary} />
        <AreaField label="Full description" rows={8} value={form.description} onValue={(description) => set({ description })} hint="Leave an empty line between paragraphs. Start a line with - for a bullet." />
        <ImproveWording text={form.description} kind="service" onText={(description) => set({ description })} />
        <LinesField label="What the work covers" values={form.features} onValues={(features) => set({ features })} rows={5} />
        <ImageField label="Cover photo" value={form.cover_url} title={form.title} library onValue={(cover_url) => set({ cover_url })} />
        {form.cover_url && <TextField label="Describe the photo" value={form.cover_alt} onValue={(cover_alt) => set({ cover_alt })} hint="Helps people using screen readers and helps the photo appear in image search." />}
        <fieldset class="field"><legend>Icon</legend><div class="icons">{ICONS.map((name) => <button type="button" key={name} aria-label={name.replaceAll("-", " ")} aria-pressed={form.icon === name} onClick={() => set({ icon: name })}><Icon name={name} /></button>)}</div></fieldset>
        <details class="more"><summary>Search engine details</summary>
          <div class="stack">
            <TextField label="Search result title" value={form.seo_title} onValue={(seo_title) => set({ seo_title })} maxLength={160} hint={`${form.seo_title.length} characters. Aim for 30 to 60.`} />
            <AreaField label="Search result description" rows={2} value={form.seo_description} onValue={(seo_description) => set({ seo_description })} maxLength={600} hint={`${form.seo_description.length} characters. Aim for 70 to 160.`} />
            <LinesField label="Words people search for" values={form.keywords} onValues={(keywords) => set({ keywords })} />
          </div>
        </details>
        <Toggle label="Show on the website" checked={form.published} onChange={(published) => set({ published })} />
        <footer><button type="button" class="btn" onClick={onClose}>Cancel</button><Busy busy={busy} type="submit">Save service</Busy></footer>
      </form>
    </Modal>
  );
}
