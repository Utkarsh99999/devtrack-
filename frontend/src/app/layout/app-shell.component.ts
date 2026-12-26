import { CommonModule } from '@angular/common';
import { Component, HostListener, inject } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { environment } from '../../environments/environment';
import { AuthService } from '../core/services/auth.service';
import { ConfirmDialogService } from '../core/services/confirm-dialog.service';
import { ToastService } from '../core/services/toast.service';

interface NavItem {
  label: string;
  route: string;
}

@Component({
  selector: 'app-shell',
  standalone: true,
  imports: [CommonModule, RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './app-shell.component.html',
  styleUrl: './app-shell.component.scss',
})
export class AppShellComponent {
  readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly confirm = inject(ConfirmDialogService);
  private readonly toast = inject(ToastService);
  readonly apiBaseUrl = environment.apiBaseUrl;

  menuOpen = false;

  readonly navItems: NavItem[] = [
    { label: 'Dashboard', route: '/dashboard' },
    { label: 'Organizations', route: '/organizations' },
    { label: 'Projects', route: '/projects' },
    { label: 'Notifications', route: '/notifications' },
    { label: 'Reports & CSV', route: '/reports' },
    { label: 'Profile', route: '/profile' },
    { label: 'System Status', route: '/status' },
  ];

  toggleMenu(): void {
    this.menuOpen = !this.menuOpen;
  }

  closeMenu(): void {
    this.menuOpen = false;
  }

  @HostListener('document:keydown.escape')
  onEscape(): void {
    this.menuOpen = false;
  }

  async logout(): Promise<void> {
    this.menuOpen = false;
    const confirmed = await this.confirm.confirm({
      title: 'Sign out of DevTrack?',
      message: 'You will need to sign in again to access your workspace, projects, and tasks.',
      confirmText: 'Sign Out',
      cancelText: 'Stay Signed In',
      variant: 'primary',
    });
    if (!confirmed) return;

    this.auth.logout();
    this.toast.info('You have been signed out.');
    this.router.navigate(['/auth/login']);
  }
}
