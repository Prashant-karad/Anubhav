import jsQR from "jsqr";
import { useEffect, useRef, useState } from "react";
import { useI18n } from "../i18n";

/** Live camera QR scanner. Calls onResult once per distinct code it reads. */
export function QrScanner({
  onResult,
  onDenied,
}: {
  onResult: (text: string) => void;
  onDenied: () => void;
}) {
  const { t } = useI18n();
  const video = useRef<HTMLVideoElement>(null);
  const [ready, setReady] = useState(false);
  // the camera loop starts once; it must always call the newest handler, not the first one
  const handler = useRef(onResult);
  handler.current = onResult;

  useEffect(() => {
    let stream: MediaStream | null = null;
    let timer = 0;
    let last = "";
    let cancelled = false;

    (async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 } },
        });
      } catch {
        onDenied();
        return;
      }
      if (cancelled || !video.current) return stream.getTracks().forEach((t) => t.stop());
      video.current.srcObject = stream;
      await video.current.play();
      setReady(true);

      const canvas = document.createElement("canvas");
      const ctx = canvas.getContext("2d", { willReadFrequently: true })!;
      timer = window.setInterval(() => {
        const v = video.current;
        if (!v || v.videoWidth === 0) return;
        canvas.width = v.videoWidth;
        canvas.height = v.videoHeight;
        ctx.drawImage(v, 0, 0);
        const img = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const code = jsQR(img.data, img.width, img.height, { inversionAttempts: "dontInvert" });
        if (code && code.data !== last) {
          last = code.data;
          handler.current(code.data);
        }
      }, 150);
    })();

    return () => {
      cancelled = true;
      window.clearInterval(timer);
      stream?.getTracks().forEach((t) => t.stop());
    };
    // one camera session per mount
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="scanner">
      <video ref={video} playsInline muted />
      <div className="scan-frame">
        <i />
        <i />
        <i />
        <i />
        {ready && <span className="scan-line" />}
      </div>
      <p className="scan-hint">{t("scanHint")}</p>
    </div>
  );
}
