import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppShell } from "./components/layout/AppShell";
import { ProtectedRoute } from "./components/layout/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { AiPage } from "./pages/AiPage";
import { HomePage } from "./pages/HomePage";
import { IdentityPage } from "./pages/IdentityPage";
import { InvestigationHistoryPage } from "./pages/InvestigationHistoryPage";
import { InvestigationResultsPage } from "./pages/InvestigationResultsPage";
import { LandingPage } from "./pages/LandingPage";
import { LocationPage } from "./pages/LocationPage";
import { LoginPage } from "./pages/LoginPage";
import { OsintPage } from "./pages/OsintPage";
import { RegisterPage } from "./pages/RegisterPage";
import { SettingsPage } from "./pages/SettingsPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const ProtectedPage: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <ProtectedRoute>
    <AppShell>{children}</AppShell>
  </ProtectedRoute>
);

export const App: React.FC = () => (
  <QueryClientProvider client={queryClient}>
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/home" element={<ProtectedPage><HomePage /></ProtectedPage>} />
          <Route path="/identity" element={<ProtectedPage><IdentityPage /></ProtectedPage>} />
          <Route path="/location" element={<ProtectedPage><LocationPage /></ProtectedPage>} />
          <Route path="/osint" element={<ProtectedPage><OsintPage /></ProtectedPage>} />
          <Route path="/ai" element={<ProtectedPage><AiPage /></ProtectedPage>} />
          <Route path="/investigations/:id" element={<ProtectedPage><InvestigationResultsPage /></ProtectedPage>} />
          <Route path="/history" element={<ProtectedPage><InvestigationHistoryPage /></ProtectedPage>} />
          <Route path="/settings" element={<ProtectedPage><SettingsPage /></ProtectedPage>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  </QueryClientProvider>
);

export default App;
