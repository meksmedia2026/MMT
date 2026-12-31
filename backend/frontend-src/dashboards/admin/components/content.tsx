import type { ComponentChildren, JSX } from "preact";
import { useId, useState } from "preact/hooks";
import { api, boot, upload } from "../api";
import { thumb } from "../format";
import { useFeedback } from "./feedback";
import { Busy, Icon } from "./ui";

/** Pictures supplied with the website, usable as service covers. */
const BUNDLED = ["solar-panel-installation", "inverter-battery-installation", "cctv-camera-installation", "dstv-satellite-dish-installation", "gotv-installation", "electrical-wiring-distribution-board"].map(
  (name) => `/static/images/services/${name}-meks-media-tech-nigeria-1536.webp`,
);

interface ImageFieldProps {
  label: string;
  value: string;
  title: string;
  onValue: (url: string) => void;
  hint?: string;
  library?: boolean;
  /** Shown while nothing is uploaded, because the website uses it in that case. */
  fallback?: string;
}
export function ImageField({ label, value, title, onValue, hint, library, fallback }: ImageFieldProps): JSX.Element {
  const id = useId();
  const [progress, setProgress] = useState<number | null>(null);
  const [open, setOpen] = useState(false);
  const { fail } = useFeedback();
  const send = async (input: HTMLInputElement): Promise<void> => {
    const file = input.files?.[0];
    if (!file) return;
    setProgress(0);
    try {
      const { url } = await upload<{ url: string }>("/uploads", { file, title: title || label }, setProgress);
      onValue(url);
      setOpen(false);
    } catch (error) {
      fail(error);
    } finally {
      input.value = "";
      setProgress(null);
    }
  };
  return (
    <div class="field">
      <span class="label" id={`${id}-label`}>{label}</span>
      <div class="image-field">
        {value || fallback ? <img src={value ? thumb(value) : fallback} alt={`${label} preview`} class={fallback ? "neutral" : undefined} /> : <span class="image-empty"><Icon name="image" /></span>}
        <div class="stack">
          <div class="row">
            <label class={`btn small${progress !== null || !boot.features.uploads ? " disabled" : ""}`}>
              <Icon name="upload" />{progress === null ? (value ? "Replace" : "Upload") : `${progress}%`}
              <input class="sr" type="file" accept="image/*" aria-labelledby={`${id}-label`} disabled={progress !== null || !boot.features.uploads} onChange={(e) => void send(e.currentTarget)} />
            </label>
            {library && <button type="button" class="btn small" aria-expanded={open} onClick={() => setOpen(!open)}>Choose a stock photo</button>}
            {value && <button type="button" class="btn small" onClick={() => onValue("")}>Remove</button>}
          </div>
          <p class="hint">{boot.features.uploads ? (hint ?? "JPG, PNG, WebP or HEIC, up to 10 MB.") : "Uploads are off. Add CLOUDINARY_URL on the server."}</p>
        </div>
      </div>
      {open && (
        <div class="library">
          {BUNDLED.map((url) => (
            <button type="button" key={url} aria-label={url.split("/").pop()!.replace(/-meks.*/, "").replaceAll("-", " ")} aria-pressed={url === value} onClick={() => { onValue(url); setOpen(false); }}>
              <img src={thumb(url)} alt="" loading="lazy" />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

export function ImproveWording({ text, kind, onText }: { text: string; kind: string; onText: (text: string) => void }): JSX.Element | null {
  const [busy, setBusy] = useState(false);
  const [before, setBefore] = useState<string | null>(null);
  const { fail } = useFeedback();
  if (!boot.features.wording) return null;
  const run = async (): Promise<void> => {
    setBusy(true);
    try {
      const result = await api<{ text: string }>("/improve-wording", { method: "POST", body: { text, kind } });
      setBefore(text);
      onText(result.text);
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div class="row tight">
      <Busy busy={busy} type="button" class="btn small" disabled={!text.trim()} onClick={() => void run()}><Icon name="sparkles" />Suggest better wording</Busy>
      {before !== null && <button type="button" class="btn small" onClick={() => { onText(before); setBefore(null); }}>Undo</button>}
    </div>
  );
}

interface SortableProps<T> {
  items: T[];
  path: string;
  name: (item: T) => string;
  onItems: (items: T[]) => void;
  children: (item: T) => ComponentChildren;
}
/** Rows with move up and down buttons. The new order is saved straight away. */
export function Sortable<T extends { id: string }>({ items, path, name, onItems, children }: SortableProps<T>): JSX.Element {
  const { fail } = useFeedback();
  const move = async (index: number, by: number): Promise<void> => {
    const next = [...items];
    const [item] = next.splice(index, 1);
    next.splice(index + by, 0, item!);
    onItems(next);
    try {
      await api(path, { method: "PUT", body: { ids: next.map((i) => i.id) } });
    } catch (error) {
      onItems(items);
      fail(error);
    }
  };
  return (
    <ul class="rows">
      {items.map((item, index) => (
        <li key={item.id}>
          <span class="movers">
            <button type="button" class="icon-btn" aria-label={`Move ${name(item)} up`} disabled={index === 0} onClick={() => void move(index, -1)}><Icon name="arrow-up" /></button>
            <button type="button" class="icon-btn" aria-label={`Move ${name(item)} down`} disabled={index === items.length - 1} onClick={() => void move(index, 1)}><Icon name="arrow-down" /></button>
          </span>
          {children(item)}
        </li>
      ))}
    </ul>
  );
}
