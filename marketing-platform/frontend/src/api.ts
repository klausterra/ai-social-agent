import { getIdToken } from "./auth";

async function apiFetch(path: string, options: RequestInit = {}) {
  const token = await getIdToken();
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  return res.json();
}

export const api = {
  stats: () => apiFetch("/api/stats"),
  posts: (limit = 50) => apiFetch(`/api/posts?limit=${limit}`),
  config: () => apiFetch("/api/config"),
  updateConfig: (body: Record<string, string>) =>
    apiFetch("/api/config", { method: "PUT", body: JSON.stringify(body) }),
  trigger: () => apiFetch("/api/trigger", { method: "POST" }),
  runs: () => apiFetch("/api/runs"),
  executions: () => apiFetch("/api/n8n/executions"),
};

export type Post = {
  id: number;
  created_at: string;
  news_title?: string;
  news_summary?: string;
  source_url?: string;
  instagram_text?: string;
  linkedin_text?: string;
  image_url?: string;
  instagram_post_id?: string;
  linkedin_post_id?: string;
  status: string;
  error?: string;
};
