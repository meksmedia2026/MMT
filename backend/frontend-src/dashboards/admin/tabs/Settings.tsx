import type { JSX } from "preact";
import { useState } from "preact/hooks";
import { ApiError, api, reloadBrand, useBrand, useResource } from "../api";
import { ImageField } from "../components/content";
import { useFeedback } from "../components/feedback";
import { AreaField, Busy, LinesField, Loader, LoadError, PageTitle, SelectField, TextField, Toggle } from "../components/ui";
import type { Company, NotificationSettings, QuotationSettings, Settings as Data } from "../types";

export default function Settings(): JSX.Element {
  const { data, error, reload } = useResource<Data>("/settings");
  if (error) return <LoadError message={error} retry={reload} />;
  if (!data) return <Loader />;
  return (
    <>
      <PageTitle title="Company settings" />
      <p class="muted intro">These details appear across the website and on the quotation letterhead. Anything left blank is hidden.</p>
      <CompanyForm value={data.company} states={data.states} />
      <QuotationForm value={data.quotation} />
      <NotificationForm value={data.notifications} />
    </>
  );
}

function useSection<T extends object>(section: string, initial: T) {
  const [form, setForm] = useState(initial);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  const set = (change: Partial<T>): void => setForm((f) => ({ ...f, ...change }));
  const save = async (event: Event): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    setErrors({});
    try {
      setForm(await api<T>(`/settings/${section}`, { method: "PUT", body: form }));
      if (section === "company") await reloadBrand();
      notify("Settings saved");
    } catch (error) {
      if (error instanceof ApiError) setErrors(error.fields);
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  /** Label, value, handler and error for one text setting. */
  const text = (key: keyof T & string, label: string) => ({ label, value: String(form[key] ?? ""), error: errors[key], onValue: (v: string) => set({ [key]: v } as Partial<T>) });
  return { form, set, save, busy, text };
}

function CompanyForm({ value, states }: { value: Company; states: string[] }): JSX.Element {
  const { form, set, save, busy, text } = useSection("company", value);
  const brand = useBrand();
  const areas = new Set(form.service_areas);
  return (
    <form class="panel" onSubmit={(e) => void save(e)}>
      <header class="panel-head"><h2>Company</h2></header>
      <div class="stack">
        <ImageField label="Logo" value={form.logo_url} title={`${form.name} logo`} fallback={brand.logoOnDark} onValue={(logo_url) => set({ logo_url })} hint={brand.temporary && !form.logo_url ? "This is a temporary logo. Upload yours and save to replace it everywhere. A PNG with a clear background works best." : "Used everywhere the logo appears. A PNG with a clear background works best."} />
        <ImageField label="Square icon (optional)" value={form.icon_url} title={`${form.name} icon`} fallback={brand.icon} onValue={(icon_url) => set({ icon_url })} hint="For browser tabs and phone home screens. Made from the logo when you leave it empty." />
        <figure class="brand-preview" aria-label="How the saved logo looks">
          <div class="dark"><img src={brand.logoOnDark} alt="Logo on the black website header" />{!brand.wide && <strong>{brand.name}</strong>}</div>
          <div class="light"><img src={brand.logo} alt="Logo on the white letterhead" />{!brand.wide && <strong>{brand.name}</strong>}</div>
          <figcaption class="hint">Website header and quotation letterhead, as saved.</figcaption>
        </figure>
        <div class="pair"><TextField {...text("name", "Company name")} required /><TextField {...text("short_name", "Short name")} /></div>
        <TextField {...text("tagline", "Tagline")} />
        <AreaField {...text("description", "Company in one or two sentences")} rows={3} />
        <LinesField label="Other names people search for" values={form.alternate_names} onValues={(alternate_names) => set({ alternate_names })} hint="One per line. Tells search engines that these names are all you." />
        <div class="pair"><TextField {...text("phone", "Phone")} type="tel" /><TextField {...text("phone_alt", "Second phone")} type="tel" /></div>
        <div class="pair"><TextField {...text("whatsapp", "WhatsApp number")} type="tel" hint="Include the country code, for example +234." /><TextField {...text("email", "Public email")} type="email" /></div>
        <TextField {...text("street", "Street address")} />
        <div class="pair"><TextField {...text("city", "City or area")} /><SelectField label="State" value={form.state} options={[["", "Choose a state"], ...states.map((s): [string, string] => [s, s])]} onValue={(state) => set({ state })} /></div>
        <AreaField {...text("hours", "Opening hours")} rows={2} />
        <div class="pair"><TextField {...text("registration_number", "CAC registration number")} hint="Printed on quotations as RC." /><TextField {...text("founded_year", "Year founded")} /></div>
        <details class="more"><summary>Social pages</summary><div class="stack">
          <div class="pair"><TextField {...text("facebook", "Facebook")} type="url" /><TextField {...text("instagram", "Instagram")} type="url" /></div>
          <div class="pair"><TextField {...text("tiktok", "TikTok")} type="url" /><TextField {...text("youtube", "YouTube")} type="url" /></div>
          <div class="pair"><TextField {...text("linkedin", "LinkedIn")} type="url" /><TextField {...text("x", "X")} type="url" /></div>
          <TextField {...text("google_business", "Google Business Profile link")} type="url" />
        </div></details>
        <details class="more"><summary>States you serve ({areas.size || "all of Nigeria"})</summary>
          <p class="hint">Tick only the states you really work in. With none ticked, the website says Nigeria.</p>
          <div class="check-grid">{states.map((s) => <label key={s}><input type="checkbox" checked={areas.has(s)} onChange={(e) => set({ service_areas: states.filter((x) => (x === s ? e.currentTarget.checked : areas.has(x))) })} />{s}</label>)}</div>
        </details>
        <details class="more"><summary>Map position and link picture</summary><div class="stack">
          <div class="pair"><TextField {...text("latitude", "Latitude")} inputMode="decimal" /><TextField {...text("longitude", "Longitude")} inputMode="decimal" /></div>
          <TextField {...text("postal_code", "Postal code")} />
          <ImageField label="Picture shown when a link is shared" value={form.share_image_url} title={`${form.name} services`} onValue={(share_image_url) => set({ share_image_url })} hint="1200 by 630 works best." />
        </div></details>
        <footer><Busy busy={busy} type="submit">Save company details</Busy></footer>
      </div>
    </form>
  );
}

function QuotationForm({ value }: { value: QuotationSettings }): JSX.Element {
  const { form, set, save, busy, text } = useSection("quotation", value);
  return (
    <form class="panel" onSubmit={(e) => void save(e)}>
      <header class="panel-head"><h2>Quotation starting values</h2></header>
      <div class="stack">
        <p class="muted">New quotations start with these. You can change them on each document.</p>
        <Toggle label="Add VAT to new quotations" checked={form.vat_enabled} onChange={(vat_enabled) => set({ vat_enabled })} />
        <div class="pair"><TextField {...text("vat_rate", "VAT rate (%)")} inputMode="decimal" /><TextField {...text("validity_days", "Valid for (days)")} type="number" min={1} max={365} onValue={(v) => set({ validity_days: Number(v) })} /></div>
        <div class="pair"><TextField {...text("prefix", "Number prefix")} hint={`Numbers look like ${form.prefix || "MMT"}-${new Date().getFullYear()}-0001.`} /><TextField {...text("tax_id", "Tax identification number")} /></div>
        <AreaField {...text("payment_terms", "Payment terms")} rows={3} />
        <AreaField {...text("warranty", "Warranty")} rows={3} />
        <AreaField {...text("notes", "Notes")} rows={3} />
        <div class="pair"><TextField {...text("signatory_name", "Signed by")} /><TextField {...text("signatory_title", "Their title")} /></div>
        <div class="pair"><TextField {...text("bank_name", "Bank")} /><TextField {...text("account_name", "Account name")} /></div>
        <TextField {...text("account_number", "Account number")} inputMode="numeric" hint="Printed only on quotations where you switch bank details on. Never shown on the website." />
        <footer><Busy busy={busy} type="submit">Save quotation settings</Busy></footer>
      </div>
    </form>
  );
}

function NotificationForm({ value }: { value: NotificationSettings }): JSX.Element {
  const { form, set, save, busy, text } = useSection("notifications", value);
  return (
    <form class="panel" onSubmit={(e) => void save(e)}>
      <header class="panel-head"><h2>Email alerts</h2></header>
      <div class="stack">
        <TextField {...text("recipient", "Send alerts to")} type="email" hint="Blank uses the public email, then the mail account set on the server." />
        <Toggle label="New quote requests" checked={form.notify_quote_requests} onChange={(notify_quote_requests) => set({ notify_quote_requests })} />
        <Toggle label="New messages" checked={form.notify_messages} onChange={(notify_messages) => set({ notify_messages })} />
        <Toggle label="Testimonials waiting for approval" checked={form.notify_testimonials} onChange={(notify_testimonials) => set({ notify_testimonials })} />
        <footer><Busy busy={busy} type="submit">Save alerts</Busy></footer>
      </div>
    </form>
  );
}
