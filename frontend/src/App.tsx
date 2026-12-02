import React, { Suspense, lazy } from "react";
import { HashRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppShell } from "./components/layout/AppShell";
import { DashboardPage } from "./pages/DashboardPage";

const PatientDetailPage = lazy(() =>
  import("./pages/PatientDetailPage").then((m) => ({ default: m.PatientDetailPage }))
);
const PatientRegistrationPage = lazy(() =>
  import("./pages/PatientRegistrationPage").then((m) => ({ default: m.PatientRegistrationPage }))
);
const CompareVisitsPage = lazy(() =>
  import("./pages/CompareVisitsPage").then((m) => ({ default: m.CompareVisitsPage }))
);
const AuditPage = lazy(() =>
  import("./pages/AuditPage").then((m) => ({ default: m.AuditPage }))
);
const ResearchVerificationPage = lazy(() =>
  import("./pages/ResearchVerificationPage").then((m) => ({ default: m.ResearchVerificationPage }))
);
const ReviewsOverviewPage = lazy(() =>
  import("./pages/ReviewsOverviewPage").then((m) => ({ default: m.ReviewsOverviewPage }))
);

const PageFallback = (
  <div className="flex flex-col items-center justify-center p-16">
    <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent mb-2" />
    <p className="text-xs font-semibold text-slate-600">Loading clinical module...</p>
  </div>
);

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
        <Suspense fallback={PageFallback}>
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
        </Suspense>
      </HashRouter>
    </QueryClientProvider>
  );
};

export default App;
