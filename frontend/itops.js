// Assumes Django session auth, with /api proxied to Django on the same origin.
export async function api(path, { method = "GET", body } = {}) {
  const csrf = document.cookie.match(/csrftoken=([^;]+)/)?.[1];
  const res = await fetch(`/api/it/${path}`, {
    method,
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(csrf && { "X-CSRFToken": csrf }) },
    body: body && JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`Request failed (${res.status}): ${await res.text()}`);
  return res.json();
}
