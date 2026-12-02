import { createBrowserRouter } from 'react-router-dom';
import { AdminLayout } from '../features/admin/components/AdminLayout';
import { RequireAdmin, soloAdmin } from '../features/admin/components/RequireAdmin';
import { CatalogoPage } from '../features/admin/pages/CatalogoPage';
import { CuracionPage } from '../features/admin/pages/CuracionPage';
import { DashboardPage } from '../features/admin/pages/DashboardPage';
import { LoginPage } from '../features/admin/pages/LoginPage';
import { ReportesPage } from '../features/admin/pages/ReportesPage';
import { RevisionesPage } from '../features/admin/pages/RevisionesPage';
import { LandingPage } from '../features/landing/pages/LandingPage';
import { DemoPage } from '../features/demo/pages/DemoPage';
import { GuiaPage } from '../features/guia/pages/GuiaPage';
import { RankingPage } from '../features/ranking/pages/RankingPage';
import { NotFoundPage } from '../shared/pages/NotFoundPage';

export const router = createBrowserRouter([
  {
    path: '/',
    element: <LandingPage />,
  },
  {
    path: '/guia',
    element: <GuiaPage />,
  },
  {
    path: '/demo',
    element: <DemoPage />,
  },
  {
    path: '/ranking',
    element: <RankingPage />,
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
          { path: 'reportes', element: <ReportesPage /> },
          { path: 'revisiones', element: <RevisionesPage /> },
          {
            element: <RequireAdmin permite={soloAdmin} alNoPermitir="/admin/reportes" />,
            children: [
              { index: true, element: <DashboardPage /> },
              { path: 'examenes', element: <CatalogoPage /> },
              { path: 'examenes/:archivo', element: <CuracionPage /> },
            ],
          },
        ],
      },
    ],
  },
  {
    path: '*',
    element: <NotFoundPage />,
  },
]);
