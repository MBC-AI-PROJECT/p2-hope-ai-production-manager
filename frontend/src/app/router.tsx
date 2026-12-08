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

export const appRouter = createBrowserRouter([
  {
    path: '/',
    element: <AppShell />,
    children: [
      {
        index: true,
        element: <Navigate to="/dashboard" replace />,
      },
      {
        path: 'dashboard',
        element: <DashboardPage />,
      },
      {
        path: 'inbox',
        element: <InboxPage />,
      },
      {
        path: 'projects',
        element: <ProjectsPage />,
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
