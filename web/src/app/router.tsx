import { createBrowserRouter } from 'react-router-dom';
import { LandingPage } from '../features/landing/pages/LandingPage';
import { NotFoundPage } from '../shared/pages/NotFoundPage';

export const router = createBrowserRouter([
  {
    path: '/',
    element: <LandingPage />,
  },
  {
    path: '*',
    element: <NotFoundPage />,
  },
]);
