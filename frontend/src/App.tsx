import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { ThemeProvider } from "@/context/ThemeContext";
import { ToastProvider } from "@/context/ToastContext";
import { AppLayout } from "@/layouts/AppLayout";
import { AssignmentDetailPage } from "@/pages/AssignmentDetailPage";
import { AssignmentsPage } from "@/pages/AssignmentsPage";
import { CoursesPage } from "@/pages/CoursesPage";
import { OverviewPage } from "@/pages/OverviewPage";
import { PlannerPage } from "@/pages/PlannerPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { ResearchPage } from "@/pages/ResearchPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { SolverPage } from "@/pages/SolverPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

export function App() {
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <ThemeProvider>
          <ToastProvider>
            <BrowserRouter>
              <Routes>
                <Route element={<AppLayout />}>
                  <Route path="/" element={<OverviewPage />} />
                  <Route path="/assignments" element={<AssignmentsPage />} />
                  <Route path="/assignments/:assignmentId" element={<AssignmentDetailPage />} />
                  <Route path="/courses" element={<CoursesPage />} />
                  <Route path="/planner" element={<PlannerPage />} />
                  <Route path="/research" element={<ResearchPage />} />
                  <Route path="/solver" element={<SolverPage />} />
                  <Route path="/reports" element={<ReportsPage />} />
                  <Route path="/settings" element={<SettingsPage />} />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Route>
              </Routes>
            </BrowserRouter>
          </ToastProvider>
        </ThemeProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}

export default App;
