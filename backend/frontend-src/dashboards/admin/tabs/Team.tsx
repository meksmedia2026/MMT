import type { JSX } from "preact";
import { useState } from "preact/hooks";
import { api, useResource } from "../api";
import { ImageField, ImproveWording, Sortable } from "../components/content";
import { useFeedback } from "../components/feedback";
import { AreaField, Busy, EmptyState, Icon, Loader, LoadError, Modal, PageTitle, Pill, TextField, Toggle } from "../components/ui";
import { thumb } from "../format";
import type { TeamMember } from "../types";

export default function Team(): JSX.Element {
  const { data, error, reload, setData } = useResource<TeamMember[]>("/team");
  const [editing, setEditing] = useState<TeamMember | "new" | null>(null);
  const { ask, fail, notify } = useFeedback();
  const remove = async (member: TeamMember): Promise<void> => {
    if (!(await ask({ title: `Remove ${member.name}?`, text: "They will no longer appear on the About page.", action: "Remove", danger: true }))) return;
    try {
      await api(`/team/${member.id}`, { method: "DELETE" });
      notify("Team member removed");
      reload();
    } catch (reason) {
      fail(reason);
    }
  };
  return (
    <>
      <PageTitle title="Team"><button type="button" class="btn primary" onClick={() => setEditing("new")}><Icon name="plus" />Add person</button></PageTitle>
      {error ? <LoadError message={error} retry={reload} /> : !data ? <Loader /> : !data.length ? <EmptyState title="Nobody added yet"><p>People trust a company more when they can see who is coming. The team section appears on the About page once you add someone.</p></EmptyState> : (
        <Sortable items={data} path="/team/order" name={(m) => m.name} onItems={setData}>
          {(m) => (
            <>
              {m.photo ? <img class="thumb" src={thumb(m.photo)} alt="" loading="lazy" /> : <span class="thumb blank"><Icon name="users" /></span>}
              <span class="grow"><strong>{m.name}</strong><small>{m.position}</small></span>
              {!m.published && <Pill tone="draft">Hidden</Pill>}
              <span class="row tight">
                <button type="button" class="icon-btn" aria-label={`Edit ${m.name}`} onClick={() => setEditing(m)}><Icon name="pencil" /></button>
                <button type="button" class="icon-btn" aria-label={`Remove ${m.name}`} onClick={() => void remove(m)}><Icon name="trash-2" /></button>
              </span>
            </>
          )}
        </Sortable>
      )}
      {editing && <Editor member={editing === "new" ? null : editing} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />}
    </>
  );
}

function Editor({ member, onClose, onSaved }: { member: TeamMember | null; onClose: () => void; onSaved: () => void }): JSX.Element {
  const [form, setForm] = useState({ name: member?.name ?? "", position: member?.position ?? "", desc: member?.desc ?? "", photo: member?.photo ?? "", published: member?.published ?? true });
  const [busy, setBusy] = useState(false);
  const { notify, fail } = useFeedback();
  const save = async (event: Event): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    try {
      await api(member ? `/team/${member.id}` : "/team", { method: member ? "PUT" : "POST", body: form });
      notify("Team member saved");
      onSaved();
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal title={member ? `Edit ${member.name}` : "Add a person"} onClose={onClose}>
      <form class="stack" onSubmit={(e) => void save(e)}>
        <div class="pair">
          <TextField label="Name" value={form.name} onValue={(name) => setForm({ ...form, name })} required maxLength={160} />
          <TextField label="Position" value={form.position} onValue={(position) => setForm({ ...form, position })} required maxLength={160} />
        </div>
        <ImageField label="Photo" value={form.photo} title={`${form.name} ${form.position}`.trim()} onValue={(photo) => setForm({ ...form, photo })} />
        <AreaField label="About them" rows={5} value={form.desc} onValue={(desc) => setForm({ ...form, desc })} />
        <ImproveWording text={form.desc} kind="team" onText={(desc) => setForm({ ...form, desc })} />
        <Toggle label="Show on the website" checked={form.published} onChange={(published) => setForm({ ...form, published })} />
        <footer><button type="button" class="btn" onClick={onClose}>Cancel</button><Busy busy={busy} type="submit">Save person</Busy></footer>
      </form>
    </Modal>
  );
}
