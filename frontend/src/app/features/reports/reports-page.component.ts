import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';

import { Organization, ProjectReportRow } from '../../core/models/api.models';
import { ToastService } from '../../core/services/toast.service';
import { WorkspaceService } from '../../core/services/workspace.service';

@Component({
  selector: 'app-reports-page',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="page">
      <div class="head">
        <div>
          <h2>Reports &amp; CSV Export</h2>
          <p class="sub">{{ org ? org.name : 'Organization report' }}</p>
        </div>
        <button class="btn-primary" (click)="downloadCsv()" [disabled]="!org">Download Tasks CSV</button>
      </div>

      <div class="card">
        <table>
          <thead>
            <tr>
              <th>Key</th>
              <th>Project</th>
              <th>Status</th>
              <th>Total Tasks</th>
              <th>Completed</th>
              <th>Completion %</th>
            </tr>
          </thead>
          <tbody>
            <tr *ngFor="let r of rows">
              <td><code>{{ r.key }}</code></td>
              <td>{{ r.name }}</td>
              <td>{{ r.status }}</td>
              <td>{{ r.total_tasks }}</td>
              <td>{{ r.completed_tasks }}</td>
              <td>{{ r.completion_pct }}%</td>
            </tr>
          </tbody>
        </table>
        <p *ngIf="rows.length === 0" class="sub" style="margin-top:.75rem">No project data yet.</p>
      </div>
    </div>
  `,
  styles: [`
    .page { display: flex; flex-direction: column; gap: 1.25rem; min-width: 0; }
    .head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: .75rem; }
    h2 { margin: 0; font-size: 1.4rem; } .sub { margin: .25rem 0 0; color: #64748b; font-size: .9rem; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.15rem; overflow-x: auto; -webkit-overflow-scrolling: touch; min-width: 0; }
    table { width: 100%; border-collapse: collapse; font-size: .9rem; min-width: 540px; }
    th, td { text-align: left; padding: .65rem .6rem; border-bottom: 1px solid #f1f5f9; white-space: nowrap; }
    th { font-size: .78rem; text-transform: uppercase; color: #64748b; }
    .btn-primary { background: #4f46e5; color: #fff; border: none; border-radius: 8px; padding: .6rem 1rem; min-height: 42px; font-weight: 600; cursor: pointer; white-space: nowrap; }
    .btn-primary:disabled { opacity: .6; cursor: not-allowed; }
    @media (max-width: 640px) {
      h2 { font-size: 1.25rem; }
      .head .btn-primary { width: 100%; }
      .card { padding: .85rem; }
    }
  `],
})
export class ReportsPageComponent implements OnInit {
  private readonly workspace = inject(WorkspaceService);
  private readonly toast = inject(ToastService);
  org: Organization | null = null;
  rows: ProjectReportRow[] = [];

  ngOnInit(): void {
    this.workspace.listOrganizations().subscribe((orgs) => {
      if (orgs.length === 0) return;
      this.org = this.workspace.activeOrg ?? orgs[0];
      this.workspace.getProjectReport(this.org.id).subscribe((r) => (this.rows = r));
    });
  }

  downloadCsv(): void {
    if (!this.org) return;
    this.workspace.downloadTasksCsv(this.org.id).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'devtrack-tasks.csv';
        a.click();
        URL.revokeObjectURL(url);
        this.toast.success('CSV export downloaded.');
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'CSV export failed.'),
    });
  }
}
