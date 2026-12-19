/**
 * Anubhav mark: a hexagonal nut (the machine) with a voice waveform inside (the worker speaking),
 * where the tallest bar is orange (the know-how that gets kept). The lighter top facet gives the
 * nut depth without gradients, so it stays crisp at favicon size.
 */
export function LogoMark({ size = 40, onDark = false }: { size?: number; onDark?: boolean }) {
  const body = onDark ? "#ffffff" : "#12221e";
  const bars = onDark ? "#12221e" : "#ffffff";
  const facet = onDark ? "#12221e" : "#ffffff";
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <polygon
        points="24,3.5 42,14 42,34 24,44.5 6,34 6,14"
        fill={body}
        stroke={body}
        strokeWidth="3.5"
        strokeLinejoin="round"
      />
      <polygon points="24,3.5 42,14 24,24.5 6,14" fill={facet} opacity={onDark ? 0.08 : 0.1} />
      <g>
        <rect x="11.6" y="21.5" width="3.8" height="9" rx="1.9" fill={bars} />
        <rect x="17.6" y="17" width="3.8" height="18" rx="1.9" fill={bars} />
        <rect x="22.1" y="11" width="3.8" height="26" rx="1.9" fill="#e8590c" />
        <rect x="26.6" y="17" width="3.8" height="18" rx="1.9" fill={bars} />
        <rect x="32.6" y="21.5" width="3.8" height="9" rx="1.9" fill={bars} />
      </g>
    </svg>
  );
}

export function Logo({ onDark = false, compact = false }: { onDark?: boolean; compact?: boolean }) {
  return (
    <span className="logo" role="img" aria-label="Anubhav" style={{ color: onDark ? "#fff" : "#12221e" }}>
      <LogoMark size={compact ? 38 : 44} onDark={onDark} />
      {!compact && (
        <span className="logo-word">
          <b>अनुभव</b>
          <span>ANUBHAV</span>
        </span>
      )}
    </span>
  );
}
