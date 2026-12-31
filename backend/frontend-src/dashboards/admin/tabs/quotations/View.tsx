import type { JSX } from "preact";
import { useEffect, useState } from "preact/hooks";
import { api, boot, fetchPdf, useResource } from "../../api";
import { useFeedback } from "../../components/feedback";
import { AreaField, Busy, Icon, Loader, LoadError, Modal, PageTitle, Pill, SelectField, TextField } from "../../components/ui";
import { DOCUMENTS, STATUSES, day, international, moment } from "../../format";
import { formatNaira } from "../../money";
import { go } from "../../router";
import type { Quotation, QuotationStatus } from "../../types";

const TEXTS: [keyof Quotation & ("scope" | "timeline" | "payment_terms" | "warranty" | "notes"), string][] = [
  ["scope", "Scope of work"], ["timeline", "Timeline"], ["payment_terms", "Payment terms"], ["warranty", "Warranty"], ["notes", "Notes"],
];

export function View({ id }: { id: string }): JSX.Element {
  const { data: doc, error, reload, setData } = useResource<Quotation>(`/quotations/${id}`);
  const [dialog, setDialog] = useState<"" | "whatsapp" | "email">("");
  const [printing, setPrinting] = useState(false);
  const { ask, fail, notify } = useFeedback();
  if (error) return <LoadError message={error} retry={reload} />;
  if (!doc) return <Loader />;
  const pdf = `/api/admin/quotations/${doc.id}/pdf`;

  const run = async (path: string, options: Parameters<typeof api>[1], message: string): Promise<Quotation | undefined> => {
    try {
      const result = await api<Quotation>(`/quotations/${doc.id}${path}`, options);
      notify(message);
      return result;
    } catch (reason) {
      fail(reason);
    }
  };
  const setStatus = async (status: QuotationStatus): Promise<void> => {
    const saved = await run("/status", { method: "PATCH", body: { status } }, `Marked as ${STATUSES[status].toLowerCase()}`);
    if (saved) setData(saved);
  };
  const duplicate = async (): Promise<void> => {
    const copy = await run("/duplicate", { method: "POST" }, "Copy created with today's date");
    if (copy) go(`quotations/${copy.id}/edit`);
  };
  const bin = async (): Promise<void> => {
    if (!(await ask({ title: `Move ${doc.number} to the bin?`, text: "You can restore it later. Any private link stops working.", action: "Move to bin", danger: true }))) return;
    if (await run("", { method: "DELETE" }, "Moved to the bin")) go("quotations");
  };
  const restore = async (): Promise<void> => {
    const saved = await run("/restore", { method: "POST" }, `${doc.number} is back in the archive`);
    if (saved) setData(saved);
  };
  const print = async (): Promise<void> => {
    if (matchMedia("(pointer: coarse)").matches) return void window.open(pdf, "_blank");
    setPrinting(true);
    try {
      const url = URL.createObjectURL(await fetchPdf(doc.id));
      const frame = document.createElement("iframe");
      frame.className = "print-frame";
      frame.title = "Print";
      frame.src = url;
      frame.onload = () => {
        frame.contentWindow?.focus();
        frame.contentWindow?.print();
        setPrinting(false);
        setTimeout(() => { frame.remove(); URL.revokeObjectURL(url); }, 60000);
      };
      document.body.append(frame);
    } catch (reason) {
      setPrinting(false);
      fail(reason);
    }
  };

  let line = 0;
  return (
    <>
      <PageTitle title={doc.number} back="#/quotations">
        {doc.deleted_at ? <button type="button" class="btn primary" onClick={() => void restore()}>Restore from bin</button> : <a class="btn" href={`#/quotations/${doc.id}/edit`}><Icon name="pencil" />Edit</a>}
      </PageTitle>
      <div class="actions-bar">
        <a class="btn primary" href={`${pdf}?download=true`} download><Icon name="download" />Download PDF</a>
        <a class="btn" href={pdf} target="_blank" rel="noopener"><Icon name="eye" />Open PDF</a>
        <Busy busy={printing} type="button" class="btn" onClick={() => void print()}><Icon name="printer" />Print</Busy>
        {!doc.deleted_at && <>
          <button type="button" class="btn" onClick={() => setDialog("whatsapp")}><Icon name="brand-whatsapp" />WhatsApp</button>
          <button type="button" class="btn" onClick={() => setDialog("email")}><Icon name="mail" />Email</button>
          <button type="button" class="btn" onClick={() => void duplicate()}><Icon name="copy" />Make a copy</button>
          <button type="button" class="btn danger-text" onClick={() => void bin()}><Icon name="trash-2" />Bin</button>
        </>}
      </div>
      <div class="view-grid">
        <article class="paper-doc">
          <header><div><h2>{DOCUMENTS[doc.document_type]}</h2><p>{day(doc.issue_date)}{doc.valid_until && `, valid until ${day(doc.valid_until)}`}</p></div>
            <div><small>Prepared for</small><strong>{doc.client_company || doc.client_name}</strong>{doc.client_company && <span>{doc.client_name}</span>}{[doc.client_address, doc.client_phone, doc.client_email].filter(Boolean).map((v) => <span key={v}>{v}</span>)}</div>
            {(doc.project_title || doc.project_location) && <div><small>Project</small>{doc.project_title && <strong>{doc.project_title}</strong>}{doc.project_location && <span>{doc.project_location}</span>}</div>}</header>
          {doc.introduction && <p class="pre">{doc.introduction}</p>}
          <div class="table-wrap"><table class="table"><thead><tr><th>No.</th><th>Description</th><th class="num">Quantity</th><th class="num">Price</th><th class="num">Amount</th></tr></thead>
            {doc.sections.map((s, i) => (
              <tbody key={i}>
                {s.title && <tr class="section-row"><th colSpan={5}>{s.title}</th></tr>}
                {s.items.map((item, n) => <tr key={n}><td data-label="No.">{++line}</td><td data-label="Description"><strong>{item.name}</strong>{(item.category || item.description) && <small>{[item.category, item.description].filter(Boolean).join(", ")}</small>}</td><td data-label="Quantity" class="num">{item.quantity} {item.unit}</td><td data-label="Price" class="num">{formatNaira(item.unit_price)}</td><td data-label="Amount" class="num">{formatNaira(item.amount)}</td></tr>)}
                {doc.sections.length > 1 && <tr class="sub-row"><td colSpan={4}>Subtotal{s.title && `, ${s.title}`}</td><td class="num">{formatNaira(s.subtotal)}</td></tr>}
              </tbody>
            ))}</table></div>
          <dl class="sums">
            {(doc.discount_type !== "none" || doc.vat_enabled) && <div><dt>Subtotal</dt><dd>{formatNaira(doc.totals.subtotal)}</dd></div>}
            {doc.discount_type !== "none" && <div><dt>Discount{doc.discount_type === "percent" && ` (${doc.discount_value}%)`}</dt><dd>-{formatNaira(doc.totals.discount)}</dd></div>}
            {doc.vat_enabled && <div><dt>VAT ({doc.vat_rate}%)</dt><dd>{formatNaira(doc.totals.vat)}</dd></div>}
            <div class="grand"><dt>Grand total</dt><dd>{formatNaira(doc.totals.total)}</dd></div>
          </dl>
          {TEXTS.filter(([key]) => doc[key]).map(([key, label]) => <section key={key}><h3>{label}</h3><p class="pre">{doc[key]}</p></section>)}
        </article>
        <aside class="stack">
          <section class="panel">
            <SelectField label="Status" value={doc.status} options={Object.entries(STATUSES)} onValue={(v) => void setStatus(v as QuotationStatus)} />
            {doc.share_expires_at && <p class="muted">A private link works until {moment(doc.share_expires_at)}. <button type="button" class="link" onClick={() => void run("/share", { method: "DELETE" }, "The link no longer works").then((d) => d && setData(d))}>Turn it off</button></p>}
          </section>
          <section class="panel"><header class="panel-head"><h2>History</h2></header><ol class="history">{[...doc.history].reverse().map((h, i) => <li key={i}><strong>{h.action}{h.detail && ` ${h.detail}`}</strong><small>{h.by}, {moment(h.at)}</small></li>)}</ol></section>
          <Pill tone={doc.status}>{STATUSES[doc.status]}</Pill>
        </aside>
      </div>
      {dialog === "whatsapp" && <WhatsApp doc={doc} onChange={setData} onClose={() => setDialog("")} />}
      {dialog === "email" && <Email doc={doc} onSent={(d) => { setData(d); setDialog(""); }} onClose={() => setDialog("")} />}
    </>
  );
}

const greeting = (doc: Quotation): string => `Hello ${doc.client_name},`;
const summary = (doc: Quotation): string => `${DOCUMENTS[doc.document_type]} ${doc.number}${doc.project_title ? ` for ${doc.project_title}` : ""}`;

function WhatsApp({ doc, onChange, onClose }: { doc: Quotation; onChange: (doc: Quotation) => void; onClose: () => void }): JSX.Element {
  const [phone, setPhone] = useState(doc.client_phone);
  const [days, setDays] = useState("14");
  const [link, setLink] = useState("");
  const [busy, setBusy] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const { fail, notify } = useFeedback();
  useEffect(() => {
    // Phones can hand the PDF itself to WhatsApp. It must be ready before the button is pressed.
    const probe = new File([], "a.pdf", { type: "application/pdf" });
    if (!navigator.canShare?.({ files: [probe] })) return;
    fetchPdf(doc.id).then((blob) => setFile(new File([blob], `${doc.number}.pdf`, { type: "application/pdf" })), () => undefined);
  }, [doc.id]);
  const message = `${greeting(doc)}\n\n${summary(doc)} from Meks Media Tech is ready. The total is ${formatNaira(doc.totals.total)}.`;
  const create = async (): Promise<void> => {
    setBusy(true);
    try {
      const result = await api<{ url: string; quotation: Quotation }>(`/quotations/${doc.id}/share`, { method: "POST", body: { days: Number(days) } });
      setLink(result.url);
      onChange(result.quotation);
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  const shareFile = async (): Promise<void> => {
    try {
      await navigator.share({ files: [file!], text: message });
      onClose();
    } catch (error) {
      if ((error as Error).name !== "AbortError") fail(error);
    }
  };
  const number = international(phone);
  return (
    <Modal title="Send on WhatsApp" onClose={onClose}>
      {file && <div class="stack"><button type="button" class="btn primary" onClick={() => void shareFile()}><Icon name="file-text" />Send the PDF file</button><p class="muted">Or send a private link instead:</p></div>}
      <div class="stack">
        <div class="pair">
          <TextField label="Client's WhatsApp number" type="tel" value={phone} onValue={setPhone} hint="Blank lets you choose the chat in WhatsApp." />
          <SelectField label="Link works for" value={days} options={[["7", "7 days"], ["14", "14 days"], ["30", "30 days"], ["60", "60 days"]]} onValue={(v) => { setDays(v); setLink(""); }} />
        </div>
        {!link ? <><p class="muted">Only someone with the link can open the PDF. It is never listed on the website or in search engines, and you can turn it off.</p><footer><button type="button" class="btn" onClick={onClose}>Cancel</button><Busy busy={busy} type="button" onClick={() => void create()}>Create private link</Busy></footer></> : (
          <><div class="copy"><code>{link}</code><button type="button" class="btn small" onClick={() => void navigator.clipboard.writeText(link).then(() => notify("Link copied"), fail)}><Icon name="copy" />Copy</button></div>
            <footer><a class="btn primary" target="_blank" rel="noopener" href={`https://wa.me/${number}?text=${encodeURIComponent(`${message}\n\n${link}`)}`}><Icon name="brand-whatsapp" />Open WhatsApp</a></footer></>
        )}
      </div>
    </Modal>
  );
}

function Email({ doc, onSent, onClose }: { doc: Quotation; onSent: (doc: Quotation) => void; onClose: () => void }): JSX.Element {
  const [form, setForm] = useState({
    to: doc.client_email, subject: `${summary(doc)}`.slice(0, 160),
    message: `${greeting(doc)}\n\nPlease find attached ${summary(doc)}. The total is ${formatNaira(doc.totals.total)}.\n\nReply to this email if you would like to change anything or go ahead.\n\nMeks Media Tech`,
  });
  const [busy, setBusy] = useState(false);
  const { fail, notify } = useFeedback();
  const send = async (event: Event): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    try {
      const saved = await api<Quotation>(`/quotations/${doc.id}/email`, { method: "POST", body: form });
      notify(`Sent to ${form.to}`);
      onSent(saved);
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal title="Send by email" onClose={onClose}>
      <form class="stack" onSubmit={(e) => void send(e)}>
        {!boot.features.email && <p class="notice">Email is off. Add SMTP_EMAIL and SMTP_PASSWORD on the server to turn it on.</p>}
        <TextField label="To" type="email" value={form.to} onValue={(to) => setForm({ ...form, to })} required />
        <TextField label="Subject" value={form.subject} onValue={(subject) => setForm({ ...form, subject })} required maxLength={160} />
        <AreaField label="Message" rows={9} value={form.message} onValue={(message) => setForm({ ...form, message })} required />
        <p class="muted"><Icon name="file-text" /> {doc.number} is attached as a PDF.</p>
        <footer><button type="button" class="btn" onClick={onClose}>Cancel</button><Busy busy={busy} type="submit" disabled={!boot.features.email}><Icon name="send" />Send</Busy></footer>
      </form>
    </Modal>
  );
}
