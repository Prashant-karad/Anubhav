import { useEffect, useRef, useState } from "react";
import { fileUrl } from "../api/client";
import type { Media } from "../api/types";

const norm = (s: string) => s.replace(/[\s\p{P}]+/gu, "").toLowerCase();

/** Finds the expert's voice clip that contains a step's quote, and plays one clip at a time. */
export function useClips(media: Media | undefined) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const [playing, setPlaying] = useState<string | null>(null);
  useEffect(() => () => audio.current?.pause(), []);

  const clipFor = (quote: string) => {
    const hit = media?.sources.find((src) => norm(src.text).includes(norm(quote)));
    return hit ? fileUrl(hit.url) : undefined;
  };
  const toggle = (url: string) => {
    audio.current?.pause();
    if (playing === url) return setPlaying(null);
    const a = new Audio(url);
    a.onended = () => setPlaying(null);
    a.onerror = () => setPlaying(null);
    audio.current = a;
    setPlaying(url);
    void a.play().catch(() => setPlaying(null));
  };
  const stop = () => {
    audio.current?.pause();
    setPlaying(null);
  };
  return { clipFor, playing, toggle, stop };
}
