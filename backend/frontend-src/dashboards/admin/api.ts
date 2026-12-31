import { useCallback, useEffect, useRef, useState } from "preact/hooks";
import type { Bootstrap, Brand } from "./types";

export const boot = JSON.parse(document.getElementById("bootstrap")!.textContent!) as Bootstrap;
let csrf = boot.csrf;

const watchers = new Set<(brand: Brand) => void>();
/** The logo in use. Every place that shows it updates when it changes. */
export function useBrand(): Brand {
  const [brand, setBrand] = useState(boot.brand);
  useEffect(() => {
    setBrand(boot.brand);
    watchers.add(setBrand);
    return () => void watchers.delete(setBrand);
  }, []);
  return brand;
}
export async function reloadBrand(): Promise<void> {
  boot.brand = await api<Brand>("/brand");
  document.querySelector<HTMLLinkElement>('link[rel="icon"]')!.href = boot.brand.icon;
  watchers.forEach((update) => update(boot.brand));
}

export const setCsrf = (value: string): void => void (csrf = value);

export class ApiError extends Error {
  constructor(message: string, readonly status: number, readonly fields: Record<string, string> = {}) {
    super(message);
  }
}

interface Options {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  signal?: AbortSignal;
}

export async function api<T>(path: string, { method = "GET", body, signal }: Options = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/admin${path}`, {
      method,
      signal,
      headers: { "X-CSRF-Token": csrf, ...(body === undefined ? {} : { "Content-Type": "application/json" }) },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (error) {
    if ((error as Error).name === "AbortError") throw error;
    throw new ApiError("We could not reach the server. Check your connection and try again.", 0);
  }
  return finish<T>(response.status, await response.json().catch(() => ({})));
}

function finish<T>(status: number, data: unknown): T {
  if (status === 401) {
    location.href = "/login";
    throw new ApiError("Please sign in again", 401);
  }
  if (status >= 400 || status === 0) {
    const { detail, fields } = data as { detail?: string; fields?: Record<string, string> };
    const text = detail ?? "Something went wrong. Please try again.";
    throw new ApiError(text.charAt(0).toUpperCase() + text.slice(1), status, fields);
  }
  return data as T;
}

/** Sends a file with other form values and reports progress from 0 to 100. */
export function upload<T>(path: string, values: Record<string, string | boolean | File>, onProgress?: (percent: number) => void): Promise<T> {
  const form = new FormData();
  Object.entries(values).forEach(([key, value]) => form.append(key, value instanceof File ? value : String(value)));
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    request.open("POST", `/api/admin${path}`);
    request.setRequestHeader("X-CSRF-Token", csrf);
    request.responseType = "json";
    request.upload.onprogress = (e) => e.lengthComputable && onProgress?.(Math.round((e.loaded / e.total) * 100));
    request.onerror = () => reject(new ApiError("The connection dropped during the upload. Please try again.", 0));
    request.onload = () => {
      try {
        resolve(finish<T>(request.status, request.response ?? {}));
      } catch (error) {
        reject(error);
      }
    };
    request.send(form);
  });
}

export async function fetchPdf(id: string): Promise<Blob> {
  const response = await fetch(`/api/admin/quotations/${id}/pdf`);
  if (!response.ok) return finish<Blob>(response.status, await response.json().catch(() => ({})));
  return response.blob();
}

export interface Resource<T> {
  data: T | undefined;
  error: string;
  loading: boolean;
  reload: () => void;
  setData: (update: T | ((current: T) => T)) => void;
}

/** Loads a path, cancels stale requests and keeps the previous result visible while refreshing. */
export function useResource<T>(path: string | null): Resource<T> {
  const [data, setState] = useState<T>();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(path !== null);
  const [version, setVersion] = useState(0);
  const mounted = useRef(true);
  useEffect(() => () => void (mounted.current = false), []);
  useEffect(() => {
    if (path === null) return;
    const controller = new AbortController();
    setLoading(true);
    setError("");
    api<T>(path, { signal: controller.signal })
      .then((result) => {
        setState(() => result);
        setLoading(false);
      })
      .catch((reason: Error) => {
        if (controller.signal.aborted) return;
        setError(reason.message);
        setLoading(false);
      });
    return () => controller.abort();
  }, [path, version]);
  const reload = useCallback(() => setVersion((v) => v + 1), []);
  const setData = useCallback(
    (update: T | ((current: T) => T)) =>
      setState((current) => (typeof update === "function" ? (update as (c: T) => T)(current as T) : update)),
    [],
  );
  return { data, error, loading, reload, setData };
}
