import type { JSX } from "preact";
import { useState } from "preact/hooks";
import { api, boot, upload, useResource } from "../api";
import { useFeedback } from "../components/feedback";
import { AreaField, Busy, EmptyState, Icon, Loader, LoadError, Modal, PageTitle, Pill, SelectField, TextField, Toggle } from "../components/ui";
import { thumb } from "../format";
import type { MediaItem, Service } from "../types";

type Details = Pick<MediaItem, "title" | "description" | "alt" | "location" | "service_id" | "published">;
const BLANK: Details = { title: "", description: "", alt: "", location: "", service_id: "", published: true };
const MB = 1024 * 1024;

export default function Gallery(): JSX.Element {
  const { data, error, reload } = useResource<MediaItem[]>("/media");
  const services = useResource<Service[]>("/services").data ?? [];
  const [kind, setKind] = useState("");
  const [adding, setAdding] = useState(false);
  const [editing, setEditing] = useState<MediaItem | null>(null);
  const { ask, fail, notify } = useFeedback();
  const items = data?.filter((m) => !kind || m.type === kind);
  const remove = async (item: MediaItem): Promise<void> => {
    if (!(await ask({ title: `Delete “${item.title}”?`, text: "The file is removed from the website and from storage.", action: "Delete", danger: true }))) return;
    try {
      await api(`/media/${item.id}`, { method: "DELETE" });
      notify("Deleted");
      reload();
    } catch (reason) {
      fail(reason);
    }
  };
  return (
    <>
      <PageTitle title="Photos and videos">
        <select class="filter" aria-label="Show" value={kind} onChange={(e) => setKind(e.currentTarget.value)}><option value="">Everything</option><option value="image">Photos</option><option value="video">Videos</option></select>
        <button type="button" class="btn primary" disabled={!boot.features.uploads} onClick={() => setAdding(true)}><Icon name="plus" />Add files</button>
      </PageTitle>
      <p class="muted intro">{boot.features.uploads ? "Every file gets its own page. A clear title, the place and the service help it show up in Google, Bing and Yandex image and video search." : "Uploads are off. Add CLOUDINARY_URL on the server to turn them on."}</p>
      {error ? <LoadError message={error} retry={reload} /> : !items ? <Loader /> : !items.length ? <EmptyState title="Nothing here yet"><p>Upload photos and videos from finished jobs.</p></EmptyState> : (
        <ul class="tiles">{items.map((m) => (
          <li key={m.id}>
            <button type="button" class="tile-image" aria-label={`Edit ${m.title}`} onClick={() => setEditing(m)}><img src={m.type === "video" ? m.thumbnail : thumb(m.url)} alt={m.alt || m.title} loading="lazy" />{m.type === "video" && <span class="play"><Icon name="play" /></span>}</button>
            <div class="tile-info"><span class="grow"><strong>{m.title}</strong><small>{[m.location, services.find((s) => s.id === m.service_id)?.title].filter(Boolean).join(", ") || "No details yet"}</small></span>
              {!m.published && <Pill tone="draft">Hidden</Pill>}
              <button type="button" class="icon-btn" aria-label={`Delete ${m.title}`} onClick={() => void remove(m)}><Icon name="trash-2" /></button></div>
          </li>
        ))}</ul>
      )}
      {adding && <Uploader services={services} onClose={() => { setAdding(false); reload(); }} />}
      {editing && <Editor item={editing} services={services} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />}
    </>
  );
}

function DetailFields({ form, set, services }: { form: Details; set: (change: Partial<Details>) => void; services: Service[] }): JSX.Element {
  return (
    <>
      <TextField label="Title" value={form.title} onValue={(title) => set({ title })} required maxLength={160} hint="Say what it is, for example “5kVA inverter with lithium battery”." />
      <div class="pair">
        <TextField label="Location" value={form.location} onValue={(location) => set({ location })} maxLength={160} hint="For example “Lekki, Lagos”." />
        <SelectField label="Service" value={form.service_id} options={[["", "Not linked"], ...services.map((s): [string, string] => [s.id, s.title])]} onValue={(service_id) => set({ service_id })} />
      </div>
      <AreaField label="About this job" rows={4} value={form.description} onValue={(description) => set({ description })} hint="What was installed and why. Search engines read this." />
      <TextField label="Describe the picture" value={form.alt} onValue={(alt) => set({ alt })} maxLength={600} hint="What can be seen, for people who cannot see it." />
      <Toggle label="Show on the website" checked={form.published} onChange={(published) => set({ published })} />
    </>
  );
}

interface Upload {
  file: File;
  progress: number;
  state: "waiting" | "sending" | "done" | "failed";
  error?: string;
}
function Uploader({ services, onClose }: { services: Service[]; onClose: () => void }): JSX.Element {
  const [form, setForm] = useState(BLANK);
  const [files, setFiles] = useState<Upload[]>([]);
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  const patch = (index: number, change: Partial<Upload>): void => setFiles((list) => list.map((f, i) => (i === index ? { ...f, ...change } : f)));
  const choose = (input: HTMLInputElement): void => {
    const chosen = Array.from(input.files ?? []).map((file): Upload => {
      const video = file.type.startsWith("video/");
      const limit = video ? 100 : 10;
      return file.size > limit * MB ? { file, progress: 0, state: "failed", error: `${(file.size / MB).toFixed(1)} MB. The limit is ${limit} MB` } : { file, progress: 0, state: "waiting" };
    });
    setFiles(chosen);
    input.value = "";
  };
  const send = async (event: Event): Promise<void> => {
    event.preventDefault();
    const ready = files.filter((f) => f.state !== "done" && !f.error?.includes("limit"));
    if (!ready.length) return fail(new Error("Choose at least one file first"));
    setBusy(true);
    let failed = 0;
    for (const [index, item] of files.entries()) {
      if (!ready.includes(item)) continue;
      patch(index, { state: "sending", error: undefined });
      try {
        await upload<MediaItem>("/media", { ...form, file: item.file }, (progress) => patch(index, { progress }));
        patch(index, { state: "done", progress: 100 });
      } catch (error) {
        failed += 1;
        patch(index, { state: "failed", error: (error as Error).message });
      }
    }
    setBusy(false);
    if (!failed) {
      notify(ready.length === 1 ? "File added" : `${ready.length} files added`);
      onClose();
    }
  };
  return (
    <Modal title="Add photos or videos" onClose={() => !busy && onClose()} wide>
      <form class="stack" onSubmit={(e) => void send(e)}>
        <label class={`drop${busy ? " disabled" : ""}`}><Icon name="upload" /><strong>{files.length ? "Choose different files" : "Choose files"}</strong><span>Photos up to 10 MB, videos up to 100 MB. You can pick several.</span>
          <input class="sr" type="file" accept="image/*,video/*" multiple disabled={busy} onChange={(e) => choose(e.currentTarget)} /></label>
        {files.length > 0 && <ul class="uploads">{files.map((f, i) => (
          <li key={i}><span class="clip">{f.file.name}</span><span class={f.state === "failed" ? "bad" : ""}>{f.state === "failed" ? f.error : f.state === "done" ? "Added" : f.state === "sending" ? (f.progress < 100 ? `${f.progress}%` : "Storing") : `${(f.file.size / MB).toFixed(1)} MB`}</span><progress max="100" value={f.progress} aria-label={`Upload of ${f.file.name}`} /></li>
        ))}</ul>}
        {files.length > 1 && <p class="muted">These details go on all {files.length} files. You can change each one afterwards.</p>}
        <DetailFields form={form} set={(change) => setForm((f) => ({ ...f, ...change }))} services={services} />
        <footer><button type="button" class="btn" disabled={busy} onClick={onClose}>Close</button><Busy busy={busy} type="submit">{files.some((f) => f.state === "failed" && !f.error?.includes("limit")) ? "Try again" : "Upload"}</Busy></footer>
      </form>
    </Modal>
  );
}

function Editor({ item, services, onClose, onSaved }: { item: MediaItem; services: Service[]; onClose: () => void; onSaved: () => void }): JSX.Element {
  const [form, setForm] = useState<Details>({ title: item.title, description: item.description, alt: item.alt, location: item.location, service_id: item.service_id, published: item.published });
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  const save = async (event: Event): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    try {
      await api(`/media/${item.id}`, { method: "PUT", body: form });
      notify("Details saved");
      onSaved();
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal title="Edit details" onClose={onClose} wide>
      <form class="stack" onSubmit={(e) => void save(e)}>
        {item.type === "video" ? <video class="preview" src={item.url} poster={item.thumbnail} controls preload="none" /> : <img class="preview" src={thumb(item.url, 960)} alt={item.alt || item.title} />}
        <DetailFields form={form} set={(change) => setForm((f) => ({ ...f, ...change }))} services={services} />
        <footer>{item.published && <a class="btn" href={`/gallery/${item.slug}`} target="_blank" rel="noopener"><Icon name="external-link" />View page</a>}<button type="button" class="btn" onClick={onClose}>Cancel</button><Busy busy={busy} type="submit">Save details</Busy></footer>
      </form>
    </Modal>
  );
}
