import { render } from "preact";
import "./admin.css";
import { AdminApp } from "./AdminApp";

const root = document.getElementById("app")!;
root.replaceChildren();
render(<AdminApp />, root);
