import { BrowserRouter, Route, Routes } from "react-router-dom";

import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import AdminPage from "./pages/AdminPage";
import AssessmentPage from "./pages/AssessmentPage";
import AwarenessPage from "./pages/AwarenessPage";
import DashboardPage from "./pages/DashboardPage";
import IncidentsPage from "./pages/IncidentsPage";
import LoginPage from "./pages/LoginPage";
import NotFoundPage from "./pages/NotFoundPage";
import PreventionPage from "./pages/PreventionPage";
import RecoveryPage from "./pages/RecoveryPage";
import RegisterPage from "./pages/RegisterPage";
import RiskReportPage from "./pages/RiskReportPage";

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            <Route element={<ProtectedRoute />}>
              <Route element={<Layout />}>
                <Route path="/" element={<DashboardPage />} />
                <Route path="/assessment" element={<AssessmentPage />} />
                <Route
                  path="/risk-report"
                  element={
                    <ProtectedRoute
                      allowedRoles={["admin", "security_officer"]}
                    >
                      <RiskReportPage />
                    </ProtectedRoute>
                  }
                />
                <Route path="/awareness" element={<AwarenessPage />} />
                <Route path="/prevention" element={<PreventionPage />} />
                <Route path="/incidents" element={<IncidentsPage />} />
                <Route path="/recovery" element={<RecoveryPage />} />
                <Route
                  path="/admin"
                  element={
                    <ProtectedRoute allowedRoles={["admin"]}>
                      <AdminPage />
                    </ProtectedRoute>
                  }
                />
              </Route>
            </Route>

            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </ThemeProvider>
  );
}
