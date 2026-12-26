import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { AbstractControl, FormBuilder, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';

function passwordsMatchValidator(group: AbstractControl): ValidationErrors | null {
  const password = group.get('password')?.value ?? '';
  const confirm = group.get('confirmPassword')?.value ?? '';
  if (!confirm) return null;
  return password === confirm ? null : { passwordMismatch: true };
}

@Component({
  selector: 'app-register-page',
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

        <h1>Create your account</h1>
        <p class="subtitle">Start managing projects and issues in seconds.</p>

        <div *ngIf="error" class="alert-err" role="alert">
          <span>{{ error }}</span>
          <button type="button" class="alert-close" (click)="error = null" aria-label="Dismiss error">×</button>
        </div>

        <form [formGroup]="form" (ngSubmit)="submit()" novalidate>
          <div class="field">
            <label for="reg-name">Full name</label>
            <input
              id="reg-name"
              type="text"
              formControlName="full_name"
              autocomplete="name"
              placeholder="Jane Doe"
              [class.invalid]="showError('full_name')"
            />
            <span *ngIf="showError('full_name')" class="field-err">
              {{ form.controls.full_name.hasError('required') ? 'Full name is required.' : 'Please enter at least 2 characters.' }}
            </span>
          </div>

          <div class="field">
            <label for="reg-email">Email address</label>
            <input
              id="reg-email"
              type="email"
              formControlName="email"
              autocomplete="email"
              placeholder="jane&#64;company.com"
              [class.invalid]="showError('email')"
            />
            <span *ngIf="showError('email')" class="field-err">
              {{ form.controls.email.hasError('required') ? 'Email is required.' : 'Please enter a valid email address.' }}
            </span>
          </div>

          <div class="field">
            <label for="reg-password">Password</label>
            <div class="input-wrap">
              <input
                id="reg-password"
                [type]="showPassword ? 'text' : 'password'"
                formControlName="password"
                autocomplete="new-password"
                placeholder="At least 8 characters"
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
            <div class="strength" *ngIf="passwordValue.length > 0">
              <div class="bars">
                <span [class.on]="strengthScore >= 1" [class]="strengthClass"></span>
                <span [class.on]="strengthScore >= 2" [class]="strengthClass"></span>
                <span [class.on]="strengthScore >= 3" [class]="strengthClass"></span>
                <span [class.on]="strengthScore >= 4" [class]="strengthClass"></span>
              </div>
              <span class="strength-label" [class]="strengthClass">{{ strengthLabel }}</span>
            </div>
            <span *ngIf="showError('password')" class="field-err">
              {{ form.controls.password.hasError('required') ? 'Password is required.' : 'Use at least 8 characters.' }}
            </span>
          </div>

          <div class="field">
            <label for="reg-confirm">Confirm password</label>
            <input
              id="reg-confirm"
              [type]="showPassword ? 'text' : 'password'"
              formControlName="confirmPassword"
              autocomplete="new-password"
              placeholder="Re-enter your password"
              [class.invalid]="showConfirmError()"
            />
            <span *ngIf="showConfirmError()" class="field-err">
              {{ form.controls.confirmPassword.hasError('required') ? 'Please confirm your password.' : 'Passwords do not match.' }}
            </span>
          </div>

          <button class="btn-submit" type="submit" [disabled]="loading">
            <span *ngIf="loading" class="spinner" aria-hidden="true"></span>
            <span>{{ loading ? 'Creating account...' : 'Create Account' }}</span>
          </button>
        </form>

        <div class="auth-footer">
          Already have an account? <a routerLink="/auth/login">Sign in</a>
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
      max-width: 430px;
      background: #fff;
      border-radius: 16px;
      padding: 2rem;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
      animation: cardIn 0.32s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .auth-brand { display: flex; align-items: center; gap: 0.7rem; margin-bottom: 1.4rem; }
    .logo { width: 38px; height: 38px; flex-shrink: 0; border-radius: 10px; background: #4f46e5; color: #fff; display: grid; place-items: center; font-weight: 700; font-size: 0.9rem; letter-spacing: 0.04em; }
    .brand-name { font-weight: 700; font-size: 1.05rem; color: #0f172a; line-height: 1.2; }
    .brand-sub { font-size: 0.75rem; color: #64748b; }
    h1 { margin: 0 0 0.3rem; font-size: 1.45rem; letter-spacing: -0.02em; color: #0f172a; }
    .subtitle { margin: 0 0 1.2rem; color: #64748b; font-size: 0.9rem; }
    .field { margin-bottom: 0.9rem; }
    label { display: block; font-size: 0.84rem; font-weight: 600; color: #334155; margin-bottom: 0.32rem; }
    .input-wrap { position: relative; }
    input {
      width: 100%;
      padding: 0.66rem 0.8rem;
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
    .strength { display: flex; align-items: center; gap: 0.6rem; margin-top: 0.45rem; }
    .bars { flex: 1; display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.25rem; }
    .bars span { height: 4px; border-radius: 999px; background: #e2e8f0; transition: background 0.2s ease; }
    .bars span.on.weak { background: #ef4444; }
    .bars span.on.fair { background: #f59e0b; }
    .bars span.on.good { background: #3b82f6; }
    .bars span.on.strong { background: #16a34a; }
    .strength-label { font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; min-width: 48px; text-align: right; }
    .strength-label.weak { color: #dc2626; }
    .strength-label.fair { color: #d97706; }
    .strength-label.good { color: #2563eb; }
    .strength-label.strong { color: #16a34a; }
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
    .auth-footer { margin-top: 1.15rem; text-align: center; font-size: 0.88rem; color: #475569; }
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
export class RegisterPageComponent {
  private readonly fb = inject(FormBuilder);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);

  loading = false;
  submitted = false;
  showPassword = false;
  error: string | null = null;

  form = this.fb.nonNullable.group(
    {
      full_name: ['', [Validators.required, Validators.minLength(2)]],
      email: ['', [Validators.required, Validators.email]],
      password: ['', [Validators.required, Validators.minLength(8)]],
      confirmPassword: ['', [Validators.required]],
    },
    { validators: passwordsMatchValidator }
  );

  get passwordValue(): string {
    return this.form.controls.password.value;
  }

  get strengthScore(): number {
    const p = this.passwordValue;
    let score = 0;
    if (p.length >= 8) score++;
    if (/[A-Z]/.test(p) && /[a-z]/.test(p)) score++;
    if (/\d/.test(p)) score++;
    if (/[^A-Za-z0-9]/.test(p)) score++;
    return score;
  }

  get strengthClass(): string {
    if (this.strengthScore <= 1) return 'weak';
    if (this.strengthScore === 2) return 'fair';
    if (this.strengthScore === 3) return 'good';
    return 'strong';
  }

  get strengthLabel(): string {
    if (this.strengthScore <= 1) return 'Weak';
    if (this.strengthScore === 2) return 'Fair';
    if (this.strengthScore === 3) return 'Good';
    return 'Strong';
  }

  showError(controlName: 'full_name' | 'email' | 'password'): boolean {
    const control = this.form.controls[controlName];
    return control.invalid && (control.touched || this.submitted);
  }

  showConfirmError(): boolean {
    const confirm = this.form.controls.confirmPassword;
    const interacted = confirm.touched || this.submitted;
    return interacted && (confirm.invalid || this.form.hasError('passwordMismatch'));
  }

  submit(): void {
    this.submitted = true;
    this.error = null;
    this.form.markAllAsTouched();
    if (this.form.invalid) return;

    this.loading = true;
    const raw = this.form.getRawValue();
    this.auth
      .register({
        full_name: raw.full_name.trim(),
        email: raw.email.trim(),
        password: raw.password,
      })
      .subscribe({
        next: (res) => {
          this.toast.success(`Account created! Welcome, ${res.user.full_name}.`);
          this.router.navigate(['/dashboard']);
        },
        error: (err: { message?: string }) => {
          this.error = err.message ?? 'Registration failed. Please check your details and try again.';
          this.loading = false;
        },
      });
  }
}
