import React from "react";
import { HashRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppShell } from "./components/layout/AppShell";
import { DashboardPage } from "./pages/DashboardPage";
import { PatientDetailPage } from "./pages/PatientDetailPage";
import { PatientRegistrationPage } from "./pages/PatientRegistrationPage";
import { CompareVisitsPage } from "./pages/CompareVisitsPage";
import { AuditPage } from "./pages/AuditPage";
import { ResearchVerificationPage } from "./pages/ResearchVerificationPage";
import { ReviewsOverviewPage } from "./pages/ReviewsOverviewPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <HashRouter>
        <Routes>
          <Route path="/" element={<AppShell />}>
            <Route index element={<DashboardPage />} />
            <Route path="dashboard" element={<DashboardPage />} />
            <Route path="patients" element={<DashboardPage />} />
            <Route path="patients/register" element={<PatientRegistrationPage />} />
            <Route path="patients/:mrn" element={<PatientDetailPage />} />
            <Route path="patients/:mrn/overview" element={<PatientDetailPage />} />
            <Route path="patients/:mrn/encounters" element={<PatientDetailPage />} />
            <Route path="patients/:mrn/encounters/new" element={<PatientRegistrationPage />} />
            <Route path="patients/:mrn/encounters/:encounterId" element={<PatientDetailPage />} />
            <Route path="patients/:mrn/categories/:category" element={<PatientDetailPage />} />
            <Route path="patients/:mrn/documents" element={<PatientDetailPage />} />
            <Route path="patients/:mrn/timeline" element={<PatientDetailPage />} />
            <Route path="patients/:mrn/summary-report" element={<PatientDetailPage />} />
            <Route path="patients/:mrn/verification" element={<PatientDetailPage />} />
            <Route path="patients/:mrn/compare" element={<CompareVisitsPage />} />
            <Route path="reviews" element={<ReviewsOverviewPage />} />
            <Route path="research" element={<ResearchVerificationPage />} />
            <Route path="audit" element={<AuditPage />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Route>
        </Routes>
      </HashRouter>
    </QueryClientProvider>
  );
};

export default App;
