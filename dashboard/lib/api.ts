const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json();
}

// --- Contents ---

export interface Content {
  id: string;
  platform: string;
  content_type: string;
  title: string;
  body: string;
  media_paths: string[] | null;
  metadata: Record<string, unknown> | null;
  status: string;
  created_at: string | null;
  published_at: string | null;
  published_url: string | null;
}

export function fetchContents(params?: {
  platform?: string;
  status?: string;
  limit?: number;
}) {
  const sp = new URLSearchParams();
  if (params?.platform) sp.set("platform", params.platform);
  if (params?.status) sp.set("status", params.status);
  if (params?.limit) sp.set("limit", String(params.limit));
  const qs = sp.toString();
  return request<Content[]>(`/api/contents${qs ? `?${qs}` : ""}`);
}

export function fetchContent(id: string) {
  return request<Content>(`/api/contents/${id}`);
}

export function generateContent(body: {
  platform: string;
  content_type: string;
  extra_data?: Record<string, unknown>;
}) {
  return request<Content>("/api/contents/generate", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function updateContent(
  id: string,
  body: { title?: string; body?: string; metadata?: Record<string, unknown> }
) {
  return request<Content>(`/api/contents/${id}`, {
    method: "PUT",
    body: JSON.stringify(body),
  });
}

export function approveContent(id: string) {
  return request<Content>(`/api/contents/${id}/approve`, { method: "POST" });
}

export function rejectContent(id: string) {
  return request<Content>(`/api/contents/${id}/reject`, { method: "POST" });
}

export function publishContent(id: string) {
  return request<Content>(`/api/contents/${id}/publish`, { method: "POST" });
}

// --- Dashboard ---

export interface DashboardStats {
  total_contents: number;
  by_status: Record<string, number>;
  by_platform: Record<string, number>;
}

export interface TaskLog {
  id: string;
  content_id: string | null;
  agent: string;
  action: string;
  status: string;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export function fetchStats() {
  return request<DashboardStats>("/api/dashboard/stats");
}

export function fetchTasks(limit = 20) {
  return request<TaskLog[]>(`/api/dashboard/tasks?limit=${limit}`);
}

export function fetchErrors(limit = 20) {
  return request<TaskLog[]>(`/api/dashboard/errors?limit=${limit}`);
}

// --- Schedules ---

export interface Schedule {
  id: string;
  platform: string;
  content_type: string;
  cron_expression: string;
  is_active: boolean;
  last_run_at: string | null;
  next_run_at: string | null;
}

export interface ScheduleJob {
  id: string;
  next_run: string | null;
  trigger: string;
}

export function fetchSchedules() {
  return request<Schedule[]>("/api/schedules");
}

export function createSchedule(body: {
  platform: string;
  content_type: string;
  cron_expression: string;
  is_active?: boolean;
}) {
  return request<Schedule>("/api/schedules", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function updateSchedule(
  id: string,
  body: { cron_expression?: string; is_active?: boolean }
) {
  return request<Schedule>(`/api/schedules/${id}`, {
    method: "PUT",
    body: JSON.stringify(body),
  });
}

export function deleteSchedule(id: string) {
  return request<{ status: string }>(`/api/schedules/${id}`, {
    method: "DELETE",
  });
}

export function fetchScheduleJobs() {
  return request<ScheduleJob[]>("/api/schedules/jobs");
}

// --- Shop ---

export interface ShopConfig {
  shop: Record<string, unknown>;
  tone: Record<string, unknown>;
  schedule: Record<string, unknown>;
}

export function fetchShopConfig() {
  return request<ShopConfig>("/api/shop");
}

export function updateShopInfo(data: Record<string, unknown>) {
  return request<{ status: string; shop: Record<string, unknown> }>(
    "/api/shop",
    { method: "PUT", body: JSON.stringify(data) }
  );
}

export function updateTone(data: Record<string, unknown>) {
  return request<{ status: string; tone: Record<string, unknown> }>(
    "/api/shop/tone",
    { method: "PUT", body: JSON.stringify(data) }
  );
}

export function addService(service: Record<string, unknown>) {
  return request<{ status: string; services: Record<string, unknown>[] }>(
    "/api/shop/services",
    { method: "POST", body: JSON.stringify(service) }
  );
}
