import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';

@Component({
  selector: 'app-forgot-password-page',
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

        <h1>Reset your password</h1>
        <p class="subtitle">Enter your account email and we'll generate a secure one-time reset token.</p>

        <div *ngIf="error" class="alert-err" role="alert">
          <span>{{ error }}</span>
          <button type="button" class="alert-close" (click)="error = null" aria-label="Dismiss error">×</button>
        </div>

        <div *ngIf="message" class="alert-ok" role="status">
          {{ message }}
          <div *ngIf="debugToken" class="token-box">
            <span>Dev token:</span>
            <code>{{ debugToken }}</code>
          </div>
        </div>

        <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
          <div class="field">
            <label for="fp-email">Account email</label>
            <input
              id="fp-email"
              type="email"
              formControlName="email"
              autocomplete="email"
              placeholder="name&#64;company.com"
              [class.invalid]="showError()"
            />
            <span *ngIf="showError()" class="field-err">
              {{ form.controls.email.hasError('required') ? 'Email is required.' : 'Please enter a valid email address.' }}
            </span>
          </div>

          <button class="btn-submit" type="submit" [disabled]="loading">
            <span *ngIf="loading" class="spinner" aria-hidden="true"></span>
            <span>{{ loading ? 'Sending...' : 'Request Reset Token' }}</span>
          </button>
        </form>

        <div class="auth-footer">
          <a routerLink="/auth/login">← Back to sign in</a>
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
    .subtitle { margin: 0 0 1.25rem; color: #64748b; font-size: 0.9rem; line-height: 1.5; }
    .field { margin-bottom: 0.95rem; }
    label { display: block; font-size: 0.84rem; font-weight: 600; color: #334155; margin-bottom: 0.35rem; }
    input {
      width: 100%;
      padding: 0.68rem 0.8rem;
      border: 1px solid #cbd5e1;
      border-radius: 10px;
      font-size: 0.94rem;
      min-height: 44px;
      color: #0f172a;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    input.invalid { border-color: #dc2626; background: #fffafa; }
    .field-err { display: block; color: #dc2626; font-size: 0.78rem; margin-top: 0.3rem; font-weight: 500; }
    .btn-submit {
      width: 100%;
      margin-top: 0.4rem;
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
    .alert-ok { background: #ecfdf5; color: #065f46; border: 1px solid #a7f3d0; padding: 0.75rem; border-radius: 10px; font-size: 0.85rem; margin-bottom: 1rem; line-height: 1.45; overflow-wrap: anywhere; }
    .token-box { margin-top: 0.5rem; padding-top: 0.5rem; border-top: 1px solid #a7f3d0; font-size: 0.8rem; }
    .token-box code { display: block; margin-top: 0.25rem; word-break: break-all; }
    .auth-footer { margin-top: 1.15rem; text-align: center; font-size: 0.88rem; }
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
export class ForgotPasswordPageComponent {
  private readonly fb = inject(FormBuilder);
  private readonly auth = inject(AuthService);
  private readonly toast = inject(ToastService);

  loading = false;
  submitted = false;
  error: string | null = null;
  message: string | null = null;
  debugToken: string | null = null;
  form = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
  });

  showError(): boolean {
    const control = this.form.controls.email;
    return control.invalid && (control.touched || this.submitted);
  }

  submit(): void {
    this.submitted = true;
    this.error = null;
    this.message = null;
    this.form.markAllAsTouched();
    if (this.form.invalid) return;

    this.loading = true;
    this.auth.forgotPassword(this.form.getRawValue().email.trim()).subscribe({
      next: (res) => {
        this.message = res.message;
        this.debugToken = res.debug_reset_token;
        this.toast.success('Reset instructions processed.');
        this.loading = false;
      },
      error: (err: { message?: string }) => {
        this.error = err.message ?? 'Could not process request. Please try again.';
        this.loading = false;
      },
    });
  }
}
