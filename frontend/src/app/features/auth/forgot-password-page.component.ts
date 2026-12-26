import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { AuthService } from '../../core/services/auth.service';

@Component({
  selector: 'app-forgot-password-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  template: `
    <div class="auth-screen">
      <div class="auth-card">
        <div class="auth-brand"><span class="logo">DT</span> DevTrack</div>
        <h1>Reset your password</h1>
        <p class="muted">We'll generate a secure one-time reset token stored in Redis (30 min TTL).</p>
        <div *ngIf="message" class="alert-ok">
          {{ message }}
          <div *ngIf="debugToken" style="margin-top:.5rem">Dev token: <code>{{ debugToken }}</code></div>
        </div>
        <form [formGroup]="form" (ngSubmit)="submit()">
          <label>Account Email</label>
          <input type="email" formControlName="email" placeholder="you&#64;company.com" />
          <button class="btn-primary full" type="submit" [disabled]="loading || form.invalid">
            {{ loading ? 'Sending...' : 'Request Reset Token' }}
          </button>
        </form>
        <div class="auth-links"><a routerLink="/auth/login">← Back to sign in</a></div>
      </div>
    </div>
  `,
  styles: [`
    .auth-screen { min-height: 100vh; min-height: 100dvh; display: grid; place-items: center; background: #0f172a; padding: 1rem; }
    .auth-card { width: 100%; max-width: 420px; background: #fff; border-radius: 14px; padding: 2rem; box-shadow: 0 20px 50px rgba(0,0,0,.35); }
    .auth-brand { display: flex; align-items: center; gap: .6rem; font-weight: 700; font-size: 1.1rem; margin-bottom: 1rem; }
    .logo { width: 32px; height: 32px; flex-shrink: 0; border-radius: 8px; background: #4f46e5; color: #fff; display: grid; place-items: center; font-size: .85rem; }
    h1 { margin: 0 0 .35rem; font-size: 1.35rem; }
    .muted { color: #475569; font-size: .85rem; line-height: 1.5; }
    label { display: block; font-size: .85rem; font-weight: 600; margin: .75rem 0 .25rem; }
    input { width: 100%; padding: .65rem .75rem; border: 1px solid #cbd5e1; border-radius: 8px; font-size: .92rem; min-height: 44px; }
    .btn-primary.full { width: 100%; margin-top: 1.25rem; padding: .75rem; min-height: 44px; background: #4f46e5; color: #fff; border: none; border-radius: 8px; font-weight: 600; cursor: pointer; }
    .btn-primary:disabled { opacity: .6; cursor: not-allowed; }
    .alert-ok { background: #ecfdf5; color: #065f46; border: 1px solid #a7f3d0; padding: .7rem; border-radius: 8px; font-size: .83rem; margin: .75rem 0; word-break: break-all; }
    .auth-links { margin-top: 1rem; font-size: .85rem; }
    .auth-links a { color: #4f46e5; text-decoration: none; font-weight: 500; }
    @media (max-width: 480px) {
      .auth-card { padding: 1.5rem 1.25rem; border-radius: 12px; }
      h1 { font-size: 1.2rem; }
    }
  `],
})
export class ForgotPasswordPageComponent {
  private readonly fb = inject(FormBuilder);
  private readonly auth = inject(AuthService);

  loading = false;
  message: string | null = null;
  debugToken: string | null = null;
  form = this.fb.nonNullable.group({ email: ['', [Validators.required, Validators.email]] });

  submit(): void {
    this.loading = true;
    this.auth.forgotPassword(this.form.getRawValue().email).subscribe({
      next: (res) => {
        this.message = res.message;
        this.debugToken = res.debug_reset_token;
        this.loading = false;
      },
      error: () => {
        this.loading = false;
      },
    });
  }
}
