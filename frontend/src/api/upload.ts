import { fileUrl, post } from "./client";

/** Upload a voice clip straight to S3 using a short-lived signed link; returns its key. */
export async function uploadAudio(sessionId: string, blob: Blob, mime: string): Promise<string> {
  const { key, url } = await post<{ key: string; url: string }>(
    `/sessions/${sessionId}/upload-url`,
    { content_type: mime },
  );
  const response = await fetch(fileUrl(url), { method: "PUT", body: blob, headers: { "Content-Type": mime } });
  if (!response.ok) throw new Error("Could not upload the recording. Check your connection.");
  return key;
}

/** Shrink a phone photo before upload: factory networks are slow and 12-megapixel files are not needed. */
export async function shrinkImage(file: File, maxSide = 1280): Promise<Blob> {
  const bitmap = await createImageBitmap(file);
  const scale = Math.min(1, maxSide / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  canvas.getContext("2d")!.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();
  return new Promise((resolve, reject) =>
    canvas.toBlob((b) => (b ? resolve(b) : reject(new Error("image"))), "image/jpeg", 0.82),
  );
}

export async function uploadPhoto(sessionId: string, file: File): Promise<void> {
  const blob = await shrinkImage(file);
  const { key, url } = await post<{ key: string; url: string }>(`/sessions/${sessionId}/photo-url`, {
    content_type: "image/jpeg",
  });
  const response = await fetch(fileUrl(url), { method: "PUT", body: blob, headers: { "Content-Type": "image/jpeg" } });
  if (!response.ok) throw new Error("upload");
  await post(`/sessions/${sessionId}/photos`, { key });
}

export async function uploadCardPhoto(cardId: string, file: File, step: number | null): Promise<void> {
  const blob = await shrinkImage(file);
  const { key, url } = await post<{ key: string; url: string }>(`/cards/${cardId}/photo-url`, {
    content_type: "image/jpeg",
  });
  const response = await fetch(fileUrl(url), { method: "PUT", body: blob, headers: { "Content-Type": "image/jpeg" } });
  if (!response.ok) throw new Error("upload");
  await post(`/cards/${cardId}/photos`, { key, step });
}
