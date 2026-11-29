import { createBrowserRouter } from 'react-router-dom';
import { AdminLayout } from '../features/admin/components/AdminLayout';
import { RequireAdmin } from '../features/admin/components/RequireAdmin';
import { CatalogoPage } from '../features/admin/pages/CatalogoPage';
import { CuracionPage } from '../features/admin/pages/CuracionPage';
import { DashboardPage } from '../features/admin/pages/DashboardPage';
import { LoginPage } from '../features/admin/pages/LoginPage';
import { LandingPage } from '../features/landing/pages/LandingPage';
import { NotFoundPage } from '../shared/pages/NotFoundPage';

export const router = createBrowserRouter([
  {
    path: '/',
    element: <LandingPage />,
  },
  {
    path: '/admin/login',
    element: <LoginPage />,
  },
  {
    path: '/admin',
    element: <RequireAdmin />,
    children: [
      {
        element: <AdminLayout />,
        children: [
          { index: true, element: <DashboardPage /> },
          { path: 'examenes', element: <CatalogoPage /> },
          { path: 'examenes/:archivo', element: <CuracionPage /> },
        ],
      },
    ],
  },
  {
    path: '*',
    element: <NotFoundPage />,
  },
]);
