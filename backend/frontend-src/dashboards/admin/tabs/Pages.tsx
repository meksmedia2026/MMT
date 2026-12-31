import type { JSX } from "preact";
import { useEffect, useState } from "preact/hooks";
import type { TabProps } from "../AdminApp";
import { api, useResource } from "../api";
import { ImageField, ImproveWording } from "../components/content";
import { useFeedback } from "../components/feedback";
import { AreaField, Busy, Icon, Loader, LoadError, PageTitle, TextField } from "../components/ui";
import { moment } from "../format";
import { setGuard } from "../router";
import type { PageContent, PageField, PageValue } from "../types";

export default function Pages({ route }: TabProps): JSX.Element {
  const { data, error, reload } = useResource<PageContent[]>("/pages");
  if (error) return <LoadError message={error} retry={reload} />;
  if (!data) return <Loader />;
  const page = data.find((p) => p.key === route.path[1]) ?? data[0]!;
  return (
    <>
      <PageTitle title="Page text"><a class="btn" href={page.path} target="_blank" rel="noopener"><Icon name="external-link" />View page</a></PageTitle>
      <nav class="tabs" aria-label="Pages">{data.map((p) => <a key={p.key} href={`#/pages/${p.key}`} aria-current={p === page ? "page" : undefined}>{p.name}</a>)}</nav>
      <Editor key={`${page.key}-${page.updated_at}`} page={page} onSaved={reload} />
    </>
  );
}

function Editor({ page, onSaved }: { page: PageContent; onSaved: () => void }): JSX.Element {
  const [values, setValues] = useState(page.values);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  useEffect(() => {
    setGuard(dirty ? () => confirm("Leave without saving your changes to this page?") : null);
    return () => setGuard(null);
  }, [dirty]);
  const set = (key: string, value: PageValue): void => {
    setValues((v) => ({ ...v, [key]: value }));
    setDirty(true);
  };
  const save = async (event: Event): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    try {
      await api(`/pages/${page.key}`, { method: "PUT", body: { fields: values } });
      setDirty(false);
      notify(`${page.name} page updated`);
      onSaved();
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  const groups = [...new Set(page.fields.map((f) => f.group))];
  return (
    <form class="stack loose" onSubmit={(e) => void save(e)}>
      {groups.map((group) => (
        <section class="panel" key={group}>
          <header class="panel-head"><h2>{group}</h2></header>
          <div class="stack">{page.fields.filter((f) => f.group === group).map((field) => <Input key={field.key} field={field} value={values[field.key] ?? (field.type === "list" ? [] : "")} onValue={(v) => set(field.key, v)} />)}</div>
        </section>
      ))}
      <div class="save-bar"><span class="muted">{dirty ? "You have unsaved changes" : page.updated_at ? `Last saved ${moment(page.updated_at)}` : ""}</span><Busy busy={busy} type="submit" disabled={!dirty}>Save page</Busy></div>
    </form>
  );
}

function Input({ field, value, onValue }: { field: PageField; value: PageValue; onValue: (value: PageValue) => void }): JSX.Element {
  if (field.type === "list") return <Rows field={field} rows={value as Record<string, string>[]} onRows={onValue} />;
  const text = value as string;
  if (field.type === "image") return <ImageField label={field.label} value={text} title={field.label} onValue={onValue} library />;
  if (field.type === "text") return <TextField label={field.label} value={text} onValue={onValue} hint={field.key === "seo_title" ? `${text.length} characters. ${field.hint}` : field.hint} />;
  return (
    <div class="stack tight">
      <AreaField label={field.label} value={text} onValue={onValue} rows={field.key === "body" ? 18 : 4} hint={field.key === "seo_description" ? `${text.length} characters. ${field.hint}` : field.hint} />
      {!field.key.startsWith("seo") && field.key !== "body" && <ImproveWording text={text} kind="page" onText={onValue} />}
    </div>
  );
}

function Rows({ field, rows, onRows }: { field: PageField; rows: Record<string, string>[]; onRows: (rows: Record<string, string>[]) => void }): JSX.Element {
  const columns = field.columns!;
  const change = (index: number, key: string, value: string): void => onRows(rows.map((r, i) => (i === index ? { ...r, [key]: value } : r)));
  return (
    <fieldset class="field"><legend>{field.label}</legend>
      {field.hint && <p class="hint">{field.hint}</p>}
      <ul class="repeat">{rows.map((row, index) => (
        <li key={index}>{columns.map((c) => <TextField key={c.key} label={c.label} value={row[c.key] ?? ""} onValue={(v) => change(index, c.key, v)} />)}
          <button type="button" class="icon-btn" aria-label={`Remove row ${index + 1}`} onClick={() => onRows(rows.filter((_, i) => i !== index))}><Icon name="trash-2" /></button></li>
      ))}</ul>
      <button type="button" class="btn small" onClick={() => onRows([...rows, Object.fromEntries(columns.map((c) => [c.key, ""]))])}><Icon name="plus" />Add</button>
    </fieldset>
  );
}
