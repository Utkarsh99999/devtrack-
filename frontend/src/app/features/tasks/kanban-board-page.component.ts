import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { Project, TaskItem } from '../../core/models/api.models';
import { ConfirmDialogService } from '../../core/services/confirm-dialog.service';
import { ToastService } from '../../core/services/toast.service';
import { WorkspaceService } from '../../core/services/workspace.service';

@Component({
  selector: 'app-kanban-board-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  template: `
    <div class="page">
      <div class="head">
        <div>
          <h2>{{ project ? project.key + ' · ' + project.name : 'Task Board' }}</h2>
          <a routerLink="/projects" class="back">← All Projects</a>
        </div>
      </div>

      <div class="card">
        <form [formGroup]="taskForm" (ngSubmit)="createTask()" class="row-form">
          <input formControlName="title" placeholder="New task title..." />
          <select formControlName="priority">
            <option value="low">low</option>
            <option value="medium">medium</option>
            <option value="high">high</option>
            <option value="urgent">urgent</option>
          </select>
          <select formControlName="status">
            <option *ngFor="let c of columns" [value]="c.key">{{ c.label }}</option>
          </select>
          <button class="btn-primary" type="submit" [disabled]="taskForm.invalid">Add Task</button>
        </form>
      </div>

      <div *ngIf="error" class="alert-err">{{ error }}</div>

      <div class="board">
        <div class="column" *ngFor="let col of columns">
          <div class="col-head">
            <span>{{ col.label }}</span>
            <span class="count">{{ byStatus(col.key).length }}</span>
          </div>

          <div class="task-card" *ngFor="let t of byStatus(col.key)">
            <div class="task-top">
              <span class="issue">{{ t.issue_key }}</span>
              <div class="top-right">
                <span class="prio" [class]="t.priority">{{ t.priority }}</span>
                <button
                  type="button"
                  class="mini-del"
                  title="Delete task"
                  aria-label="Delete task"
                  (click)="deleteTask(t)"
                >
                  ×
                </button>
              </div>
            </div>
            <a [routerLink]="['/tasks', t.id]" class="task-title">{{ t.title }}</a>
            <div class="task-meta" *ngIf="t.assignee_name">{{ t.assignee_name }}</div>
            <select class="status-select" [value]="t.status" (change)="moveTask(t, $any($event.target).value)">
              <option *ngFor="let c of columns" [value]="c.key">{{ c.label }}</option>
            </select>
          </div>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .page { display: flex; flex-direction: column; gap: 1rem; min-width: 0; }
    .head { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: .5rem; }
    h2 { margin: 0; font-size: 1.4rem; overflow-wrap: anywhere; } .back { font-size: .85rem; color: #4f46e5; text-decoration: none; display: inline-block; margin-top: .2rem; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: .9rem; min-width: 0; }
    .row-form { display: flex; gap: .5rem; flex-wrap: wrap; }
    input, select { padding: .55rem .65rem; border: 1px solid #cbd5e1; border-radius: 8px; min-height: 42px; background: #fff; }
    input { flex: 1; min-width: 180px; }
    .btn-primary { background: #4f46e5; color: #fff; border: none; border-radius: 8px; padding: .55rem 1rem; min-height: 42px; font-weight: 600; cursor: pointer; }
    .btn-primary:disabled { opacity: .6; cursor: not-allowed; }
    .alert-err { background: #fef2f2; color: #991b1b; padding: .6rem .8rem; border-radius: 8px; font-size: .85rem; overflow-wrap: anywhere; }
    .board { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: .85rem; align-items: start; }
    .column { background: #f1f5f9; border-radius: 10px; padding: .7rem; display: flex; flex-direction: column; gap: .6rem; min-height: 240px; min-width: 0; }
    .col-head { display: flex; justify-content: space-between; align-items: center; font-weight: 700; font-size: .82rem; text-transform: uppercase; color: #334155; }
    .count { background: #e2e8f0; padding: .05rem .45rem; border-radius: 999px; }
    .task-card { background: #fff; border: 1px solid #e2e8f0; border-radius: 8px; padding: .7rem; display: flex; flex-direction: column; gap: .4rem; min-width: 0; transition: box-shadow .18s ease, border-color .18s ease; }
    .task-card:hover { border-color: #cbd5e1; box-shadow: 0 4px 12px rgba(15, 23, 42, .06); }
    .task-top { display: flex; justify-content: space-between; align-items: center; gap: .4rem; font-size: .72rem; }
    .top-right { display: flex; align-items: center; gap: .3rem; }
    .mini-del { width: 24px; height: 24px; border: none; border-radius: 6px; background: transparent; color: #94a3b8; font-size: 1rem; line-height: 1; cursor: pointer; display: grid; place-items: center; padding: 0; }
    .mini-del:hover { background: #fef2f2; color: #dc2626; }
    .issue { color: #64748b; font-weight: 600; }
    .prio { padding: .08rem .4rem; border-radius: 999px; font-weight: 700; text-transform: uppercase; font-size: .65rem; flex-shrink: 0; }
    .prio.urgent { background: #fee2e2; color: #991b1b; } .prio.high { background: #ffedd5; color: #9a3412; }
    .prio.medium { background: #e0e7ff; color: #3730a3; } .prio.low { background: #f1f5f9; color: #475569; }
    .task-title { font-weight: 600; font-size: .88rem; color: #0f172a; text-decoration: none; overflow-wrap: anywhere; }
    .task-title:hover { color: #4f46e5; }
    .task-meta { font-size: .75rem; color: #64748b; overflow-wrap: anywhere; }
    .status-select { font-size: .78rem; padding: .35rem .45rem; min-height: 36px; width: 100%; }
    @media (max-width: 768px) {
      h2 { font-size: 1.25rem; }
      .board { display: flex; overflow-x: auto; scroll-snap-type: x mandatory; -webkit-overflow-scrolling: touch; padding-bottom: .75rem; gap: .75rem; }
      .column { flex: 0 0 82vw; max-width: 300px; scroll-snap-align: start; min-height: 180px; }
    }
    @media (max-width: 640px) {
      .row-form { flex-direction: column; }
      .row-form input, .row-form select, .row-form .btn-primary { width: 100%; min-width: 0; }
    }
  `],
})
export class KanbanBoardPageComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly workspace = inject(WorkspaceService);
  private readonly fb = inject(FormBuilder);
  private readonly confirm = inject(ConfirmDialogService);
  private readonly toast = inject(ToastService);

  readonly columns = [
    { key: 'backlog', label: 'Backlog' },
    { key: 'todo', label: 'To Do' },
    { key: 'in_progress', label: 'In Progress' },
    { key: 'in_review', label: 'In Review' },
    { key: 'done', label: 'Done' },
  ];

  projectId = '';
  project: Project | null = null;
  tasks: TaskItem[] = [];
  error: string | null = null;

  taskForm = this.fb.nonNullable.group({
    title: ['', [Validators.required, Validators.minLength(2)]],
    priority: ['medium'],
    status: ['todo'],
  });

  ngOnInit(): void {
    this.projectId = this.route.snapshot.paramMap.get('projectId') ?? '';
    this.workspace.getProject(this.projectId).subscribe((p) => (this.project = p));
    this.loadTasks();
  }

  loadTasks(): void {
    this.workspace.listTasks(this.projectId).subscribe((t) => (this.tasks = t));
  }

  byStatus(status: string): TaskItem[] {
    return this.tasks.filter((t) => t.status === status);
  }

  createTask(): void {
    this.error = null;
    this.workspace.createTask(this.projectId, this.taskForm.getRawValue()).subscribe({
      next: () => {
        this.taskForm.reset({ title: '', priority: 'medium', status: 'todo' });
        this.toast.success('Task added.');
        this.loadTasks();
      },
      error: (e: { message?: string }) => {
        this.error = e.message ?? 'Could not create task.';
        this.toast.error(this.error);
      },
    });
  }

  moveTask(task: TaskItem, status: TaskItem['status']): void {
    this.error = null;
    this.workspace.updateTask(task.id, { status }).subscribe({
      next: () => {
        this.toast.success(`${task.issue_key} moved.`);
        this.loadTasks();
      },
      error: (e: { message?: string }) => {
        this.error = e.message ?? 'Invalid status transition.';
        this.toast.error(this.error);
        this.loadTasks();
      },
    });
  }

  async deleteTask(task: TaskItem): Promise<void> {
    const confirmed = await this.confirm.confirm({
      title: `Delete ${task.issue_key}?`,
      message: `Are you sure you want to permanently delete "${task.title}"? This action cannot be undone.`,
      confirmText: 'Delete Task',
      cancelText: 'Cancel',
      variant: 'danger',
    });
    if (!confirmed) return;

    this.workspace.deleteTask(task.id).subscribe({
      next: () => {
        this.toast.success(`${task.issue_key} deleted.`);
        this.loadTasks();
      },
      error: (e: { message?: string }) => this.toast.error(e.message ?? 'Could not delete task.'),
    });
  }
}
