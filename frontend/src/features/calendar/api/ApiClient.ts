export class ApiError extends Error {
  constructor(readonly status: number, message: string) {
    super(message);
  }
}

/** Talks to Django through the Next.js proxy using the session cookie. */
export class ApiClient {
  constructor(private readonly baseUrl = "/api") {}

  get<T>(path: string): Promise<T> {
    return this.request<T>("GET", path);
  }

  post<T>(path: string, body: unknown): Promise<T> {
    return this.request<T>("POST", path, body);
  }

  patch<T>(path: string, body: unknown): Promise<T> {
    return this.request<T>("PATCH", path, body);
  }

  delete(path: string): Promise<void> {
    return this.request<void>("DELETE", path);
  }

  private async request<T>(method: string, path: string, body?: unknown): Promise<T> {
    const headers: Record<string, string> = { Accept: "application/json" };
    if (body !== undefined) headers["Content-Type"] = "application/json";
    if (method !== "GET") headers["X-CSRFToken"] = this.csrfToken();

    const response = await fetch(`${this.baseUrl}${path}`, {
      method,
      headers,
      credentials: "same-origin",
      cache: "no-store",
      body: body === undefined ? undefined : JSON.stringify(body),
    });

    if (!response.ok) {
      const data = await response.json().catch(() => null);
      const message = data ? Object.values(data).flat().join(" ") : `Request failed (${response.status}).`;
      throw new ApiError(response.status, message);
    }
    return (response.status === 204 ? undefined : await response.json()) as T;
  }

  private csrfToken(): string {
    return document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1] ?? "";
  }
}
