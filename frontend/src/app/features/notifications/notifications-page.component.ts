import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';

import { NotificationItem } from '../../core/models/api.models';
import { ToastService } from '../../core/services/toast.service';
import { WorkspaceService } from '../../core/services/workspace.service';

@Component({
  selector: 'app-notifications-page',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="page">
      <div class="head">
        <h2>Notifications <span class="count" *ngIf="unread > 0">{{ unread }} unread</span></h2>
        <button class="btn-secondary" (click)="markAll()" [disabled]="unread === 0">Mark all read</button>
      </div>

      <div class="card" *ngIf="items.length === 0">No notifications yet.</div>
      <div class="card notif" *ngFor="let n of items" [class.unread]="!n.is_read">
        <div>
          <strong>{{ n.title }}</strong>
          <p>{{ n.message }}</p>
          <span class="sub">{{ n.created_at | date : 'short' }}</span>
        </div>
        <button *ngIf="!n.is_read" class="btn-link" (click)="markRead(n.id)">Mark read</button>
      </div>
    </div>
  `,
  styles: [`
    .page { display: flex; flex-direction: column; gap: .9rem; }
    .head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .75rem; }
    h2 { margin: 0; font-size: 1.4rem; display: flex; align-items: center; flex-wrap: wrap; gap: .4rem; }
    .count { background: #ef4444; color: #fff; font-size: .75rem; padding: .15rem .55rem; border-radius: 999px; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1rem; min-width: 0; }
    .notif { display: flex; justify-content: space-between; align-items: center; gap: .75rem 1rem; }
    .notif > div { min-width: 0; overflow-wrap: anywhere; }
    .notif.unread { border-left: 4px solid #4f46e5; background: #f8fafc; }
    .notif p { margin: .25rem 0; color: #475569; font-size: .9rem; overflow-wrap: anywhere; }
    .sub { color: #94a3b8; font-size: .78rem; }
    .btn-secondary { background: #e2e8f0; border: none; border-radius: 8px; padding: .55rem .9rem; min-height: 40px; font-weight: 600; cursor: pointer; white-space: nowrap; }
    .btn-secondary:disabled { opacity: .6; cursor: not-allowed; }
    .btn-link { background: none; border: none; color: #4f46e5; font-weight: 600; cursor: pointer; padding: .25rem 0; white-space: nowrap; flex-shrink: 0; }
    @media (max-width: 480px) {
      h2 { font-size: 1.25rem; }
      .head .btn-secondary { width: 100%; }
      .notif { flex-direction: column; align-items: flex-start; }
    }
  `],
})
export class NotificationsPageComponent implements OnInit {
  private readonly workspace = inject(WorkspaceService);
  private readonly toast = inject(ToastService);
  items: NotificationItem[] = [];
  unread = 0;

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.workspace.listNotifications().subscribe((res) => {
      this.items = res.items;
      this.unread = res.unread;
    });
  }

  markRead(id: string): void {
    this.workspace.markNotificationRead(id).subscribe({
      next: () => {
        this.toast.success('Marked as read.');
        this.load();
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Action failed.'),
    });
  }

  markAll(): void {
    this.workspace.markAllNotificationsRead().subscribe({
      next: () => {
        this.toast.success('All notifications marked as read.');
        this.load();
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Action failed.'),
    });
  }
}
