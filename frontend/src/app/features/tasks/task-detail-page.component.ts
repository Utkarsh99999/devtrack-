import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { TaskAttachment, TaskComment, TaskItem } from '../../core/models/api.models';
import { ConfirmDialogService } from '../../core/services/confirm-dialog.service';
import { ToastService } from '../../core/services/toast.service';
import { WorkspaceService } from '../../core/services/workspace.service';

@Component({
  selector: 'app-task-detail-page',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  template: `
    <div class="page" *ngIf="task">
      <div class="head">
        <div>
          <span class="issue">{{ task.issue_key }}</span>
          <h2>{{ task.title }}</h2>
          <a [routerLink]="['/projects', task.project_id, 'board']" class="back">← Back to Board</a>
        </div>
        <div class="head-actions">
          <span class="badge">{{ task.status }}</span>
          <button type="button" class="btn-danger-outline" (click)="deleteTask()">Delete</button>
        </div>
      </div>

      <div class="card">
        <h3>Details</h3>
        <p>{{ task.description || 'No description provided.' }}</p>
        <div class="meta">
          <span><strong>Priority:</strong> {{ task.priority }}</span>
          <span><strong>Assignee:</strong> {{ task.assignee_name || 'Unassigned' }}</span>
          <span *ngIf="task.completed_at"><strong>Completed:</strong> {{ task.completed_at | date : 'medium' }}</span>
        </div>
      </div>

      <div class="card">
        <h3>Attachments ({{ attachments.length }})</h3>
        <input type="file" (change)="onFile($event)" />
        <div class="item" *ngFor="let a of attachments">
          <div class="item-info">
            <span>{{ a.original_filename }} ({{ a.size_bytes }} bytes)</span>
            <span class="sub"> · {{ a.content_type }}</span>
          </div>
          <button
            type="button"
            class="btn-icon-danger"
            title="Delete attachment"
            aria-label="Delete attachment"
            (click)="deleteAttachment(a)"
          >
            <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M3 6h18" />
              <path d="M8 6V4h8v2" />
              <path d="M19 6l-1 14H6L5 6" />
            </svg>
          </button>
        </div>
      </div>

      <div class="card">
        <h3>Comments ({{ comments.length }})</h3>
        <div class="comment" *ngFor="let c of comments">
          <div class="comment-head">
            <div>
              <strong>{{ c.author_name || 'User' }}</strong>
              <span class="sub"> · {{ c.created_at | date : 'short' }}</span>
            </div>
            <button
              type="button"
              class="btn-icon-danger"
              title="Delete comment"
              aria-label="Delete comment"
              (click)="deleteComment(c)"
            >
              <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M3 6h18" />
                <path d="M8 6V4h8v2" />
                <path d="M19 6l-1 14H6L5 6" />
              </svg>
            </button>
          </div>
          <p>{{ c.body }}</p>
        </div>
        <form [formGroup]="commentForm" (ngSubmit)="addComment()" class="cform">
          <input formControlName="body" placeholder="Write a comment..." />
          <button class="btn-primary" type="submit" [disabled]="commentForm.invalid">Post</button>
        </form>
      </div>
    </div>
  `,
  styles: [`
    .page { display: flex; flex-direction: column; gap: 1rem; min-width: 0; }
    .head { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: .75rem; }
    .head > div:first-child { min-width: 0; }
    .head-actions { display: flex; align-items: center; gap: .5rem; flex-shrink: 0; }
    .issue { font-size: .78rem; color: #64748b; font-weight: 700; }
    h2 { margin: .2rem 0; font-size: 1.4rem; overflow-wrap: anywhere; } h3 { margin: 0 0 .75rem; font-size: 1rem; }
    .back { font-size: .85rem; color: #4f46e5; text-decoration: none; display: inline-block; }
    .badge { background: #eef2ff; color: #4338ca; padding: .3rem .75rem; border-radius: 999px; font-weight: 700; font-size: .78rem; text-transform: uppercase; }
    .btn-danger-outline { background: #fff; color: #dc2626; border: 1px solid #fecaca; border-radius: 8px; padding: .35rem .75rem; font-size: .82rem; font-weight: 600; cursor: pointer; min-height: 34px; }
    .btn-danger-outline:hover { background: #fef2f2; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.15rem; min-width: 0; }
    .card p { overflow-wrap: anywhere; line-height: 1.5; }
    input[type="file"] { max-width: 100%; font-size: .88rem; }
    .meta { display: flex; gap: .6rem 1.25rem; flex-wrap: wrap; font-size: .88rem; color: #475569; margin-top: .75rem; }
    .item { display: flex; justify-content: space-between; align-items: center; gap: .5rem; padding: .5rem 0; border-bottom: 1px solid #f1f5f9; font-size: .88rem; }
    .item-info { min-width: 0; overflow-wrap: anywhere; }
    .comment { padding: .6rem 0; border-bottom: 1px solid #f1f5f9; }
    .comment-head { display: flex; justify-content: space-between; align-items: center; gap: .5rem; }
    .comment p { margin: .25rem 0 0; overflow-wrap: anywhere; }
    .sub { color: #64748b; font-size: .8rem; overflow-wrap: anywhere; }
    .cform { display: flex; gap: .5rem; margin-top: .75rem; flex-wrap: wrap; }
    .cform input { flex: 1; min-width: 180px; padding: .6rem .7rem; border: 1px solid #cbd5e1; border-radius: 8px; min-height: 42px; }
    .btn-primary { background: #4f46e5; color: #fff; border: none; border-radius: 8px; padding: .6rem 1rem; min-height: 42px; font-weight: 600; cursor: pointer; }
    .btn-primary:disabled { opacity: .6; cursor: not-allowed; }
    @media (max-width: 480px) {
      h2 { font-size: 1.2rem; }
      .card { padding: 1rem; }
      .cform { flex-direction: column; }
      .cform input, .cform .btn-primary { width: 100%; min-width: 0; }
    }
  `],
})
export class TaskDetailPageComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly workspace = inject(WorkspaceService);
  private readonly fb = inject(FormBuilder);
  private readonly confirm = inject(ConfirmDialogService);
  private readonly toast = inject(ToastService);

  taskId = '';
  task: TaskItem | null = null;
  comments: TaskComment[] = [];
  attachments: TaskAttachment[] = [];
  commentForm = this.fb.nonNullable.group({ body: ['', [Validators.required]] });

  ngOnInit(): void {
    this.taskId = this.route.snapshot.paramMap.get('taskId') ?? '';
    this.workspace.getTask(this.taskId).subscribe((t) => (this.task = t));
    this.loadComments();
    this.loadAttachments();
  }

  loadComments(): void {
    this.workspace.listComments(this.taskId).subscribe((c) => (this.comments = c));
  }

  loadAttachments(): void {
    this.workspace.listAttachments(this.taskId).subscribe((a) => (this.attachments = a));
  }

  addComment(): void {
    this.workspace.addComment(this.taskId, this.commentForm.getRawValue().body).subscribe({
      next: () => {
        this.commentForm.reset();
        this.toast.success('Comment posted.');
        this.loadComments();
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Could not post comment.'),
    });
  }

  async deleteComment(comment: TaskComment): Promise<void> {
    const confirmed = await this.confirm.confirm({
      title: 'Delete comment?',
      message: 'This comment will be permanently removed.',
      confirmText: 'Delete',
      cancelText: 'Cancel',
      variant: 'danger',
    });
    if (!confirmed) return;

    this.workspace.deleteComment(comment.id).subscribe({
      next: () => {
        this.toast.success('Comment deleted.');
        this.loadComments();
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Could not delete comment.'),
    });
  }

  onFile(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    this.workspace.uploadAttachment(this.taskId, file).subscribe({
      next: () => {
        input.value = '';
        this.toast.success('Attachment uploaded.');
        this.loadAttachments();
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Upload failed.'),
    });
  }

  async deleteAttachment(attachment: TaskAttachment): Promise<void> {
    const confirmed = await this.confirm.confirm({
      title: 'Delete attachment?',
      message: `Permanently delete "${attachment.original_filename}"?`,
      confirmText: 'Delete',
      cancelText: 'Cancel',
      variant: 'danger',
    });
    if (!confirmed) return;

    this.workspace.deleteAttachment(attachment.id).subscribe({
      next: () => {
        this.toast.success('Attachment deleted.');
        this.loadAttachments();
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Could not delete attachment.'),
    });
  }

  async deleteTask(): Promise<void> {
    if (!this.task) return;
    const confirmed = await this.confirm.confirm({
      title: `Delete ${this.task.issue_key}?`,
      message: `This will permanently delete "${this.task.title}" and all its comments and attachments.`,
      confirmText: 'Delete Task',
      cancelText: 'Cancel',
      variant: 'danger',
    });
    if (!confirmed) return;

    const projectId = this.task.project_id;
    this.workspace.deleteTask(this.task.id).subscribe({
      next: () => {
        this.toast.success(`${this.task?.issue_key ?? 'Task'} deleted.`);
        this.router.navigate(['/projects', projectId, 'board']);
      },
      error: (err: { message?: string }) => this.toast.error(err.message ?? 'Could not delete task.'),
    });
  }
}
