import { Mic, Stop } from "./icons";

/** The record button with a ring that fills as the time limit approaches. */
export function MicOrb({
  recording,
  seconds,
  max,
  label,
  onClick,
}: {
  recording: boolean;
  seconds: number;
  max: number;
  label: string;
  onClick: () => void;
}) {
  const r = 62;
  const c = 2 * Math.PI * r;
  const pct = Math.min(1, seconds / max);
  const late = max - seconds <= 15;
  return (
    <div className={`orb ${recording ? "live" : ""}`}>
      <svg viewBox="0 0 140 140" className="orb-ring" aria-hidden="true">
        <circle cx="70" cy="70" r={r} className="orb-track" />
        <circle
          cx="70"
          cy="70"
          r={r}
          className={`orb-fill ${late ? "late" : ""}`}
          strokeDasharray={c}
          strokeDashoffset={c * (1 - (recording ? pct : 0))}
          transform="rotate(-90 70 70)"
        />
      </svg>
      <span className="orb-pulse" />
      <span className="orb-pulse orb-pulse-2" />
      <button type="button" className="orb-btn" onClick={onClick} aria-label={label}>
        {recording ? <Stop /> : <Mic />}
      </button>
    </div>
  );
}
