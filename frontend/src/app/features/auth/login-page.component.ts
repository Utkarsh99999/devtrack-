import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';

@Component({
  selector: 'app-login-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  template: `
    <div class="auth-screen">
      <div class="auth-card">
        <div class="auth-brand">
          <span class="logo">DT</span>
          <div>
            <div class="brand-name">DevTrack</div>
            <div class="brand-sub">Project &amp; Issue Management</div>
          </div>
        </div>

        <h1>Welcome back</h1>
        <p class="subtitle">Sign in to continue to your workspace.</p>

        <div *ngIf="error" class="alert-err" role="alert">
          <span>{{ error }}</span>
          <button type="button" class="alert-close" (click)="error = null" aria-label="Dismiss error">×</button>
        </div>

        <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
          <div class="field">
            <label for="login-email">Email address</label>
            <input
              id="login-email"
              type="email"
              formControlName="email"
              autocomplete="email"
              placeholder="name&#64;company.com"
              [class.invalid]="showError('email')"
            />
            <span *ngIf="showError('email')" class="field-err">
              {{ form.controls.email.hasError('required') ? 'Email is required.' : 'Please enter a valid email address.' }}
            </span>
          </div>

          <div class="field">
            <div class="label-row">
              <label for="login-password">Password</label>
              <a routerLink="/auth/forgot-password" class="forgot-link">Forgot password?</a>
            </div>
            <div class="input-wrap">
              <input
                id="login-password"
                [type]="showPassword ? 'text' : 'password'"
                formControlName="password"
                autocomplete="current-password"
                placeholder="Enter your password"
                [class.invalid]="showError('password')"
              />
              <button
                type="button"
                class="eye-btn"
                (click)="showPassword = !showPassword"
                [attr.aria-label]="showPassword ? 'Hide password' : 'Show password'"
              >
                <svg *ngIf="!showPassword" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                  <circle cx="12" cy="12" r="3" />
                </svg>
                <svg *ngIf="showPassword" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M17.94 17.94A10.94 10.94 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94" />
                  <path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19" />
                  <line x1="1" y1="1" x2="23" y2="23" />
                </svg>
              </button>
            </div>
            <span *ngIf="showError('password')" class="field-err">
              {{ form.controls.password.hasError('required') ? 'Password is required.' : 'Password must be at least 6 characters.' }}
            </span>
          </div>

          <button class="btn-submit" type="submit" [disabled]="loading">
            <span *ngIf="loading" class="spinner" aria-hidden="true"></span>
            <span>{{ loading ? 'Signing in...' : 'Sign In' }}</span>
          </button>
        </form>

        <div class="demo-row">
          <span>Exploring DevTrack?</span>
          <button type="button" class="demo-btn" (click)="fillDemo()">Use demo account</button>
        </div>

        <div class="auth-footer">
          Don't have an account? <a routerLink="/auth/register">Create one</a>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .auth-screen {
      min-height: 100vh;
      min-height: 100dvh;
      display: grid;
      place-items: center;
      background: radial-gradient(circle at top, #1e293b 0%, #0f172a 65%);
      padding: 1rem;
    }
    .auth-card {
      width: 100%;
      max-width: 420px;
      background: #fff;
      border-radius: 16px;
      padding: 2rem;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
      animation: cardIn 0.32s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .auth-brand { display: flex; align-items: center; gap: 0.7rem; margin-bottom: 1.5rem; }
    .logo { width: 38px; height: 38px; flex-shrink: 0; border-radius: 10px; background: #4f46e5; color: #fff; display: grid; place-items: center; font-weight: 700; font-size: 0.9rem; letter-spacing: 0.04em; }
    .brand-name { font-weight: 700; font-size: 1.05rem; color: #0f172a; line-height: 1.2; }
    .brand-sub { font-size: 0.75rem; color: #64748b; }
    h1 { margin: 0 0 0.3rem; font-size: 1.45rem; letter-spacing: -0.02em; color: #0f172a; }
    .subtitle { margin: 0 0 1.25rem; color: #64748b; font-size: 0.9rem; }
    .field { margin-bottom: 0.95rem; }
    .label-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.35rem; gap: 0.5rem; }
    label { display: block; font-size: 0.84rem; font-weight: 600; color: #334155; margin-bottom: 0.35rem; }
    .label-row label { margin-bottom: 0; }
    .forgot-link { font-size: 0.8rem; color: #4f46e5; text-decoration: none; font-weight: 500; }
    .forgot-link:hover { text-decoration: underline; }
    .input-wrap { position: relative; }
    input {
      width: 100%;
      padding: 0.68rem 0.8rem;
      border: 1px solid #cbd5e1;
      border-radius: 10px;
      font-size: 0.94rem;
      min-height: 44px;
      color: #0f172a;
      background: #fff;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    .input-wrap input { padding-right: 2.75rem; }
    input.invalid { border-color: #dc2626; background: #fffafa; }
    input.invalid:focus-visible { box-shadow: 0 0 0 3px rgba(220, 38, 38, 0.14); }
    .eye-btn {
      position: absolute;
      right: 0.35rem;
      top: 50%;
      transform: translateY(-50%);
      width: 36px;
      height: 36px;
      display: grid;
      place-items: center;
      background: transparent;
      border: none;
      border-radius: 8px;
      color: #64748b;
      cursor: pointer;
    }
    .eye-btn:hover { background: #f1f5f9; color: #0f172a; }
    .field-err { display: block; color: #dc2626; font-size: 0.78rem; margin-top: 0.3rem; font-weight: 500; }
    .btn-submit {
      width: 100%;
      margin-top: 0.5rem;
      padding: 0.75rem 1rem;
      min-height: 46px;
      background: #4f46e5;
      color: #fff;
      border: none;
      border-radius: 10px;
      font-size: 0.95rem;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 0.55rem;
    }
    .btn-submit:hover:not(:disabled) { background: #4338ca; }
    .btn-submit:disabled { opacity: 0.75; cursor: not-allowed; }
    .spinner { width: 16px; height: 16px; border: 2px solid rgba(255, 255, 255, 0.35); border-top-color: #fff; border-radius: 50%; animation: spin 0.7s linear infinite; }
    .alert-err {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 0.5rem;
      background: #fef2f2;
      color: #991b1b;
      border: 1px solid #fecaca;
      padding: 0.7rem 0.85rem;
      border-radius: 10px;
      font-size: 0.85rem;
      margin-bottom: 1rem;
      overflow-wrap: anywhere;
    }
    .alert-close { background: none; border: none; color: #991b1b; font-size: 1.1rem; line-height: 1; padding: 0; cursor: pointer; }
    .demo-row {
      margin-top: 1rem;
      padding-top: 1rem;
      border-top: 1px solid #f1f5f9;
      display: flex;
      justify-content: center;
      align-items: center;
      flex-wrap: wrap;
      gap: 0.35rem;
      font-size: 0.82rem;
      color: #64748b;
    }
    .demo-btn { background: none; border: none; color: #4f46e5; font-weight: 600; font-size: 0.82rem; cursor: pointer; padding: 0.1rem 0.25rem; }
    .demo-btn:hover { text-decoration: underline; }
    .auth-footer { margin-top: 0.85rem; text-align: center; font-size: 0.88rem; color: #475569; }
    .auth-footer a { color: #4f46e5; font-weight: 600; text-decoration: none; }
    .auth-footer a:hover { text-decoration: underline; }
    @keyframes cardIn {
      from { opacity: 0; transform: translateY(14px) scale(0.98); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }
    @keyframes spin {
      to { transform: rotate(360deg); }
    }
    @media (max-width: 480px) {
      .auth-card { padding: 1.6rem 1.25rem; border-radius: 14px; }
      h1 { font-size: 1.3rem; }
    }
  `],
})
export class LoginPageComponent {
  private readonly fb = inject(FormBuilder);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);

  loading = false;
  submitted = false;
  showPassword = false;
  error: string | null = null;

  form = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(6)]],
  });

  showError(controlName: 'email' | 'password'): boolean {
    const control = this.form.controls[controlName];
    return control.invalid && (control.touched || this.submitted);
  }

  fillDemo(): void {
    this.error = null;
    this.form.patchValue({ email: 'owner@devtrack.local', password: 'Password123!' });
    this.toast.info('Demo credentials filled. Tap Sign In to continue.');
  }

  submit(): void {
    this.submitted = true;
    this.error = null;
    this.form.markAllAsTouched();
    if (this.form.invalid) return;

    this.loading = true;
    const raw = this.form.getRawValue();
    this.auth.login({ email: raw.email.trim(), password: raw.password }).subscribe({
      next: (res) => {
        this.toast.success(`Welcome back, ${res.user.full_name}!`);
        this.router.navigate(['/dashboard']);
      },
      error: (err: { message?: string }) => {
        this.error = err.message ?? 'Invalid email or password. Please try again.';
        this.loading = false;
      },
    });
  }
}
