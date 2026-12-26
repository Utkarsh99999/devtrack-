import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { Organization, Project } from '../../core/models/api.models';
import { WorkspaceService } from '../../core/services/workspace.service';

@Component({
  selector: 'app-projects-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  template: `
    <div class="page">
      <h2>Projects</h2>

      <div class="card" *ngIf="org">
        <h3>Create Project in {{ org.name }}</h3>
        <form [formGroup]="form" (ngSubmit)="create()" class="row-form">
          <input formControlName="key" class="key-input" placeholder="KEY (e.g. WEB)" />
          <input formControlName="name" placeholder="Project name" />
          <input formControlName="description" placeholder="Description" />
          <button type="submit" class="btn-primary" [disabled]="form.invalid">Create</button>
        </form>
      </div>

      <div class="grid">
        <div class="card proj" *ngFor="let p of projects">
          <div class="key">{{ p.key }}</div>
          <h3>{{ p.name }}</h3>
          <p class="sub">{{ p.description || 'No description' }}</p>
          <a [routerLink]="['/projects', p.id, 'board']" class="btn-link">Open Kanban Board →</a>
        </div>
      </div>

      <div class="card" *ngIf="projects.length === 0">No projects yet. Create one above!</div>
    </div>
  `,
  styles: [`
    .page { display: flex; flex-direction: column; gap: 1.25rem; }
    h2 { margin: 0; font-size: 1.4rem; } h3 { margin: 0 0 .5rem; font-size: 1rem; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.15rem; min-width: 0; }
    .row-form { display: flex; gap: .6rem; flex-wrap: wrap; }
    input { padding: .6rem .7rem; border: 1px solid #cbd5e1; border-radius: 8px; flex: 1; min-width: 140px; min-height: 42px; }
    .key-input { max-width: 140px; }
    .btn-primary { background: #4f46e5; color: #fff; border: none; border-radius: 8px; padding: .6rem 1rem; min-height: 42px; font-weight: 600; cursor: pointer; }
    .btn-primary:disabled { opacity: .6; cursor: not-allowed; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 1rem; }
    .proj { overflow-wrap: anywhere; }
    .key { display: inline-block; font-size: .72rem; font-weight: 700; background: #eef2ff; color: #4338ca; padding: .15rem .5rem; border-radius: 6px; margin-bottom: .5rem; }
    .sub { color: #64748b; font-size: .88rem; margin: 0 0 .9rem; }
    .btn-link { color: #4f46e5; font-weight: 600; font-size: .88rem; text-decoration: none; display: inline-block; padding: .2rem 0; }
    @media (max-width: 640px) {
      h2 { font-size: 1.25rem; }
      .card { padding: 1rem; }
      .row-form { flex-direction: column; }
      .row-form input, .key-input, .row-form .btn-primary { width: 100%; max-width: none; min-width: 0; }
      .grid { grid-template-columns: 1fr; }
    }
  `],
})
export class ProjectsPageComponent implements OnInit {
  private readonly workspace = inject(WorkspaceService);
  private readonly fb = inject(FormBuilder);

  org: Organization | null = null;
  projects: Project[] = [];
  form = this.fb.nonNullable.group({
    key: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(16)]],
    name: ['', [Validators.required, Validators.minLength(2)]],
    description: [''],
  });

  ngOnInit(): void {
    this.workspace.listOrganizations().subscribe((orgs) => {
      if (orgs.length === 0) return;
      this.org = this.workspace.activeOrg ?? orgs[0];
      this.loadProjects();
    });
  }

  loadProjects(): void {
    if (!this.org) return;
    this.workspace.listProjects(this.org.id).subscribe((p) => (this.projects = p));
  }

  create(): void {
    if (!this.org) return;
    this.workspace.createProject(this.org.id, this.form.getRawValue()).subscribe(() => {
      this.form.reset();
      this.loadProjects();
    });
  }
}
