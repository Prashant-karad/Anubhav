import { useCallback, useEffect, useRef, useState } from "react";

const BARS = 36;
const MIME_CHOICES = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"];

export interface Recording {
  blob: Blob;
  /** Plain type without codec details, e.g. "audio/webm" (what S3 and the API expect). */
  mime: string;
  seconds: number;
}

export type RecorderError = "denied" | "unsupported" | null;

/**
 * Microphone recording with a live level meter, a hard time limit and a "too quiet" detector.
 * `limitReached` turns true when maxSeconds is hit: the screen should then call stop().
 */
export function useRecorder(maxSeconds = 120) {
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [levels, setLevels] = useState<number[]>(() => Array(BARS).fill(0));
  const [error, setError] = useState<RecorderError>(null);
  const [tooQuiet, setTooQuiet] = useState(false);
  const [limitReached, setLimitReached] = useState(false);

  const recorder = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const audioCtx = useRef<AudioContext | null>(null);
  const chunks = useRef<Blob[]>([]);
  const started = useRef(0);
  const timers = useRef<number[]>([]);
  const recent = useRef<number[]>([]);

  const cleanup = useCallback(() => {
    timers.current.forEach((t) => window.clearInterval(t));
    timers.current = [];
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
    void audioCtx.current?.close();
    audioCtx.current = null;
    recent.current = [];
    setLevels(Array(BARS).fill(0));
    setTooQuiet(false);
  }, []);

  useEffect(() => cleanup, [cleanup]);

  const start = useCallback(async () => {
    setError(null);
    setLimitReached(false);
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError("unsupported");
      return;
    }
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true },
      });
    } catch {
      setError("denied");
      return;
    }
    const mimeType = MIME_CHOICES.find((m) => MediaRecorder.isTypeSupported(m));
    const rec = new MediaRecorder(stream.current, mimeType ? { mimeType } : undefined);
    chunks.current = [];
    rec.ondataavailable = (e) => e.data.size > 0 && chunks.current.push(e.data);
    rec.start(250);
    recorder.current = rec;
    started.current = Date.now();
    setSeconds(0);
    setRecording(true);
    navigator.vibrate?.(15);

    const ctx = new AudioContext();
    audioCtx.current = ctx;
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 256;
    ctx.createMediaStreamSource(stream.current).connect(analyser);
    const data = new Uint8Array(analyser.frequencyBinCount);
    timers.current.push(
      window.setInterval(() => {
        analyser.getByteTimeDomainData(data);
        let peak = 0;
        for (const v of data) peak = Math.max(peak, Math.abs(v - 128));
        const level = Math.min(1, peak / 60);
        setLevels((prev) => [...prev.slice(1), level]);
        // "too quiet": the last ~3 seconds never rose above a whisper
        recent.current = [...recent.current.slice(-37), level];
        const elapsed = Date.now() - started.current;
        setTooQuiet(elapsed > 3000 && recent.current.length >= 38 && Math.max(...recent.current) < 0.12);
      }, 80),
      window.setInterval(() => {
        const s = Math.floor((Date.now() - started.current) / 1000);
        setSeconds(s);
        if (s >= maxSeconds) setLimitReached(true);
      }, 250),
    );
  }, [maxSeconds]);

  const stop = useCallback(
    () =>
      new Promise<Recording | null>((resolve) => {
        const rec = recorder.current;
        if (!rec || rec.state === "inactive") return resolve(null);
        rec.onstop = () => {
          const type = rec.mimeType || "audio/webm";
          const blob = new Blob(chunks.current, { type });
          const secs = Math.max(1, Math.round((Date.now() - started.current) / 1000));
          cleanup();
          setRecording(false);
          setLimitReached(false);
          navigator.vibrate?.([10, 40, 10]);
          resolve({ blob, mime: type.split(";")[0], seconds: secs });
        };
        rec.stop();
      }),
    [cleanup],
  );

  return { recording, seconds, levels, error, tooQuiet, limitReached, start, stop };
}
