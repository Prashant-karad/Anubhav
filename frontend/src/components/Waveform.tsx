/**
 * Mirrored bars that follow the real microphone volume while recording, and breathe gently when
 * idle so the screen never looks dead. Bars are centred, so a loud voice grows both up and down.
 */
export function Waveform({ levels, live }: { levels: number[]; live: boolean }) {
  return (
    <div className={`wave ${live ? "live" : "idle"}`} aria-hidden="true">
      {levels.map((l, i) => (
        <i key={i} style={live ? { height: `${8 + l * 92}px` } : { animationDelay: `${(i % 9) * 0.12}s` }} />
      ))}
    </div>
  );
}
