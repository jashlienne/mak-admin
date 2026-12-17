import { ApiClient } from "@/features/calendar/api/ApiClient";

type RequestOptions = {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  body?: unknown;
};

const client = new ApiClient();

export function api<T = unknown>(path: string, options: RequestOptions = {}): Promise<T> {
  const endpoint = `/it/${path.replace(/^\/+/, "")}`;
  switch (options.method ?? "GET") {
    case "POST":
      return client.post<T>(endpoint, options.body);
    case "PATCH":
      return client.patch<T>(endpoint, options.body);
    case "DELETE":
      return client.delete(endpoint) as Promise<T>;
    default:
      return client.get<T>(endpoint);
  }
}
