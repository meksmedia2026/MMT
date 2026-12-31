import type { JSX } from "preact";
import { useId, useRef, useState } from "preact/hooks";
import { formatNaira } from "../../money";
import type { Material } from "../../types";

interface Props {
  value: string;
  materials: Material[];
  invalid: boolean;
  label: string;
  onValue: (value: string) => void;
  onPick: (material: Material) => void;
}
/** Free text with matches from the price list. Arrow keys and Enter work as in any search box. */
export function MaterialPicker({ value, materials, invalid, label, onValue, onPick }: Props): JSX.Element {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const input = useRef<HTMLInputElement>(null);
  const words = value.toLowerCase().split(/\s+/).filter(Boolean);
  const matches = open ? materials.filter((m) => words.every((w) => `${m.name} ${m.category} ${m.description}`.toLowerCase().includes(w))).slice(0, 8) : [];
  const showing = matches.length > 0 && !(matches.length === 1 && matches[0]!.name === value);
  const pick = (material: Material): void => {
    onPick(material);
    setOpen(false);
    setActive(-1);
  };
  const keys = (event: KeyboardEvent): void => {
    if (event.key === "Escape" && showing) { event.stopPropagation(); setOpen(false); }
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!open) return setOpen(true);
      setActive((i) => (i + (event.key === "ArrowDown" ? 1 : -1) + matches.length) % Math.max(1, matches.length));
    }
    if (event.key === "Enter") {
      event.preventDefault();
      if (showing && active >= 0) pick(matches[active]!);
      else setOpen(false);
    }
  };
  return (
    <div class="picker">
      <input ref={input} type="text" role="combobox" autocomplete="off" aria-label={label} aria-expanded={showing} aria-controls={`${id}-list`} aria-invalid={invalid || undefined}
        aria-activedescendant={showing && active >= 0 ? `${id}-${active}` : undefined} value={value} maxLength={600} placeholder="Material or work"
        onInput={(e) => { onValue(e.currentTarget.value); setOpen(true); setActive(-1); }} onFocus={() => setOpen(true)} onBlur={() => setOpen(false)} onKeyDown={keys} />
      {showing && <ul id={`${id}-list`} role="listbox" aria-label="Price list">{matches.map((m, i) => (
        <li key={m.id} id={`${id}-${i}`} role="option" aria-selected={i === active} onMouseDown={(e) => { e.preventDefault(); pick(m); }}><span><strong>{m.name}</strong><small>{m.category}</small></span><span>{formatNaira(m.price)}<small>per {m.unit}</small></span></li>
      ))}</ul>}
    </div>
  );
}
