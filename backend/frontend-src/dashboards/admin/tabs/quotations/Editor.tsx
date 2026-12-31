import type { JSX } from "preact";
import { useEffect, useRef, useState } from "preact/hooks";
import { api, useResource } from "../../api";
import { useFeedback } from "../../components/feedback";
import { AreaField, Busy, Icon, Loader, LoadError, PageTitle, SelectField, TextField, Toggle } from "../../components/ui";
import { DOCUMENTS, addDays, isoDate } from "../../format";
import { lineKobo, naira, scaled, totals } from "../../money";
import { go, setGuard } from "../../router";
import type { DiscountType, DocumentType, Material, Quotation, QuotationItem, QuoteRequest, Settings } from "../../types";
import { UNITS } from "../Materials";
import { MaterialPicker } from "./MaterialPicker";

type Item = Omit<QuotationItem, "amount"> & { key: number };
type Section = { key: number; title: string; items: Item[] };
type Form = Pick<
  Quotation,
  | "document_type" | "status" | "client_name" | "client_company" | "client_email" | "client_phone" | "client_address" | "project_title" | "project_location"
  | "issue_date" | "discount_type" | "discount_value" | "vat_enabled" | "vat_rate" | "introduction" | "scope" | "timeline" | "payment_terms" | "warranty" | "notes"
  | "show_bank_details" | "quote_request_id" | "revision"
> & { valid_until: string; sections: Section[] };

let lastKey = 0;
const newItem = (): Item => ({ key: ++lastKey, name: "", category: "", description: "", unit: "pcs", quantity: "1", unit_price: "" });
const newSection = (): Section => ({ key: ++lastKey, title: "", items: [newItem()] });

const TEXTS: [keyof Form & ("scope" | "timeline" | "payment_terms" | "warranty" | "notes"), string][] = [
  ["scope", "Scope of work"], ["timeline", "Timeline"], ["payment_terms", "Payment terms"], ["warranty", "Warranty"], ["notes", "Notes"],
];

function fresh(settings: Settings, request: QuoteRequest | undefined): Form {
  const today = isoDate(new Date());
  const q = settings.quotation;
  const email = request?.contact.includes("@") ? request.contact : "";
  return {
    document_type: "quotation", status: "draft", client_name: request?.fullname ?? "", client_company: "", client_email: email, client_phone: request && !email ? request.contact : "", client_address: "",
    project_title: request?.service ?? "", project_location: request ? (request.state === "FCT Abuja" ? "FCT Abuja" : `${request.state} State`) : "", issue_date: today, valid_until: addDays(today, q.validity_days),
    sections: [newSection()], discount_type: "none", discount_value: "0", vat_enabled: q.vat_enabled, vat_rate: q.vat_rate, introduction: "", scope: "", timeline: "",
    payment_terms: q.payment_terms, warranty: q.warranty, notes: q.notes, show_bank_details: false, quote_request_id: request?.id ?? "", revision: 0,
  };
}

function existing(q: Quotation): Form {
  return {
    document_type: q.document_type, status: q.status, client_name: q.client_name, client_company: q.client_company, client_email: q.client_email, client_phone: q.client_phone,
    client_address: q.client_address, project_title: q.project_title, project_location: q.project_location, issue_date: q.issue_date, valid_until: q.valid_until ?? "",
    sections: q.sections.map((s) => ({ key: ++lastKey, title: s.title, items: s.items.map(({ amount: _, ...item }) => ({ ...item, key: ++lastKey })) })),
    discount_type: q.discount_type, discount_value: q.discount_value, vat_enabled: q.vat_enabled, vat_rate: q.vat_rate, introduction: q.introduction, scope: q.scope, timeline: q.timeline,
    payment_terms: q.payment_terms, warranty: q.warranty, notes: q.notes, show_bank_details: q.show_bank_details, quote_request_id: q.quote_request_id, revision: q.revision,
  };
}

export function Editor({ id, requestId }: { id: string | null; requestId: string | null }): JSX.Element {
  const settings = useResource<Settings>("/settings");
  const quotation = useResource<Quotation>(id ? `/quotations/${id}` : null);
  const request = useResource<QuoteRequest>(requestId ? `/quote-requests/${requestId}` : null);
  const error = settings.error || quotation.error || request.error;
  if (error) return <LoadError message={error} retry={() => { settings.reload(); quotation.reload(); request.reload(); }} />;
  if (!settings.data || (id && !quotation.data) || (requestId && !request.data)) return <Loader />;
  return <Sheet id={id} number={quotation.data?.number} initial={quotation.data ? existing(quotation.data) : fresh(settings.data, request.data)} hasBank={Boolean(settings.data.quotation.account_number)} />;
}

function itemProblem(item: Item): "name" | "quantity" | "unit_price" | null {
  if (!item.name.trim()) return "name";
  if (!scaled(item.quantity, 3)) return "quantity";
  if (scaled(item.unit_price, 2) === null) return "unit_price";
  return null;
}
const untouched = (item: Item): boolean => !item.name.trim() && !item.unit_price.trim() && !item.description.trim();

function Sheet({ id, number, initial, hasBank }: { id: string | null; number: string | undefined; initial: Form; hasBank: boolean }): JSX.Element {
  const [form, setForm] = useState(initial);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [checked, setChecked] = useState(false);
  const materials = useResource<Material[]>("/materials");
  const { notify, fail } = useFeedback();
  const leaving = useRef(false);

  useEffect(() => {
    setGuard(dirty ? () => leaving.current || confirm("Leave without saving this quotation?") : null);
    const warn = (e: BeforeUnloadEvent): void => void (dirty && e.preventDefault());
    window.addEventListener("beforeunload", warn);
    return () => {
      setGuard(null);
      window.removeEventListener("beforeunload", warn);
    };
  }, [dirty]);

  const set = (change: Partial<Form>): void => {
    setForm((f) => ({ ...f, ...change }));
    setDirty(true);
  };
  const setSection = (key: number, update: (section: Section) => Section): void => {
    setForm((f) => ({ ...f, sections: f.sections.map((s) => (s.key === key ? update(s) : s)) }));
    setDirty(true);
  };
  const setItem = (section: number, key: number, change: Partial<Item>): void =>
    setSection(section, (s) => ({ ...s, items: s.items.map((i) => (i.key === key ? { ...i, ...change } : i)) }));

  const lines = form.sections.map((s) => s.items.map((i) => lineKobo(i.quantity, i.unit_price)));
  const sums = totals(lines.flat(), form.discount_type, form.discount_value, form.vat_enabled, form.vat_rate);
  const tooMuchDiscount = sums.discount > sums.subtotal;
  const known = new Set((materials.data ?? []).map((m) => m.name.toLowerCase().replace(/\s+/g, " ")));
  const categories = [...new Set([...(materials.data ?? []).map((m) => m.category), ...form.sections.flatMap((s) => s.items.map((i) => i.category))])].filter(Boolean).sort();

  const remember = async (item: Item): Promise<void> => {
    try {
      await api("/materials", { method: "POST", body: { name: item.name, category: item.category || "General", unit: item.unit, price: item.unit_price.replace(/,/g, ""), description: item.description } });
      notify(`${item.name} added to your price list`);
      materials.reload();
    } catch (error) {
      fail(error);
    }
  };

  const save = async (event: Event): Promise<void> => {
    event.preventDefault();
    setChecked(true);
    const sections = form.sections.map((s) => ({ title: s.title, items: s.items.filter((i) => !untouched(i)) })).filter((s) => s.items.length);
    if (!form.client_name.trim()) {
      document.querySelector<HTMLElement>("[data-client-name] input")?.focus();
      return fail(new Error("Add the client's name"));
    }
    if (!sections.length) return fail(new Error("Add at least one item"));
    if (sections.some((s) => s.items.some(itemProblem))) return fail(new Error("Some items need a name, quantity or price. They are marked in red"));
    if (tooMuchDiscount) return fail(new Error("The discount is larger than the subtotal"));
    setBusy(true);
    try {
      const body = {
        ...form,
        valid_until: form.valid_until || null,
        discount_value: form.discount_value.replace(/,/g, "") || "0",
        sections: sections.map((s) => ({ title: s.title, items: s.items.map(({ key: _, ...i }) => ({ ...i, quantity: i.quantity.replace(/,/g, ""), unit_price: i.unit_price.replace(/,/g, "") })) })),
      };
      const saved = await api<Quotation>(id ? `/quotations/${id}` : "/quotations", { method: id ? "PUT" : "POST", body });
      leaving.current = true;
      notify(`${saved.number} saved`);
      go(`quotations/${saved.id}`);
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form class="sheet" onSubmit={(e) => void save(e)} noValidate>
      <PageTitle title={number ? `Edit ${number}` : "New quotation"} back={id ? `#/quotations/${id}` : "#/quotations"} />
      <div class="sheet-grid">
        <div class="stack loose">
          <section class="panel">
            <header class="panel-head"><h2>Document</h2></header>
            <div class="stack">
              <div class="triple">
                <SelectField label="Type" value={form.document_type} options={Object.entries(DOCUMENTS)} onValue={(v) => set({ document_type: v as DocumentType })} />
                <TextField label="Date" type="date" value={form.issue_date} onValue={(issue_date) => issue_date && set({ issue_date })} required />
                <TextField label="Valid until" type="date" value={form.valid_until} min={form.issue_date} onValue={(valid_until) => set({ valid_until })} hint="Blank keeps it off the PDF." />
              </div>
              <div class="pair" data-client-name>
                <TextField label="Client name" value={form.client_name} onValue={(client_name) => set({ client_name })} required maxLength={160} error={checked && !form.client_name.trim() ? "Add the client's name" : undefined} />
                <TextField label="Company" value={form.client_company} onValue={(client_company) => set({ client_company })} maxLength={160} />
              </div>
              <div class="pair">
                <TextField label="Phone" type="tel" value={form.client_phone} onValue={(client_phone) => set({ client_phone })} maxLength={160} />
                <TextField label="Email" type="email" value={form.client_email} onValue={(client_email) => set({ client_email })} maxLength={160} />
              </div>
              <TextField label="Client address" value={form.client_address} onValue={(client_address) => set({ client_address })} maxLength={600} />
              <div class="pair">
                <TextField label="Project" value={form.project_title} onValue={(project_title) => set({ project_title })} maxLength={160} hint="For example “5kVA solar system”." />
                <TextField label="Project location" value={form.project_location} onValue={(project_location) => set({ project_location })} maxLength={600} />
              </div>
              <AreaField label="Introduction" rows={3} value={form.introduction} onValue={(introduction) => set({ introduction })} hint="Printed above the items. Leave blank to hide it." />
            </div>
          </section>

          {form.sections.map((section, index) => (
            <section class="panel items" key={section.key}>
              <header class="panel-head">
                <input class="section-title" aria-label={`Section ${index + 1} title`} placeholder={form.sections.length > 1 ? `Section ${index + 1} title` : "Section title, optional"} value={section.title} maxLength={160} onInput={(e) => setSection(section.key, (s) => ({ ...s, title: e.currentTarget.value }))} />
                {form.sections.length > 1 && <span class="row tight"><strong>{naira(lines[index]!.reduce((a, b) => a + b, 0n))}</strong><button type="button" class="icon-btn" aria-label={`Remove section ${index + 1}`} onClick={() => set({ sections: form.sections.filter((s) => s.key !== section.key) })}><Icon name="trash-2" /></button></span>}
              </header>
              <ul>
                {section.items.map((item, i) => {
                  const bad = checked && !untouched(item) ? itemProblem(item) : null;
                  const name = item.name || `item ${i + 1}`;
                  const offer = item.name.trim() && item.unit_price.trim() && materials.data && !known.has(item.name.trim().toLowerCase().replace(/\s+/g, " "));
                  return (
                    <li key={item.key} class="item">
                      <div class="cell name"><span aria-hidden="true">Material or work</span>
                        <MaterialPicker label={`Item ${i + 1} name`} value={item.name} materials={materials.data ?? []} invalid={bad === "name"} onValue={(v) => setItem(section.key, item.key, { name: v })}
                          onPick={(m) => setItem(section.key, item.key, { name: m.name, category: m.category, unit: m.unit, unit_price: m.price, description: m.description })} /></div>
                      <label class="category"><span>Category</span><input type="text" aria-label={`Category of ${name}`} list="item-categories" value={item.category} maxLength={160} onInput={(e) => setItem(section.key, item.key, { category: e.currentTarget.value })} /></label>
                      <span class="item-acts">{offer && <button type="button" class="icon-btn" aria-label={`Save ${name} to the price list`} title="Save to the price list" onClick={() => void remember(item)}><Icon name="tag" /></button>}
                        <button type="button" class="icon-btn" aria-label={`Remove ${name}`} title="Remove" onClick={() => setSection(section.key, (s) => ({ ...s, items: s.items.length > 1 ? s.items.filter((x) => x.key !== item.key) : [newItem()] }))}><Icon name="x" /></button></span>
                      <label class="description"><span>Description</span><input type="text" aria-label={`Description of ${name}`} value={item.description} maxLength={600} onInput={(e) => setItem(section.key, item.key, { description: e.currentTarget.value })} /></label>
                      <label><span>Quantity</span><input type="text" inputMode="decimal" class="num" aria-label={`Quantity of ${name}`} aria-invalid={bad === "quantity" || undefined} value={item.quantity} onInput={(e) => setItem(section.key, item.key, { quantity: e.currentTarget.value })} /></label>
                      <label><span>Unit</span><input type="text" aria-label={`Unit of ${name}`} list="item-units" value={item.unit} maxLength={160} onInput={(e) => setItem(section.key, item.key, { unit: e.currentTarget.value })} /></label>
                      <label class="price"><span>Price (₦)</span><input type="text" inputMode="decimal" class="num" aria-label={`Price of ${name}`} aria-invalid={bad === "unit_price" || undefined} value={item.unit_price} onInput={(e) => setItem(section.key, item.key, { unit_price: e.currentTarget.value })} /></label>
                      <div class="cell amount"><span aria-hidden="true">Amount</span><output aria-label={`Amount for ${name}`}>{naira(lines[index]![i]!)}</output></div>
                    </li>
                  );
                })}
              </ul>
              <button type="button" class="btn small" onClick={() => setSection(section.key, (s) => ({ ...s, items: [...s.items, newItem()] }))}><Icon name="plus" />Add item</button>
            </section>
          ))}
          <datalist id="item-categories">{categories.map((c) => <option key={c} value={c} />)}</datalist>
          <datalist id="item-units">{UNITS.map((u) => <option key={u} value={u} />)}</datalist>
          <button type="button" class="btn start" onClick={() => set({ sections: [...form.sections, newSection()] })}><Icon name="plus" />Add another section</button>

          <section class="panel">
            <header class="panel-head"><h2>Text on the document</h2></header>
            <div class="stack">
              <p class="muted">Whatever you type here is printed. Anything left blank does not appear on the PDF.</p>
              {TEXTS.map(([key, label]) => <AreaField key={key} label={label} rows={3} value={form[key]} onValue={(v) => set({ [key]: v })} />)}
              {hasBank ? <Toggle label="Print bank details" checked={form.show_bank_details} onChange={(show_bank_details) => set({ show_bank_details })} /> : <p class="muted">To print bank details, add them in <a href="#/settings">Company settings</a>.</p>}
            </div>
          </section>
        </div>

        <aside class="panel total">
          <h2>Total</h2>
          <dl>
            <div><dt>Subtotal</dt><dd>{naira(sums.subtotal)}</dd></div>
            {form.discount_type !== "none" && <div><dt>Discount</dt><dd>{naira(-sums.discount)}</dd></div>}
            {form.vat_enabled && <div><dt>VAT ({form.vat_rate || "0"}%)</dt><dd>{naira(sums.vat)}</dd></div>}
            <div class="grand"><dt>Grand total</dt><dd aria-live="polite">{naira(sums.total)}</dd></div>
          </dl>
          <div class="pair tight">
            <SelectField label="Discount" value={form.discount_type} options={[["none", "None"], ["percent", "Percent"], ["amount", "Amount"]]} onValue={(v) => set({ discount_type: v as DiscountType, discount_value: "0" })} />
            {form.discount_type !== "none" && <TextField label={form.discount_type === "percent" ? "Percent" : "Amount (₦)"} inputMode="decimal" value={form.discount_value} onValue={(discount_value) => set({ discount_value })} error={tooMuchDiscount ? "Larger than the subtotal" : undefined} />}
          </div>
          <Toggle label="Add VAT" checked={form.vat_enabled} onChange={(vat_enabled) => set({ vat_enabled })} />
          {form.vat_enabled && <TextField label="VAT rate (%)" inputMode="decimal" value={form.vat_rate} onValue={(vat_rate) => set({ vat_rate })} />}
          <Busy busy={busy} type="submit" class="btn primary block">Save quotation</Busy>
          <p class="hint">Private to this dashboard. You can download, print or send it after saving.</p>
        </aside>
      </div>
    </form>
  );
}
