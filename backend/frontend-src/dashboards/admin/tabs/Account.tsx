import type { JSX } from "preact";
import { useState } from "preact/hooks";
import { api, boot, setCsrf, useResource } from "../api";
import { useFeedback } from "../components/feedback";
import { Busy, Icon, Loader, LoadError, Modal, PageTitle, Pill, TextField } from "../components/ui";
import { moment } from "../format";
import type { AdminUser } from "../types";

export default function Account(): JSX.Element {
  return (
    <>
      <PageTitle title="Sign-in and access" />
      <Password />
      <People />
    </>
  );
}

function Password(): JSX.Element {
  const blank = { current_password: "", new_password: "", again: "" };
  const [form, setForm] = useState(blank);
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  const different = form.again !== "" && form.again !== form.new_password;
  const save = async (event: Event): Promise<void> => {
    event.preventDefault();
    if (form.again !== form.new_password) return;
    setBusy(true);
    try {
      const { csrf } = await api<{ csrf: string }>("/password", { method: "POST", body: { current_password: form.current_password, new_password: form.new_password } });
      setCsrf(csrf);
      setForm(blank);
      notify("Password changed. Other devices have been signed out");
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  return (
    <form class="panel" onSubmit={(e) => void save(e)}>
      <header class="panel-head"><h2>Change your password</h2></header>
      <div class="stack">
        <TextField label="Current password" type="password" autocomplete="current-password" value={form.current_password} onValue={(v) => setForm({ ...form, current_password: v })} required />
        <div class="pair">
          <TextField label="New password" type="password" autocomplete="new-password" minLength={10} value={form.new_password} onValue={(v) => setForm({ ...form, new_password: v })} required hint="At least 10 characters." />
          <TextField label="New password again" type="password" autocomplete="new-password" value={form.again} onValue={(v) => setForm({ ...form, again: v })} required error={different ? "The two passwords are different" : undefined} />
        </div>
        <footer><Busy busy={busy} type="submit" disabled={different}>Change password</Busy></footer>
      </div>
    </form>
  );
}

function People(): JSX.Element {
  const { data, error, reload } = useResource<AdminUser[]>("/admins");
  const [adding, setAdding] = useState(false);
  const { ask, notify, fail } = useFeedback();
  const owner = boot.admin.role === "owner";
  const remove = async (person: AdminUser): Promise<void> => {
    if (!(await ask({ title: `Remove access for ${person.name}?`, text: "They are signed out straight away.", action: "Remove", danger: true }))) return;
    try {
      await api(`/admins/${person.id}`, { method: "DELETE" });
      notify("Access removed");
      reload();
    } catch (reason) {
      fail(reason);
    }
  };
  if (error) return <LoadError message={error} retry={reload} />;
  if (!data) return <Loader />;
  return (
    <section class="panel">
      <header class="panel-head"><h2>People with access</h2>{owner && <button type="button" class="btn small" onClick={() => setAdding(true)}><Icon name="plus" />Add person</button>}</header>
      <ul class="rows flat">{data.map((p) => (
        <li key={p.id}><span class="grow"><strong>{p.name}</strong><small>{p.email}{p.last_login_at && `, last signed in ${moment(p.last_login_at)}`}</small></span><Pill tone="read">{p.role === "owner" ? "Owner" : "Editor"}</Pill>
          {owner && p.role !== "owner" && <button type="button" class="icon-btn" aria-label={`Remove ${p.name}`} onClick={() => void remove(p)}><Icon name="trash-2" /></button>}</li>
      ))}</ul>
      {adding && <AddPerson onClose={() => setAdding(false)} onSaved={() => { setAdding(false); reload(); }} />}
    </section>
  );
}

function AddPerson({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }): JSX.Element {
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  const save = async (event: Event): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    try {
      await api("/admins", { method: "POST", body: form });
      notify(`${form.name} can now sign in`);
      onSaved();
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal title="Add a person" onClose={onClose}>
      <form class="stack" onSubmit={(e) => void save(e)}>
        <p class="muted">Editors can do everything except add or remove people.</p>
        <TextField label="Name" value={form.name} onValue={(name) => setForm({ ...form, name })} required />
        <TextField label="Email" type="email" value={form.email} onValue={(email) => setForm({ ...form, email })} required />
        <TextField label="First password" type="password" autocomplete="new-password" minLength={10} value={form.password} onValue={(password) => setForm({ ...form, password })} required hint="At least 10 characters. They can change it after signing in." />
        <footer><button type="button" class="btn" onClick={onClose}>Cancel</button><Busy busy={busy} type="submit">Give access</Busy></footer>
      </form>
    </Modal>
  );
}
