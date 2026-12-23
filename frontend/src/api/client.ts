export type Role = "patient" | "doctor" | "admin";
export type Principal = { role: Role; name: string; email: string };
export type Session = {
  user: Principal | null;
  csrf: string;
  requires_2fa?: boolean;
  can_refresh?: boolean;
};
export type Row = Record<string, any>;
let csrfToken = "";
export const base = import.meta.env.VITE_API_BASE?.replace(/\/$/, "") || "";
export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}
let refreshInFlight: Promise<unknown> | null = null;
export async function api<T = Row>(
  path: string,
  options: RequestInit = {},
  retried = false,
): Promise<T> {
  if (
    options.method &&
    !["GET", "HEAD", "OPTIONS"].includes(options.method.toUpperCase()) &&
    !csrfToken
  ) {
    await api<Session>("/api/v1/web/session/");
  }
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData))
    headers.set("Content-Type", "application/json");
  if (csrfToken) headers.set("X-CSRFToken", csrfToken);
  const response = await fetch(base + path, {
    ...options,
    headers,
    credentials: "include",
    cache: "no-store",
  });
  if (
    response.status === 401 &&
    !retried &&
    !path.startsWith("/api/v1/web/login/") &&
    !path.startsWith("/api/v1/web/refresh/") &&
    !path.startsWith("/api/v1/web/verify/")
  ) {
    try {
      if (!refreshInFlight)
        refreshInFlight = api(
          "/api/v1/web/refresh/",
          { method: "POST" },
          true,
        ).finally(() => {
          refreshInFlight = null;
        });
      await refreshInFlight;
      return api<T>(path, options, true);
    } catch {
      /* Show the original authentication error. */
    }
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    let message = data?.detail || data?.error;
    if (!message && data && typeof data === "object")
      message = Object.entries(data)
        .map(([key, value]) => key + ": " + String(value))
        .join(" · ");
    throw new ApiError(
      typeof message === "string"
        ? message
        : "Request failed. Please try again.",
      response.status,
    );
  }
  if (data?.csrf) csrfToken = data.csrf;
  return data;
}
export const web = (path: string) => "/api/v1/web/" + path.replace(/^\//, "");
export const rest = (path: string) => "/api/v1/" + path.replace(/^\//, "");
export const ai = (path: string) => "/api/v1/ai/" + path.replace(/^\//, "");
export const send = (path: string, data: unknown, method = "POST") =>
  api(path, { method, body: JSON.stringify(data) });
export function rows(payload: any): Row[] {
  return Array.isArray(payload)
    ? payload
    : Array.isArray(payload?.results)
      ? payload.results
      : [];
}
export function legacy(path: string) {
  return base + path;
}
