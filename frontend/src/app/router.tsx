import { createBrowserRouter, Navigate } from 'react-router-dom'
import AppShell from '../shared/ui/AppShell'
import DashboardPage from '../features/dashboard/DashboardPage'
import InboxPage from '../features/inbox/InboxPage'
import ProjectsPage from '../features/projects/ProjectsPage'
import ProjectDetailPage from '../features/projects/ProjectDetailPage'
import EstimatesPage from '../features/estimates/EstimatesPage'
import EstimateDetailPage from '../features/estimates/EstimateDetailPage'
import ApprovalsPage, {
  ApprovalReviewPage,
} from '../features/approvals/ApprovalsPage'
import InvoicesPage, {
  InvoiceDraftPage,
} from '../features/invoices/InvoicesPage'
import AgentLogPage, {
  AgentRunDetailPage,
} from '../features/agentLog/AgentLogPage'
import RoutePlaceholderPage from '../shared/ui/RoutePlaceholderPage'
import ReaderPreflightPage from '../features/agentLog/ReaderPreflightPage'
import PublicHome from '../features/redesign/PublicHome'

import OfficeCandidate from '../features/redesign/OfficeCandidate'

import { OfficeDashboard, OfficeInbox, OfficeProjects } from '../features/redesign/OfficeAdmin'

const officeMode = import.meta.env.VITE_OFFICE_CANDIDATE === '1'
const localAdminDemo = ['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname)

export const appRouter = createBrowserRouter([
  { path: '/', element: <PublicHome /> },
  { path: '/client/*', ...(officeMode ? { element: <OfficeCandidate role="CLIENT" /> } : { lazy: async () => ({ Component: (await import('../features/redesign/ClientOffice')).default }) }) },
  {
    path: '/',
    element: localAdminDemo ? (officeMode ? <OfficeCandidate role="ADMIN">{(logout, error) => <AppShell logout={logout} error={error} />}</OfficeCandidate> : <AppShell />) : <Navigate to="/" replace />,
    children: [
      {
        path: 'admin',
        element: <Navigate to="/dashboard" replace />,
      },
      { path: 'admin/manager', lazy: async () => ({ Component: (await import('../features/redesign/ProjectManager')).default }) },
      { path: 'admin/center', lazy: async () => ({ Component: (await import('../features/redesign/AdminCenter')).default }) },
      {
        path: 'dashboard',
        element: officeMode ? <OfficeDashboard /> : <DashboardPage />,
      },
      {
        path: 'inbox',
        element: officeMode ? <OfficeInbox /> : <InboxPage />,
      },
      {
        path: 'projects',
        element: officeMode ? <OfficeProjects /> : <ProjectsPage />,
      },
      {
        path: 'projects/:projectKey',
        element: <ProjectDetailPage />,
      },
      {
        path: 'estimates',
        element: <EstimatesPage />,
      },
      {
        path: 'estimates/:estimateKey',
        element: <EstimateDetailPage />,
      },
      {
        path: 'approvals',
        element: <ApprovalsPage />,
      },
      {
        path: 'approvals/review',
        element: <ApprovalReviewPage />,
      },
      {
        path: 'invoices',
        element: <InvoicesPage />,
      },
      {
        path: 'invoices/draft',
        element: <InvoiceDraftPage />,
      },
      {
        path: 'agent-log/reader-preflight',
        element: <ReaderPreflightPage />,
      },
      {
        path: 'agent-log',
        element: <AgentLogPage />,
      },
      {
        path: 'agent-log/details',
        element: <AgentRunDetailPage />,
      },
      {
        path: '*',
        element: <RoutePlaceholderPage title="Page not found" />,
      },
    ],
  },
])
