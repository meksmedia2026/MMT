import type { ButtonHTMLAttributes, ComponentChildren, InputHTMLAttributes, JSX } from "preact";
import { useEffect, useId, useRef, useState } from "preact/hooks";
import { boot } from "../api";

export function Icon({ name, class: cls = "" }: { name: string; class?: string }): JSX.Element {
  return (
    <svg class={`icon ${cls}`} aria-hidden="true">
      <use href={`/static/images/icons.svg#${name}`} />
    </svg>
  );
}

export function Loader({ full = false }: { full?: boolean }): JSX.Element {
  return (
    <div class={`loader${full ? " full" : ""}`} role="status" aria-label="Loading">
      <img src={boot.brand.icon} alt="" width="52" height="52" />
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ComponentChildren }): JSX.Element {
  return (
    <div class="empty">
      <h3>{title}</h3>
      {children}
    </div>
  );
}

export function LoadError({ message, retry }: { message: string; retry: () => void }): JSX.Element {
  return (
    <div class="empty" role="alert">
      <h3>This did not load</h3>
      <p>{message}</p>
      <button type="button" class="btn" onClick={retry}>Try again</button>
    </div>
  );
}

export function PageTitle({ title, children, back }: { title: string; children?: ComponentChildren; back?: string }): JSX.Element {
  return (
    <header class="page-title">
      <div>
        {back && <a class="back" href={back}><Icon name="arrow-left" />Back</a>}
        <h1>{title}</h1>
      </div>
      {children && <div class="row">{children}</div>}
    </header>
  );
}

interface FieldProps {
  label: string;
  hint?: ComponentChildren;
  error?: string;
  children: (id: string, describedBy: string | undefined) => ComponentChildren;
}
export function Field({ label, hint, error, children }: FieldProps): JSX.Element {
  const id = useId();
  const described = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(" ") || undefined;
  return (
    <div class={`field${error ? " invalid" : ""}`}>
      <label for={id}>{label}</label>
      {children(id, described)}
      {hint && <p class="hint" id={`${id}-hint`}>{hint}</p>}
      {error && <p class="error" id={`${id}-error`} role="alert">{error}</p>}
    </div>
  );
}

interface InputProps {
  label: string;
  value: string;
  onValue: (value: string) => void;
  hint?: ComponentChildren;
  error?: string;
  type?: "text" | "email" | "tel" | "url" | "date" | "number" | "password";
  required?: boolean;
  minLength?: number;
  maxLength?: number;
  min?: string | number;
  max?: string | number;
  list?: string;
  inputMode?: "decimal" | "numeric";
  autocomplete?: "current-password" | "new-password";
}
export function TextField({ label, value, onValue, hint, error, ...rest }: InputProps): JSX.Element {
  return (
    <Field label={label} hint={hint} error={error}>
      {(id, described) => (
        // Preact types each input kind separately; one shared field needs the general type.
        <input {...({ ...rest, id, value, "aria-describedby": described, "aria-invalid": error ? true : undefined, onInput: (e: Event) => onValue((e.currentTarget as HTMLInputElement).value) } as InputHTMLAttributes<HTMLInputElement>)} />
      )}
    </Field>
  );
}

interface AreaProps {
  label: string;
  value: string;
  onValue: (value: string) => void;
  rows?: number;
  hint?: ComponentChildren;
  error?: string;
  required?: boolean;
  maxLength?: number;
}
export function AreaField({ label, value, onValue, hint, error, rows = 4, ...rest }: AreaProps): JSX.Element {
  return (
    <Field label={label} hint={hint} error={error}>
      {(id, described) => (
        <textarea {...rest} id={id} rows={rows} value={value} aria-describedby={described} aria-invalid={error ? true : undefined} onInput={(e) => onValue(e.currentTarget.value)} />
      )}
    </Field>
  );
}

interface SelectProps {
  label: string;
  value: string;
  options: [value: string, label: string][];
  onValue: (value: string) => void;
  hint?: string;
  error?: string;
}
export function SelectField({ label, value, options, onValue, hint, error }: SelectProps): JSX.Element {
  return (
    <Field label={label} hint={hint} error={error}>
      {(id, described) => (
        <select id={id} value={value} aria-describedby={described} onChange={(e) => onValue(e.currentTarget.value)}>
          {options.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
        </select>
      )}
    </Field>
  );
}

export function Toggle({ label, checked, onChange, hint }: { label: string; checked: boolean; onChange: (on: boolean) => void; hint?: string }): JSX.Element {
  return (
    <label class="toggle">
      <input type="checkbox" role="switch" checked={checked} onChange={(e) => onChange(e.currentTarget.checked)} />
      <span class="track" aria-hidden="true" />
      <span><strong>{label}</strong>{hint && <small>{hint}</small>}</span>
    </label>
  );
}

/** One value per line, kept as a list. */
export function LinesField({ label, values, onValues, hint, rows = 4 }: { label: string; values: string[]; onValues: (v: string[]) => void; hint?: string; rows?: number }): JSX.Element {
  const [text, setText] = useState(values.join("\n"));
  return (
    <AreaField label={label} hint={hint ?? "One per line"} rows={rows} value={text} onValue={(value) => {
      setText(value);
      onValues(value.split("\n").map((v) => v.trim()).filter(Boolean));
    }} />
  );
}

export function Busy({ busy, children, class: cls = "btn primary", ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { busy: boolean; class?: string }): JSX.Element {
  return (
    <button {...rest} class={cls} disabled={busy || rest.disabled} aria-busy={busy}>
      {busy && <span class="spinner" aria-hidden="true" />}
      {children}
    </button>
  );
}

export function Pill({ tone, children }: { tone: string; children: ComponentChildren }): JSX.Element {
  return <span class={`pill ${tone}`}>{children}</span>;
}

interface ModalProps {
  title: string;
  onClose: () => void;
  children: ComponentChildren;
  wide?: boolean;
}
export function Modal({ title, onClose, children, wide }: ModalProps): JSX.Element {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return (
    <dialog ref={ref} class={`modal${wide ? " wide" : ""}`} aria-labelledby={id} onCancel={(e) => { e.preventDefault(); onClose(); }}>
      <header><h2 id={id}>{title}</h2><button type="button" class="icon-btn" aria-label="Close" onClick={onClose}><Icon name="x" /></button></header>
      {children}
    </dialog>
  );
}

export function Pager({ page, size, total, onPage }: { page: number; size: number; total: number; onPage: (page: number) => void }): JSX.Element | null {
  const pages = Math.ceil(total / size);
  if (pages < 2) return null;
  return (
    <nav class="pager" aria-label="Pages">
      <button type="button" class="btn small" disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</button>
      <span>Page {page} of {pages}</span>
      <button type="button" class="btn small" disabled={page >= pages} onClick={() => onPage(page + 1)}>Next</button>
    </nav>
  );
}
