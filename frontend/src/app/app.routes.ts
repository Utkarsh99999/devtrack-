import { Routes } from '@angular/router';

import { authGuard, guestGuard } from './core/guards/auth.guard';
import { AppShellComponent } from './layout/app-shell.component';

export const routes: Routes = [
  {
    path: 'auth/login',
    canActivate: [guestGuard],
    loadComponent: () =>
      import('./features/auth/login-page.component').then((m) => m.LoginPageComponent),
  },
  {
    path: 'auth/register',
    canActivate: [guestGuard],
    loadComponent: () =>
      import('./features/auth/register-page.component').then((m) => m.RegisterPageComponent),
  },
  {
    path: 'auth/forgot-password',
    canActivate: [guestGuard],
    loadComponent: () =>
      import('./features/auth/forgot-password-page.component').then(
        (m) => m.ForgotPasswordPageComponent
      ),
  },
  {
    path: '',
    component: AppShellComponent,
    children: [
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
      {
        path: 'status',
        loadComponent: () =>
          import('./features/status/status-page.component').then((m) => m.StatusPageComponent),
      },
      {
        path: 'dashboard',
        canActivate: [authGuard],
        loadComponent: () =>
          import('./features/dashboard/dashboard-page.component').then(
            (m) => m.DashboardPageComponent
          ),
      },
      {
        path: 'organizations',
        canActivate: [authGuard],
        loadComponent: () =>
          import('./features/organizations/organizations-page.component').then(
            (m) => m.OrganizationsPageComponent
          ),
      },
      {
        path: 'projects',
        canActivate: [authGuard],
        loadComponent: () =>
          import('./features/projects/projects-page.component').then(
            (m) => m.ProjectsPageComponent
          ),
      },
      {
        path: 'projects/:projectId/board',
        canActivate: [authGuard],
        loadComponent: () =>
          import('./features/tasks/kanban-board-page.component').then(
            (m) => m.KanbanBoardPageComponent
          ),
      },
      {
        path: 'tasks/:taskId',
        canActivate: [authGuard],
        loadComponent: () =>
          import('./features/tasks/task-detail-page.component').then(
            (m) => m.TaskDetailPageComponent
          ),
      },
      {
        path: 'notifications',
        canActivate: [authGuard],
        loadComponent: () =>
          import('./features/notifications/notifications-page.component').then(
            (m) => m.NotificationsPageComponent
          ),
      },
      {
        path: 'reports',
        canActivate: [authGuard],
        loadComponent: () =>
          import('./features/reports/reports-page.component').then(
            (m) => m.ReportsPageComponent
          ),
      },
      {
        path: 'profile',
        canActivate: [authGuard],
        loadComponent: () =>
          import('./features/profile/profile-page.component').then((m) => m.ProfilePageComponent),
      },
    ],
  },
  { path: '**', redirectTo: 'dashboard' },
];
