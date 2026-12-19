// One place that talks to the backend. Adds the signed-in user and turns errors into messages.

export const BASE = import.meta.env.VITE_API_URL ?? "/api";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

/** Local-storage links come back as "/files/…"; S3 links are already complete addresses. */
export const fileUrl = (url: string) => (url.startsWith("/") ? `${BASE}${url}` : url);

let currentUserId: string | null = null;
export const setApiUser = (id: string | null) => {
  currentUserId = id;
};

export const userHeaders = (): Record<string, string> =>
  currentUserId ? { "X-User-Id": currentUserId } : {};

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body) headers.set("Content-Type", "application/json");
  if (currentUserId) headers.set("X-User-Id", currentUserId);

  let response: Response;
  try {
    response = await fetch(`${BASE}${path}`, { ...init, headers });
  } catch {
    throw new ApiError("Cannot reach the server. Check your connection and try again.", 0);
  }
  if (!response.ok) {
    let detail = `Something went wrong (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      /* keep the generic message */
    }
    throw new ApiError(detail, response.status);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export const post = <T>(path: string, body?: unknown) =>
  api<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) });
