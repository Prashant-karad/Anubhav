import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import { Shell } from "./components/Shell";
import { CardView } from "./pages/CardView";
import { MinePage, ReviewPage } from "./pages/CardList";
import { Home } from "./pages/Home";
import { Login } from "./pages/Login";
import { MachinePage } from "./pages/Machine";
import { MachineQr } from "./pages/MachineQr";
import { Machines } from "./pages/Machines";
import { Me } from "./pages/Me";
import { RecordSession } from "./pages/RecordSession";
import { RecordStart } from "./pages/RecordStart";
import { RiskPage } from "./pages/Risk";
import { Scan } from "./pages/Scan";
import { SearchPage } from "./pages/Search";

export function App() {
  const { user } = useAuth();
  if (!user) {
    return (
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }
  const canSeeRisk = user.role !== "technician";
  return (
    <Routes>
      <Route element={<Shell />}>
        <Route index element={<Home />} />
        <Route path="machines" element={<Machines />} />
        <Route path="m/:id" element={<MachinePage />} />
        <Route path="m/:id/qr" element={<MachineQr />} />
        <Route path="c/:id" element={<CardView />} />
        <Route path="scan" element={<Scan />} />
        <Route path="search" element={<SearchPage />} />
        <Route path="record" element={<RecordStart />} />
        <Route path="record/:sid" element={<RecordSession />} />
        <Route path="review" element={user.role === "supervisor" ? <ReviewPage /> : <Navigate to="/" replace />} />
        <Route path="mine" element={<MinePage />} />
        <Route path="risk" element={canSeeRisk ? <RiskPage /> : <Navigate to="/" replace />} />
        <Route path="me" element={<Me />} />
      </Route>
      <Route path="/login" element={<Navigate to="/" replace />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
