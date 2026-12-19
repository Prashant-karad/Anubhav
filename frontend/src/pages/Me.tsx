import { motion } from "motion/react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import { Logout } from "../components/icons";
import { Page } from "../components/motion";
import { initials } from "../components/ui";
import { useI18n, type Key, type Lang } from "../i18n";

const roleKey: Record<string, Key> = {
  technician: "roleTechnician",
  supervisor: "roleSupervisor",
  head: "roleHead",
};
const LANGS: { code: Lang; label: string }[] = [
  { code: "hi", label: "हिन्दी" },
  { code: "en", label: "English" },
];

export function Me() {
  const { user, signOut } = useAuth();
  const { t, lang, setLang } = useI18n();
  const navigate = useNavigate();
  if (!user) return null;
  return (
    <Page>
      <div className="row-flex" style={{ gap: 16 }}>
        <span className="avatar avatar-lg">{initials(user.name)}</span>
        <div>
          <h1>{user.name}</h1>
          <p className="muted">{t(roleKey[user.role])}</p>
        </div>
      </div>

      <section className="stack" style={{ gap: 10 }}>
        <h2>{t("language")}</h2>
        <div className="segs" role="tablist">
          {LANGS.map((l) => (
            <button key={l.code} type="button" role="tab" className="seg" aria-selected={lang === l.code} onClick={() => setLang(l.code)}>
              {lang === l.code && (
                <motion.span layoutId="langpill" className="seg-pill" transition={{ type: "spring", stiffness: 500, damping: 38 }} />
              )}
              {l.label}
            </button>
          ))}
        </div>
      </section>

      <button
        className="btn btn-block"
        type="button"
        onClick={() => {
          signOut();
          navigate("/login");
        }}
      >
        <Logout /> {t("switchUser")}
      </button>
    </Page>
  );
}
