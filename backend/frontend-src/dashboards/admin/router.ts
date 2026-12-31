import { useEffect, useState } from "preact/hooks";

export interface Route {
  path: string[];
  query: URLSearchParams;
}

const read = (): Route => {
  const [path = "", query = ""] = location.hash.replace(/^#\/?/, "").split("?");
  return { path: path.split("/").filter(Boolean), query: new URLSearchParams(query) };
};

let guard: (() => boolean) | null = null;
/** While set, leaving the current screen asks for confirmation. */
export const setGuard = (next: (() => boolean) | null): void => void (guard = next);

export const go = (to: string): void => void (location.hash = `#/${to}`);
export const replaceQuery = (to: string): void => {
  history.replaceState(null, "", `#/${to}`);
  window.dispatchEvent(new Event("mmt:route"));
};

export function useRoute(): Route {
  const [route, setRoute] = useState(read);
  useEffect(() => {
    let current = location.hash;
    let restoring = false;
    const update = (): void => {
      if (restoring) {
        restoring = false;
        return;
      }
      if (guard && !guard()) {
        restoring = true;
        location.hash = current;
        return;
      }
      guard = null;
      current = location.hash;
      setRoute(read());
    };
    const quiet = (): void => {
      current = location.hash;
      setRoute(read());
    };
    window.addEventListener("hashchange", update);
    window.addEventListener("mmt:route", quiet);
    return () => {
      window.removeEventListener("hashchange", update);
      window.removeEventListener("mmt:route", quiet);
    };
  }, []);
  return route;
}

export function useDebounced<T>(value: T, delay = 220): T {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);
  return settled;
}
