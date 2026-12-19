import QRCode from "qrcode";
import { useEffect, useRef } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Printer } from "../components/icons";
import { Page } from "../components/motion";
import { useI18n } from "../i18n";

/** The sticker that goes on the machine: a QR that opens this machine's page. */
export function MachineQr() {
  const { id = "" } = useParams();
  const { t } = useI18n();
  const canvas = useRef<HTMLCanvasElement>(null);
  const url = `${window.location.origin}/m/${id}`;

  useEffect(() => {
    if (canvas.current) {
      QRCode.toCanvas(canvas.current, url, { width: 280, margin: 1, color: { dark: "#12221e" } });
    }
  }, [url]);

  return (
    <Page>
      <Link to={`/m/${id}`} className="row-flex muted small no-print" style={{ gap: 6, fontWeight: 700 }}>
        <ArrowLeft width={18} height={18} /> {id}
      </Link>
      <div className="qr-sheet surface">
        <span className="plate" style={{ fontSize: "1.5rem", padding: "2px 14px" }}>
          {id}
        </span>
        <canvas ref={canvas} aria-label={`QR code for ${id}`} />
        <p className="muted small">{t("printHint")}</p>
      </div>
      <button className="btn btn-navy btn-block no-print" type="button" onClick={() => window.print()}>
        <Printer /> {t("print")}
      </button>
    </Page>
  );
}
