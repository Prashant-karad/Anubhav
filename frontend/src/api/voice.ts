import { ApiError, BASE, api, userHeaders } from "./client";

/** Spoken version of one screen of a card: "safety", "step" (with its number) or "done". */
export const speech = (cardId: string, part: "safety" | "step" | "done", number = 0) =>
  api<{ url: string; text: string }>(`/cards/${cardId}/speech?part=${part}&number=${number}`);

/** A short recorded question in, its text out. */
export async function transcribe(blob: Blob, mime: string): Promise<string> {
  const response = await fetch(`${BASE}/transcribe`, {
    method: "POST",
    headers: { ...userHeaders(), "Content-Type": mime },
    body: blob,
  }).catch(() => null);
  if (!response?.ok) throw new ApiError("Could not hear that. Please try again.", response?.status ?? 0);
  return ((await response.json()) as { text: string }).text;
}

/** The interview question waiting for an answer. */
export const questionSpeech = (sessionId: string) => api<{ url: string }>(`/sessions/${sessionId}/speech`);
