import { supabase } from "./supabase";

export function getApiBaseUrl(): string {
  if (typeof window !== "undefined" && window.location.hostname.endsWith("vercel.app")) {
    return "";
  }
  return import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const baseUrl = getApiBaseUrl();
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }

  if (!headers.has("Authorization") && supabase) {
    const {
      data: { session },
    } = await supabase.auth.getSession();
    if (session?.access_token) {
      headers.set("Authorization", `Bearer ${session.access_token}`);
    }
  }

  let response: Response;
  try {
    response = await fetch(`${baseUrl}${path}`, {
      ...options,
      headers,
    });
  } catch {
    // Retry once after 3s in case Render free-tier instance is waking from sleep
    await new Promise((r) => setTimeout(r, 3000));
    response = await fetch(`${baseUrl}${path}`, {
      ...options,
      headers,
    });
  }

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed with status ${response.status}`);
  }

  return response.json() as Promise<T>;
}
