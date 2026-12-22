import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { forkJoin } from 'rxjs';

import { AppInfo, ReadinessStatus } from '../../core/models/api.models';
import { SystemHealthService } from '../../core/services/system-health.service';

@Component({
  selector: 'app-status-page',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './status-page.component.html',
  styleUrl: './status-page.component.scss',
})
export class StatusPageComponent implements OnInit {
  private readonly healthService = inject(SystemHealthService);

  loading = false;
  errorMessage: string | null = null;
  appInfo: AppInfo | null = null;
  readiness: ReadinessStatus | null = null;
  lastChecked: Date | null = null;

  ngOnInit(): void {
    this.refreshStatus();
  }

  refreshStatus(): void {
    this.loading = true;
    this.errorMessage = null;

    forkJoin({
      info: this.healthService.getAppInfo(),
      ready: this.healthService.getReadiness(),
    }).subscribe({
      next: ({ info, ready }) => {
        this.appInfo = info;
        this.readiness = ready;
        this.lastChecked = new Date();
        this.loading = false;
      },
      error: (err: { message?: string }) => {
        this.errorMessage =
          err.message ?? 'Unable to connect to the DevTrack backend API.';
        this.loading = false;
      },
    });
  }

  getCheckEntries(): Array<{ name: string; status: string }> {
    if (!this.readiness) {
      return [];
    }
    return Object.entries(this.readiness.checks).map(([name, status]) => ({
      name,
      status,
    }));
  }
}
