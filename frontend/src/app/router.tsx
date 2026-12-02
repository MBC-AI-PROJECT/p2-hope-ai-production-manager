import { createBrowserRouter, Navigate } from 'react-router-dom'
import AppShell from '../shared/ui/AppShell'
import DashboardPage from '../features/dashboard/DashboardPage'
import RoutePlaceholderPage from '../shared/ui/RoutePlaceholderPage'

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
        element: <RoutePlaceholderPage title="AI Inbox" />,
      },
      {
        path: 'projects',
        element: <RoutePlaceholderPage title="Projects" />,
      },
      {
        path: 'estimates',
        element: <RoutePlaceholderPage title="Estimates" />,
      },
      {
        path: 'approvals',
        element: <RoutePlaceholderPage title="Approvals" />,
      },
      {
        path: 'invoices',
        element: <RoutePlaceholderPage title="Invoices" />,
      },
      {
        path: 'agent-log',
        element: <RoutePlaceholderPage title="Agent Logs" />,
      },
      {
        path: '*',
        element: <RoutePlaceholderPage title="Page not found" />,
      },
    ],
  },
])
