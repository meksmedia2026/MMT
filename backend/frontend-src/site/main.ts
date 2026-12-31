import "./site.css";
import { setUpForms } from "./forms";

function setUpMenu(): void {
  const menu = document.querySelector<HTMLDialogElement>("[data-menu]");
  const open = document.querySelector<HTMLButtonElement>("[data-menu-open]");
  if (!menu || !open) return;
  open.addEventListener("click", () => {
    menu.showModal();
    open.setAttribute("aria-expanded", "true");
    document.documentElement.style.overflow = "hidden";
  });
  menu.querySelector("[data-menu-close]")?.addEventListener("click", () => menu.close());
  menu.addEventListener("close", () => {
    open.setAttribute("aria-expanded", "false");
    document.documentElement.style.overflow = "";
  });
}

setUpMenu();
setUpForms();
