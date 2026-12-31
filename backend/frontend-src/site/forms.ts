const MB = 1024 * 1024;
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const PHONE = /^\+?[\d\s\-()]{7,20}$/;

type Field = HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement;
interface Reply {
  detail?: string;
  fields?: Record<string, string>;
}

export function setUpForms(): void {
  const today = new Date();
  const iso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
  document.querySelectorAll<HTMLInputElement>("[data-future]").forEach((input) => (input.min = iso));
  document.querySelectorAll<HTMLFormElement>("[data-form]").forEach(setUpForm);
}

function setUpForm(form: HTMLFormElement): void {
  const button = form.querySelector<HTMLButtonElement>("button[type=submit]")!;
  const progress = form.querySelector<HTMLProgressElement>("[data-progress]");
  const label = button.textContent ?? "";

  form.addEventListener("input", (event) => showError(form, (event.target as Field).name, ""));
  const file = form.querySelector<HTMLInputElement>("input[type=file]");
  file?.addEventListener("change", () => previewFile(form, file));

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (button.disabled) return;
    showFormError(form, "");
    if (!validate(form)) return;
    button.disabled = true;
    button.textContent = button.dataset.busy ?? label;
    if (progress && file?.files?.length) progress.hidden = false;
    try {
      const { status, reply } = await send(form, (done) => progress && (progress.value = done));
      if (status < 300) {
        finish(form);
        return;
      }
      const fields = Object.entries(reply.fields ?? {}).filter(([name]) => showError(form, name, sentence(reply.fields![name])));
      if (fields.length) focusFirstError(form);
      else showFormError(form, reply.detail ?? "That did not go through. Please try again.");
    } catch {
      showFormError(form, "We could not reach the server. Check your connection and try again.");
    } finally {
      button.disabled = false;
      button.textContent = label;
      if (progress) progress.hidden = true;
    }
  });
}

function send(form: HTMLFormElement, onProgress: (percent: number) => void): Promise<{ status: number; reply: Reply }> {
  const data = new FormData(form);
  const attached = data.get("file");
  if (attached instanceof File && !attached.size) data.delete("file");
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    request.open("POST", form.action);
    request.responseType = "json";
    request.upload.onprogress = (e) => e.lengthComputable && onProgress(Math.round((e.loaded / e.total) * 100));
    request.onload = () => resolve({ status: request.status, reply: (request.response as Reply | null) ?? {} });
    request.onerror = () => reject(new Error("network"));
    request.send(data);
  });
}

function validate(form: HTMLFormElement): boolean {
  let valid = true;
  const seen = new Set<string>();
  for (const field of Array.from(form.elements) as Field[]) {
    if (!field.name || seen.has(field.name) || field.name === "website") continue;
    seen.add(field.name);
    const message = problem(form, field);
    showError(form, field.name, message);
    if (message) valid = false;
  }
  if (!valid) focusFirstError(form);
  return valid;
}

function problem(form: HTMLFormElement, field: Field): string {
  if (field.type === "radio") return field.required && !new FormData(form).get(field.name) ? "Choose a rating" : "";
  const value = field.value.trim();
  if (field instanceof HTMLInputElement && field.type === "file") return fileProblem(field);
  if (field.required && !value) return field instanceof HTMLSelectElement ? "Choose one from the list" : "Fill this in";
  if (field.name === "contact" && !EMAIL.test(value) && !PHONE.test(value)) return "Enter a phone number or email address";
  if (field instanceof HTMLTextAreaElement && field.minLength > 0 && value.length < field.minLength)
    return `Write at least ${field.minLength} characters`;
  if (field instanceof HTMLInputElement && field.type === "date" && value && field.min && value < field.min) return "Choose today or a later date";
  return "";
}

function fileProblem(input: HTMLInputElement): string {
  const file = input.files?.[0];
  if (!file) return "";
  const video = file.type.startsWith("video/");
  if (!video && !file.type.startsWith("image/")) return "Choose a photo or a video";
  const limit = Number(video ? input.dataset.videoMb : input.dataset.imageMb);
  return file.size > limit * MB ? `This ${video ? "video" : "photo"} is ${(file.size / MB).toFixed(1)} MB. The limit is ${limit} MB` : "";
}

function previewFile(form: HTMLFormElement, input: HTMLInputElement): void {
  const box = form.querySelector<HTMLElement>("[data-preview]");
  const file = input.files?.[0];
  if (!box) return;
  box.replaceChildren();
  box.hidden = true;
  const message = fileProblem(input);
  showError(form, input.name, message);
  if (!file || message) return;
  const element = document.createElement(file.type.startsWith("video/") ? "video" : "img");
  element.src = URL.createObjectURL(file);
  if (element instanceof HTMLVideoElement) element.controls = true;
  else element.alt = "Preview of your photo";
  box.append(element);
  box.hidden = false;
}

function showError(form: HTMLFormElement, name: string, message: string): boolean {
  const slot = form.querySelector<HTMLElement>(`[data-error="${CSS.escape(name)}"]`);
  if (!slot) return false;
  slot.textContent = message;
  slot.hidden = !message;
  form.querySelectorAll(`[name="${CSS.escape(name)}"]`).forEach((el) => {
    if (message) el.setAttribute("aria-invalid", "true");
    else el.removeAttribute("aria-invalid");
  });
  return true;
}

function showFormError(form: HTMLFormElement, message: string): void {
  const slot = form.querySelector<HTMLElement>("[data-form-error]");
  if (!slot) return;
  slot.textContent = message;
  slot.hidden = !message;
}

function focusFirstError(form: HTMLFormElement): void {
  form.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
}

function sentence(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function finish(form: HTMLFormElement): void {
  const done = document.createElement("div");
  done.className = "done";
  done.setAttribute("role", "status");
  done.tabIndex = -1;
  done.innerHTML = '<svg class="icon" aria-hidden="true"><use href="/static/images/icons.svg#check"></use></svg>';
  const text = document.createElement("p");
  text.textContent = form.dataset.done ?? "Sent.";
  done.append(text);
  form.replaceWith(done);
  done.focus({ preventScroll: true });
  done.scrollIntoView({ block: "center" });
}
