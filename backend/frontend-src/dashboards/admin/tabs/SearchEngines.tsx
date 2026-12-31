import type { JSX } from "preact";
import { useState } from "preact/hooks";
import { api, boot, useResource } from "../api";
import { useFeedback } from "../components/feedback";
import { Busy, Icon, LinesField, Loader, LoadError, PageTitle, TextField, Toggle } from "../components/ui";
import { count, moment } from "../format";
import type { SeoReport, SeoSettings, Settings } from "../types";

const ENGINES: { key: "google_verification" | "bing_verification" | "yandex_verification"; name: string; url: string; tag: string }[] = [
  { key: "google_verification", name: "Google Search Console", url: "https://search.google.com/search-console", tag: "google-site-verification" },
  { key: "bing_verification", name: "Bing Webmaster Tools", url: "https://www.bing.com/webmasters", tag: "msvalidate.01" },
  { key: "yandex_verification", name: "Yandex Webmaster", url: "https://webmaster.yandex.com", tag: "yandex-verification" },
];

/** People often paste the whole meta tag. Keep only its code. */
const code = (value: string): string => (/content=["']([^"']+)["']/.exec(value)?.[1] ?? value).trim();

export default function SearchEngines(): JSX.Element {
  const report = useResource<SeoReport>("/seo");
  const settings = useResource<Settings>("/settings");
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  const submit = async (): Promise<void> => {
    setBusy(true);
    try {
      const result = await api<{ count: number }>("/seo/submit", { method: "POST" });
      notify(`${count(result.count, "page")} sent to Bing and Yandex`);
      report.reload();
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  if (report.error || settings.error) return <LoadError message={report.error || settings.error} retry={() => { report.reload(); settings.reload(); }} />;
  if (!report.data || !settings.data) return <Loader />;
  const weak = report.data.rows.filter((r) => r.issues.length);
  return (
    <>
      <PageTitle title="Search engines" />
      <section class="panel">
        <header class="panel-head"><h2>Your page list</h2></header>
        <p>{count(report.data.pages, "public page")}. Paste this address into Google, Bing and Yandex under “Sitemaps”:</p>
        <div class="copy"><code>{report.data.sitemap}</code><button type="button" class="btn small" onClick={() => void navigator.clipboard.writeText(report.data!.sitemap).then(() => notify("Address copied"), fail)}><Icon name="copy" />Copy</button></div>
        <p class="muted">{boot.features.indexing ? "New and changed pages are also sent to Bing and Yandex as you save them. Google finds changes through the sitemap." : "Automatic updates to Bing and Yandex start once SITE_URL is set to your https address on the server."}</p>
        <div class="row"><Busy busy={busy} type="button" disabled={!boot.features.indexing} onClick={() => void submit()}><Icon name="send" />Send all pages to Bing and Yandex</Busy></div>
        {report.data.submissions.length > 0 && <table class="plain"><tbody>{report.data.submissions.slice(0, 5).map((s) => <tr key={s.id}><td>{moment(s.created_at)}</td><td>{count(s.count, "page")}</td><td>{s.ok ? "Accepted" : s.detail}</td></tr>)}</tbody></table>}
      </section>
      <Verification seo={settings.data.seo} onSaved={settings.reload} />
      <section class="panel">
        <header class="panel-head"><h2>{weak.length ? `${count(weak.length, "page")} could be stronger` : "Every page looks complete"}</h2></header>
        {weak.length ? <ul class="mini">{weak.map((r) => <li key={r.path}><a href={`#/${r.tab}`}><span><strong>{r.name}</strong><small>{r.issues.join(". ")}</small></span><Icon name="arrow-right" /></a></li>)}</ul> : <p class="muted">Titles, descriptions and photo details are all filled in.</p>}
      </section>
    </>
  );
}

function Verification({ seo, onSaved }: { seo: SeoSettings; onSaved: () => void }): JSX.Element {
  const [form, setForm] = useState(seo);
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  const save = async (event: Event): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    try {
      await api("/settings/seo", { method: "PUT", body: form });
      notify("Search settings saved");
      onSaved();
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  return (
    <form class="panel" onSubmit={(e) => void save(e)}>
      <header class="panel-head"><h2>Prove the website is yours</h2></header>
      <div class="stack">
        <p class="muted">Each service gives you a code or a “meta tag”. Paste it here, save, then press Verify on their side.</p>
        {ENGINES.map((e) => <TextField key={e.key} label={e.name} value={form[e.key]} onValue={(v) => setForm({ ...form, [e.key]: code(v) })} hint={<>Meta tag “{e.tag}”. <a href={e.url} target="_blank" rel="noopener">Open {e.name}</a></>} />)}
        <LinesField label="Names and phrases for the home page" values={form.keywords} onValues={(keywords) => setForm({ ...form, keywords })} rows={6} hint="One per line. Bing and Yandex read these lightly and Google ignores them, so page titles and text matter more." />
        <Toggle label="Let AI assistants learn from this website" hint="Lets tools such as ChatGPT and Claude read your public pages." checked={form.allow_ai_crawlers} onChange={(allow_ai_crawlers) => setForm({ ...form, allow_ai_crawlers })} />
        <footer><Busy busy={busy} type="submit">Save search settings</Busy></footer>
      </div>
    </form>
  );
}
