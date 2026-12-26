import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { AuthService } from '../../core/services/auth.service';
import { ToastService } from '../../core/services/toast.service';

@Component({
  selector: 'app-profile-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  template: `
    <div class="page">
      <h2>Profile &amp; Settings</h2>
      <div class="card">
        <div *ngIf="saved" class="ok">Profile updated!</div>
        <form [formGroup]="form" (ngSubmit)="save()">
          <label>Full Name</label>
          <input formControlName="full_name" />
          <label>Bio</label>
          <textarea formControlName="bio" rows="3"></textarea>
          <button class="btn-primary" type="submit" [disabled]="form.invalid">Save Profile</button>
        </form>
      </div>
    </div>
  `,
  styles: [`
    .page { display: flex; flex-direction: column; gap: 1rem; max-width: 560px; width: 100%; }
    h2 { margin: 0; font-size: 1.4rem; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.25rem; }
    label { display: block; font-weight: 600; font-size: .85rem; margin: .75rem 0 .25rem; }
    input, textarea { width: 100%; padding: .6rem .7rem; border: 1px solid #cbd5e1; border-radius: 8px; min-height: 42px; resize: vertical; }
    .btn-primary { margin-top: 1rem; background: #4f46e5; color: #fff; border: none; border-radius: 8px; padding: .65rem 1.1rem; min-height: 42px; font-weight: 600; cursor: pointer; }
    .btn-primary:disabled { opacity: .6; cursor: not-allowed; }
    .ok { background: #ecfdf5; color: #065f46; padding: .55rem .75rem; border-radius: 8px; font-size: .85rem; }
    @media (max-width: 480px) {
      h2 { font-size: 1.25rem; }
      .card { padding: 1rem; }
      .btn-primary { width: 100%; }
    }
  `],
})
export class ProfilePageComponent implements OnInit {
  private readonly auth = inject(AuthService);
  private readonly fb = inject(FormBuilder);
  private readonly toast = inject(ToastService);

  saved = false;
  form = this.fb.nonNullable.group({
    full_name: ['', [Validators.required, Validators.minLength(2)]],
    bio: [''],
  });

  ngOnInit(): void {
    const user = this.auth.currentUser;
    if (user) {
      this.form.patchValue({ full_name: user.full_name, bio: user.bio ?? '' });
    }
  }

  save(): void {
    this.saved = false;
    this.auth.updateProfile(this.form.getRawValue()).subscribe({
      next: () => {
        this.saved = true;
        this.toast.success('Profile updated.');
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Could not update profile.'),
    });
  }
}
