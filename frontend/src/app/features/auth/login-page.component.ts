import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/services/auth.service';

@Component({
  selector: 'app-login-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  template: `
    <div class="auth-screen">
      <div class="auth-card">
        <div class="auth-brand"><span class="logo">DT</span> DevTrack</div>
        <h1>Sign in to your workspace</h1>
        <p class="muted">Demo owner: <code>owner&#64;devtrack.local</code> / <code>Password123!</code></p>

        <div *ngIf="error" class="alert-err">{{ error }}</div>

        <form [formGroup]="form" (ngSubmit)="submit()">
          <label>Email</label>
          <input type="email" formControlName="email" placeholder="you&#64;company.com" />

          <label>Password</label>
          <input type="password" formControlName="password" placeholder="••••••••" />

          <button class="btn-primary full" type="submit" [disabled]="loading || form.invalid">
            {{ loading ? 'Signing in...' : 'Sign In' }}
          </button>
        </form>

        <div class="auth-links">
          <a routerLink="/auth/forgot-password">Forgot password?</a>
          <a routerLink="/auth/register">Create account</a>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .auth-screen { min-height: 100vh; display: grid; place-items: center; background: #0f172a; padding: 1rem; }
    .auth-card { width: 100%; max-width: 420px; background: #fff; border-radius: 14px; padding: 2rem; box-shadow: 0 20px 50px rgba(0,0,0,.35); }
    .auth-brand { display: flex; align-items: center; gap: .6rem; font-weight: 700; font-size: 1.1rem; margin-bottom: 1rem; }
    .logo { width: 32px; height: 32px; border-radius: 8px; background: #4f46e5; color: #fff; display: grid; place-items: center; font-size: .85rem; }
    h1 { margin: 0 0 .35rem; font-size: 1.35rem; }
    .muted { color: #475569; font-size: .82rem; margin: 0 0 1.25rem; }
    label { display: block; font-size: .85rem; font-weight: 600; margin: .75rem 0 .25rem; }
    input { width: 100%; padding: .6rem .75rem; border: 1px solid #cbd5e1; border-radius: 8px; font-size: .92rem; }
    .btn-primary.full { width: 100%; margin-top: 1.25rem; padding: .7rem; background: #4f46e5; color: #fff; border: none; border-radius: 8px; font-weight: 600; cursor: pointer; }
    .btn-primary:disabled { opacity: .6; cursor: not-allowed; }
    .alert-err { background: #fef2f2; color: #991b1b; border: 1px solid #fecaca; padding: .65rem .8rem; border-radius: 8px; font-size: .85rem; margin-bottom: .75rem; }
    .auth-links { display: flex; justify-content: space-between; margin-top: 1rem; font-size: .85rem; }
    .auth-links a { color: #4f46e5; text-decoration: none; font-weight: 500; }
  `],
})
export class LoginPageComponent {
  private readonly fb = inject(FormBuilder);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  loading = false;
  error: string | null = null;
  form = this.fb.nonNullable.group({
    email: ['owner@devtrack.local', [Validators.required, Validators.email]],
    password: ['Password123!', [Validators.required]],
  });

  submit(): void {
    if (this.form.invalid) return;
    this.loading = true;
    this.error = null;
    this.auth.login(this.form.getRawValue()).subscribe({
      next: () => this.router.navigate(['/dashboard']),
      error: (err: { message?: string }) => {
        this.error = err.message ?? 'Login failed.';
        this.loading = false;
      },
    });
  }
}
