import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { Organization, OrgMember } from '../../core/models/api.models';
import { ConfirmDialogService } from '../../core/services/confirm-dialog.service';
import { ToastService } from '../../core/services/toast.service';
import { WorkspaceService } from '../../core/services/workspace.service';

@Component({
  selector: 'app-organizations-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  template: `
    <div class="page">
      <h2>Organizations &amp; Team</h2>

      <div class="two-col">
        <div class="card">
          <h3>Your Organizations</h3>
          <div class="org-row" *ngFor="let o of orgs" [class.active]="o.id === activeOrg?.id" (click)="selectOrg(o)">
            <div>
              <strong>{{ o.name }}</strong>
              <div class="sub">{{ o.slug }} · Role: {{ o.my_role }}</div>
            </div>
          </div>
          <p *ngIf="orgs.length === 0" class="sub">No organizations yet.</p>
        </div>

        <div class="card">
          <h3>Create Organization</h3>
          <form [formGroup]="createForm" (ngSubmit)="createOrg()">
            <input formControlName="name" placeholder="Organization name" />
            <input formControlName="description" placeholder="Short description" />
            <button type="submit" class="btn-primary" [disabled]="createForm.invalid">Create</button>
          </form>
        </div>
      </div>

      <div class="card" *ngIf="activeOrg">
        <div class="head">
          <h3>Members of {{ activeOrg.name }}</h3>
        </div>
        <div class="member-row" *ngFor="let m of members">
          <div class="member-info">
            <strong>{{ m.full_name }}</strong>
            <span class="sub"> ({{ m.email }})</span>
          </div>
          <div class="member-actions">
            <span class="role-pill">{{ m.role }}</span>
            <button
              *ngIf="canRemove(m)"
              type="button"
              class="btn-icon-danger"
              title="Remove member"
              aria-label="Remove member"
              (click)="removeMember(m)"
            >
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M3 6h18" />
                <path d="M8 6V4h8v2" />
                <path d="M19 6l-1 14H6L5 6" />
              </svg>
            </button>
          </div>
        </div>

        <form [formGroup]="inviteForm" (ngSubmit)="invite()" class="invite-form">
          <input formControlName="email" placeholder="colleague&#64;company.com" />
          <select formControlName="role">
            <option value="member">member</option>
            <option value="admin">admin</option>
            <option value="viewer">viewer</option>
          </select>
          <button type="submit" class="btn-primary" [disabled]="inviteForm.invalid">Invite</button>
        </form>
        <div *ngIf="inviteNotice" class="notice">{{ inviteNotice }}</div>
      </div>
    </div>
  `,
  styles: [`
    .page { display: flex; flex-direction: column; gap: 1.25rem; }
    h2 { margin: 0; font-size: 1.4rem; } h3 { margin: 0 0 .85rem; font-size: 1rem; }
    .two-col { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 1rem; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.15rem; min-width: 0; }
    .org-row { padding: .7rem; border-radius: 8px; cursor: pointer; border: 1px solid transparent; margin-bottom: .35rem; overflow-wrap: anywhere; transition: background .15s ease, border-color .15s ease; }
    .org-row:hover { background: #f8fafc; }
    .org-row.active { background: #eef2ff; border-color: #c7d2fe; }
    .member-row { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .4rem .75rem; padding: .6rem 0; border-bottom: 1px solid #f1f5f9; }
    .member-row:last-of-type { border-bottom: none; }
    .member-info { min-width: 0; overflow-wrap: anywhere; }
    .member-actions { display: flex; align-items: center; gap: .4rem; flex-shrink: 0; }
    .role-pill { font-size: .78rem; background: #f1f5f9; padding: .2rem .6rem; border-radius: 999px; font-weight: 600; flex-shrink: 0; }
    .sub { color: #64748b; font-size: .82rem; overflow-wrap: anywhere; }
    form { display: flex; flex-direction: column; gap: .6rem; }
    .invite-form { flex-direction: row; flex-wrap: wrap; margin-top: 1rem; }
    .invite-form input { flex: 1; min-width: 180px; }
    input, select { padding: .6rem .7rem; border: 1px solid #cbd5e1; border-radius: 8px; min-height: 42px; }
    .btn-primary { background: #4f46e5; color: #fff; border: none; border-radius: 8px; padding: .6rem 1rem; min-height: 42px; font-weight: 600; cursor: pointer; }
    .btn-primary:disabled { opacity: .6; cursor: not-allowed; }
    .notice { margin-top: .75rem; background: #ecfdf5; color: #065f46; padding: .6rem; border-radius: 8px; font-size: .82rem; word-break: break-all; }
    @media (max-width: 640px) {
      h2 { font-size: 1.25rem; }
      .two-col { grid-template-columns: 1fr; }
      .card { padding: 1rem; }
      .invite-form { flex-direction: column; }
      .invite-form input, .invite-form select, .invite-form .btn-primary { width: 100%; min-width: 0; }
    }
  `],
})
export class OrganizationsPageComponent implements OnInit {
  private readonly workspace = inject(WorkspaceService);
  private readonly fb = inject(FormBuilder);
  private readonly confirm = inject(ConfirmDialogService);
  private readonly toast = inject(ToastService);

  orgs: Organization[] = [];
  activeOrg: Organization | null = null;
  members: OrgMember[] = [];
  inviteNotice: string | null = null;

  createForm = this.fb.nonNullable.group({
    name: ['', [Validators.required, Validators.minLength(2)]],
    description: [''],
  });

  inviteForm = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
    role: ['member'],
  });

  ngOnInit(): void {
    this.load();
  }

  canRemove(member: OrgMember): boolean {
    if (member.role === 'owner') return false;
    return this.activeOrg?.my_role === 'owner' || this.activeOrg?.my_role === 'admin';
  }

  load(): void {
    this.workspace.listOrganizations().subscribe({
      next: (orgs) => {
        this.orgs = orgs;
        if (orgs.length > 0) {
          this.selectOrg(this.workspace.activeOrg ?? orgs[0]);
        }
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Could not load organizations.'),
    });
  }

  selectOrg(org: Organization): void {
    this.activeOrg = org;
    this.workspace.setActiveOrg(org);
    this.workspace.listOrgMembers(org.id).subscribe((m) => (this.members = m));
  }

  createOrg(): void {
    this.workspace.createOrganization(this.createForm.getRawValue()).subscribe({
      next: (org) => {
        this.createForm.reset();
        this.toast.success(`Organization "${org.name}" created.`);
        this.load();
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Could not create organization.'),
    });
  }

  invite(): void {
    if (!this.activeOrg) return;
    this.workspace.inviteMember(this.activeOrg.id, this.inviteForm.getRawValue()).subscribe({
      next: (res) => {
        this.inviteNotice = res.debug_invite_token
          ? `Invitation created! Dev token: ${res.debug_invite_token}`
          : 'Invitation sent!';
        this.toast.success('Invitation sent.');
        this.inviteForm.reset({ email: '', role: 'member' });
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Could not send invitation.'),
    });
  }

  async removeMember(member: OrgMember): Promise<void> {
    if (!this.activeOrg) return;
    const confirmed = await this.confirm.confirm({
      title: 'Remove team member?',
      message: `Remove ${member.full_name} (${member.email}) from ${this.activeOrg.name}? They will lose access immediately.`,
      confirmText: 'Remove',
      cancelText: 'Cancel',
      variant: 'danger',
    });
    if (!confirmed) return;

    this.workspace.removeOrgMember(this.activeOrg.id, member.user_id).subscribe({
      next: () => {
        this.toast.success(`${member.full_name} removed.`);
        if (this.activeOrg) this.selectOrg(this.activeOrg);
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Could not remove member.'),
    });
  }
}
