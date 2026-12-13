export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function formatCurrency(amount: number, currency: string = "INR"): string {
  const curr = (currency || "INR").toUpperCase().trim();
  const num = Number(amount || 0);
  const sign = num < 0 ? "-" : "";
  const absInt = Math.round(Math.abs(num));
  if (curr === "INR" || curr === "₹" || curr === "RS") {
    return `${sign}₹${absInt.toLocaleString("en-IN")}`;
  }
  if (curr === "USD" || curr === "$") {
    return `${sign}$${absInt.toLocaleString("en-US")}`;
  }
  if (curr === "EUR" || curr === "€") {
    return `${sign}€${absInt.toLocaleString("en-US")}`;
  }
  if (curr === "GBP" || curr === "£") {
    return `${sign}£${absInt.toLocaleString("en-US")}`;
  }
  return `${sign}${curr} ${absInt.toLocaleString("en-US")}`;
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("foundstack_token");
}

export function setStoredSession(
  token: string,
  user: any,
  startupId?: string | null
): void {
  if (typeof window === "undefined") return;
  localStorage.setItem("foundstack_token", token);
  localStorage.setItem("foundstack_user", JSON.stringify(user));
  if (startupId) {
    localStorage.setItem("foundstack_startup_id", startupId);
  }
}

export function clearStoredSession(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem("foundstack_token");
  localStorage.removeItem("foundstack_user");
  localStorage.removeItem("foundstack_startup_id");
}

export function getStoredUser(): any | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem("foundstack_user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function getStoredStartupId(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("foundstack_startup_id");
}

export function setStoredStartupId(id: string): void {
  if (typeof window === "undefined") return;
  localStorage.setItem("foundstack_startup_id", id);
}

export async function apiFetch<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };

  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let errorDetail = `HTTP ${res.status}`;
    try {
      const errJson = await res.json();
      if (typeof errJson.detail === "string") {
        errorDetail = errJson.detail;
      } else if (Array.isArray(errJson.detail)) {
        errorDetail = errJson.detail
          .map((e: any) => e.msg || JSON.stringify(e))
          .join("; ");
      }
    } catch {
      // fallback
    }
    const err: any = new Error(errorDetail);
    err.status = res.status;
    throw err;
  }

  return res.json();
}

export async function launchAdityaDemoSession(
  resetDemo: boolean = false
): Promise<{
  startup_id: string;
  user: any;
  workflow: any;
}> {
  const query = resetDemo
    ? "?run_initial_workflow=true&reset=true"
    : "?run_initial_workflow=true";
  const data = await apiFetch(`/demo/seed-aditya${query}`, {
    method: "POST",
  });
  setStoredSession(data.access_token, data.demo_user, data.startup_id);
  return {
    startup_id: data.startup_id,
    user: data.demo_user,
    workflow: data.workflow,
  };
}
