import { useCallback, useEffect, useRef, useState } from "react";
import { fileUrl } from "../api/client";

/**
 * Speaks whatever is on screen, using the server's Hindi voice. If that is unavailable (offline,
 * no key) it falls back to the phone's own voice, so the app never goes mute.
 * `key` names what is being said; null means there is nothing to say right now.
 */
export function useGuideVoice(key: string | null, load: () => Promise<{ url: string }>, fallbackText: string) {
  const [on, setOn] = useState(() => localStorage.getItem("anubhav.guideVoice") !== "off");
  const [speaking, setSpeaking] = useState(false);
  const audio = useRef<HTMLAudioElement | null>(null);
  const turn = useRef(0);
  const latest = useRef({ load, fallbackText });
  latest.current = { load, fallbackText };

  const stop = useCallback(() => {
    turn.current += 1; // anything still loading is now out of date
    audio.current?.pause();
    window.speechSynthesis?.cancel();
    setSpeaking(false);
  }, []);

  const play = useCallback(async () => {
    stop();
    if (key === null) return;
    const mine = turn.current;
    setSpeaking(true);
    const done = () => mine === turn.current && setSpeaking(false);
    try {
      const { url } = await latest.current.load();
      if (mine !== turn.current) return;
      audio.current ??= new Audio();
      audio.current.src = fileUrl(url);
      audio.current.onended = done;
      await audio.current.play();
    } catch {
      if (mine !== turn.current || !window.speechSynthesis) return done();
      const utterance = new SpeechSynthesisUtterance(latest.current.fallbackText);
      utterance.lang = "hi-IN";
      utterance.onend = done;
      utterance.onerror = done;
      window.speechSynthesis.speak(utterance);
    }
  }, [key, stop]);

  useEffect(() => {
    if (on) void play();
    return stop;
  }, [on, play, stop]);

  const toggle = () => {
    localStorage.setItem("anubhav.guideVoice", on ? "off" : "on");
    setOn(!on);
    if (on) stop();
  };

  return { on, speaking, toggle, repeat: play, stop };
}
