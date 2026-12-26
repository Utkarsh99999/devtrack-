import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { RouterLink } from '@angular/router';

import { DashboardSummary, Organization } from '../../core/models/api.models';
import { WorkspaceService } from '../../core/services/workspace.service';

@Component({
  selector: 'app-dashboard-page',
  standalone: true,
  imports: [CommonModule, RouterLink],
  template: `
    <div class="page">
      <div class="page-head">
        <div>
          <h2>Dashboard</h2>
          <p class="sub">{{ org ? org.name : 'Workspace overview' }}</p>
        </div>
        <a routerLink="/projects" class="btn-primary">Open Projects</a>
      </div>

      <div *ngIf="loading" class="card">Loading dashboard analytics...</div>
      <div *ngIf="error" class="alert-err">{{ error }}</div>

      <ng-container *ngIf="!loading && !org">
        <div class="card">
          <h3>No organization yet</h3>
          <p class="sub">Create your first organization to track projects and tasks.</p>
          <a routerLink="/organizations" class="btn-primary" style="display:inline-block;margin-top:.75rem">Create Organization</a>
        </div>
      </ng-container>

      <ng-container *ngIf="summary">
        <div class="stats-grid">
          <div class="stat-card"><div class="label">Projects</div><div class="val">{{ summary.total_projects }}</div></div>
          <div class="stat-card"><div class="label">Total Tasks</div><div class="val">{{ summary.total_tasks }}</div></div>
          <div class="stat-card"><div class="label">Pending</div><div class="val amber">{{ summary.pending_tasks }}</div></div>
          <div class="stat-card"><div class="label">Completed</div><div class="val green">{{ summary.completed_tasks }}</div></div>
          <div class="stat-card"><div class="label">Overdue</div><div class="val red">{{ summary.overdue_tasks }}</div></div>
        </div>

        <div class="two-col">
          <div class="card">
            <h3>Tasks by Status</h3>
            <div class="bar-row" *ngFor="let e of entries(summary.tasks_by_status)">
              <span class="name">{{ e.key }}</span>
              <span class="count">{{ e.value }}</span>
            </div>
            <p *ngIf="entries(summary.tasks_by_status).length === 0" class="sub">No tasks yet.</p>
          </div>

          <div class="card">
            <h3>Team Productivity (Completed)</h3>
            <div class="bar-row" *ngFor="let m of summary.team_productivity">
              <span class="name">{{ m.full_name }}</span>
              <span class="count">{{ m.completed_tasks }}</span>
            </div>
            <p *ngIf="summary.team_productivity.length === 0" class="sub">No completed tasks yet.</p>
          </div>
        </div>

        <div class="card">
          <h3>Recent Activity</h3>
          <div class="activity-row" *ngFor="let a of summary.recent_activity">
            <span class="badge">{{ a.action }}</span>
            <span class="entity">{{ a.entity_type }}</span>
            <span class="time">{{ a.created_at | date : 'short' }}</span>
          </div>
        </div>
      </ng-container>
    </div>
  `,
  styles: [`
    .page { display: flex; flex-direction: column; gap: 1.25rem; }
    .page-head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .75rem; }
    h2 { margin: 0; font-size: 1.45rem; }
    h3 { margin: 0 0 .85rem; font-size: 1rem; }
    .sub { margin: .25rem 0 0; color: #64748b; font-size: .9rem; }
    .btn-primary { background: #4f46e5; color: #fff; padding: .6rem 1rem; border-radius: 8px; text-decoration: none; font-size: .88rem; font-weight: 600; text-align: center; white-space: nowrap; }
    .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .85rem; }
    .stat-card, .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.15rem; min-width: 0; }
    .label { font-size: .78rem; color: #64748b; font-weight: 600; text-transform: uppercase; }
    .val { font-size: 1.8rem; font-weight: 700; margin-top: .35rem; color: #0f172a; }
    .val.green { color: #16a34a; } .val.red { color: #dc2626; } .val.amber { color: #d97706; }
    .two-col { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 1rem; }
    .bar-row, .activity-row { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .4rem .75rem; padding: .6rem 0; border-bottom: 1px solid #f1f5f9; font-size: .9rem; }
    .bar-row:last-child, .activity-row:last-child { border-bottom: none; }
    .name { min-width: 0; overflow-wrap: anywhere; }
    .count { font-weight: 700; background: #eef2ff; color: #4338ca; padding: .15rem .55rem; border-radius: 999px; font-size: .8rem; flex-shrink: 0; }
    .badge { background: #f1f5f9; padding: .2rem .55rem; border-radius: 6px; font-size: .78rem; font-weight: 600; }
    .entity { color: #475569; } .time { color: #94a3b8; font-size: .8rem; margin-left: auto; }
    .alert-err { background: #fef2f2; color: #991b1b; border: 1px solid #fecaca; padding: .75rem; border-radius: 8px; overflow-wrap: anywhere; }
    @media (max-width: 640px) {
      h2 { font-size: 1.25rem; }
      .page-head .btn-primary { width: 100%; }
      .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .65rem; }
      .stat-card { padding: .9rem; }
      .stat-card:last-child:nth-child(odd) { grid-column: 1 / -1; }
      .val { font-size: 1.5rem; }
      .two-col { grid-template-columns: 1fr; }
      .card { padding: 1rem; }
      .time { margin-left: 0; width: 100%; }
    }
  `],
})
export class DashboardPageComponent implements OnInit {
  private readonly workspace = inject(WorkspaceService);

  org: Organization | null = null;
  summary: DashboardSummary | null = null;
  loading = true;
  error: string | null = null;

  ngOnInit(): void {
    this.workspace.listOrganizations().subscribe({
      next: (orgs) => {
        if (orgs.length === 0) {
          this.loading = false;
          return;
        }
        this.org = this.workspace.activeOrg ?? orgs[0];
        this.workspace.getDashboard(this.org.id).subscribe({
          next: (sum) => {
            this.summary = sum;
            this.loading = false;
          },
          error: (e: { message?: string }) => {
            this.error = e.message ?? 'Failed to load dashboard.';
            this.loading = false;
          },
        });
      },
      error: (e: { message?: string }) => {
        this.error = e.message ?? 'Failed to load organizations.';
        this.loading = false;
      },
    });
  }

  entries(obj: Record<string, number>): Array<{ key: string; value: number }> {
    return Object.entries(obj).map(([key, value]) => ({ key, value }));
  }
}
