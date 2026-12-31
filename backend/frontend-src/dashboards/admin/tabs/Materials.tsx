import type { JSX } from "preact";
import { useState } from "preact/hooks";
import { ApiError, api, useResource } from "../api";
import { useFeedback } from "../components/feedback";
import { AreaField, Busy, EmptyState, Icon, Loader, LoadError, Modal, PageTitle, TextField } from "../components/ui";
import { formatNaira } from "../money";
import type { Material } from "../types";
import { SearchBox } from "./Messages";

export const UNITS = ["pcs", "set", "metre", "roll", "coil", "pack", "carton", "bag", "length", "sqm", "lot", "day", "trip"];

export default function Materials(): JSX.Element {
  const { data, error, reload } = useResource<Material[]>("/materials");
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [editing, setEditing] = useState<Material | "new" | null>(null);
  const { ask, fail, notify } = useFeedback();
  const categories = [...new Set((data ?? []).map((m) => m.category))].sort();
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const items = data?.filter((m) => {
    const text = `${m.name} ${m.category} ${m.description} ${m.unit} ${m.price}`.toLowerCase();
    return (!category || m.category === category) && words.every((w) => text.includes(w));
  });
  const remove = async (material: Material): Promise<void> => {
    if (!(await ask({ title: `Delete ${material.name}?`, text: "Quotations that already use it keep their own copy.", action: "Delete", danger: true }))) return;
    try {
      await api(`/materials/${material.id}`, { method: "DELETE" });
      notify("Material deleted");
      reload();
    } catch (reason) {
      fail(reason);
    }
  };
  return (
    <>
      <PageTitle title="Materials and prices"><button type="button" class="btn primary" onClick={() => setEditing("new")}><Icon name="plus" />Add material</button></PageTitle>
      <p class="muted intro">Your private price list. Pick from it while writing a quotation and the category, unit and price fill in for you.</p>
      <div class="toolbar">
        <SearchBox value={q} onValue={setQ} label="Search materials" />
        <select class="filter" aria-label="Category" value={category} onChange={(e) => setCategory(e.currentTarget.value)}><option value="">All categories</option>{categories.map((c) => <option key={c}>{c}</option>)}</select>
      </div>
      {error ? <LoadError message={error} retry={reload} /> : !items ? <Loader /> : !items.length ? <EmptyState title={data!.length ? "Nothing matches" : "Your price list is empty"}><p>{data!.length ? "Try fewer letters or another category." : "Add panels, batteries, cable, cameras, labour and anything else you charge for."}</p></EmptyState> : (
        <div class="table-wrap"><table class="table"><thead><tr><th>Material</th><th>Category</th><th>Unit</th><th class="num">Price</th><th><span class="sr">Actions</span></th></tr></thead>
          <tbody>{items.map((m) => <tr key={m.id}><td data-label="Material"><strong>{m.name}</strong>{m.description && <small>{m.description}</small>}</td><td data-label="Category">{m.category}</td><td data-label="Unit">{m.unit}</td><td data-label="Price" class="num">{formatNaira(m.price)}</td><td class="acts"><button type="button" class="icon-btn" aria-label={`Edit ${m.name}`} onClick={() => setEditing(m)}><Icon name="pencil" /></button><button type="button" class="icon-btn" aria-label={`Delete ${m.name}`} onClick={() => void remove(m)}><Icon name="trash-2" /></button></td></tr>)}</tbody></table></div>
      )}
      {editing && <MaterialEditor material={editing === "new" ? null : editing} categories={categories} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />}
    </>
  );
}

function MaterialEditor({ material, categories, onClose, onSaved }: { material: Material | null; categories: string[]; onClose: () => void; onSaved: () => void }): JSX.Element {
  const [form, setForm] = useState({ name: material?.name ?? "", category: material?.category ?? "", unit: material?.unit ?? "pcs", price: material?.price ?? "", description: material?.description ?? "" });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  const save = async (event: Event): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    try {
      await api(material ? `/materials/${material.id}` : "/materials", { method: material ? "PUT" : "POST", body: { ...form, price: form.price.replace(/,/g, "") } });
      notify("Material saved");
      onSaved();
    } catch (error) {
      if (error instanceof ApiError) setErrors(error.fields);
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal title={material ? "Edit material" : "Add a material"} onClose={onClose}>
      <form class="stack" onSubmit={(e) => void save(e)}>
        <TextField label="Material name" value={form.name} onValue={(name) => setForm({ ...form, name })} required maxLength={160} error={errors.name} />
        <TextField label="Category" value={form.category} onValue={(category) => setForm({ ...form, category })} required maxLength={160} list="material-categories" hint="Pick one or type a new one." error={errors.category} />
        <datalist id="material-categories">{categories.map((c) => <option key={c} value={c} />)}</datalist>
        <div class="pair"><TextField label="Price (₦)" inputMode="decimal" value={form.price} onValue={(price) => setForm({ ...form, price })} required error={errors.price} /><TextField label="Unit" value={form.unit} onValue={(unit) => setForm({ ...form, unit })} list="units" /></div>
        <datalist id="units">{UNITS.map((u) => <option key={u} value={u} />)}</datalist>
        <AreaField label="Description" rows={2} maxLength={600} value={form.description} onValue={(description) => setForm({ ...form, description })} hint="Brand, size or rating. Copied onto the quotation." />
        <footer><button type="button" class="btn" onClick={onClose}>Cancel</button><Busy busy={busy} type="submit">Save material</Busy></footer>
      </form>
    </Modal>
  );
}
