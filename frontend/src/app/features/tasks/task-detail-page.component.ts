import { CommonModule } from '@angular/common';
import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { TaskAttachment, TaskComment, TaskItem } from '../../core/models/api.models';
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
        <span class="badge">{{ task.status }}</span>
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
          <span>{{ a.original_filename }} ({{ a.size_bytes }} bytes)</span>
          <span class="sub">{{ a.content_type }}</span>
        </div>
      </div>

      <div class="card">
        <h3>Comments ({{ comments.length }})</h3>
        <div class="comment" *ngFor="let c of comments">
          <strong>{{ c.author_name || 'User' }}</strong>
          <span class="sub"> · {{ c.created_at | date : 'short' }}</span>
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
    .head > div { min-width: 0; }
    .issue { font-size: .78rem; color: #64748b; font-weight: 700; }
    h2 { margin: .2rem 0; font-size: 1.4rem; overflow-wrap: anywhere; } h3 { margin: 0 0 .75rem; font-size: 1rem; }
    .back { font-size: .85rem; color: #4f46e5; text-decoration: none; display: inline-block; }
    .badge { background: #eef2ff; color: #4338ca; padding: .25rem .7rem; border-radius: 999px; font-weight: 700; font-size: .8rem; text-transform: uppercase; flex-shrink: 0; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.15rem; min-width: 0; }
    .card p { overflow-wrap: anywhere; line-height: 1.5; }
    input[type="file"] { max-width: 100%; font-size: .88rem; }
    .meta { display: flex; gap: .6rem 1.25rem; flex-wrap: wrap; font-size: .88rem; color: #475569; margin-top: .75rem; }
    .item { display: flex; justify-content: space-between; flex-wrap: wrap; gap: .25rem .75rem; padding: .5rem 0; border-bottom: 1px solid #f1f5f9; font-size: .88rem; overflow-wrap: anywhere; }
    .comment { padding: .6rem 0; border-bottom: 1px solid #f1f5f9; }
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
  private readonly workspace = inject(WorkspaceService);
  private readonly fb = inject(FormBuilder);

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
    this.workspace.addComment(this.taskId, this.commentForm.getRawValue().body).subscribe(() => {
      this.commentForm.reset();
      this.loadComments();
    });
  }

  onFile(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    this.workspace.uploadAttachment(this.taskId, file).subscribe(() => this.loadAttachments());
  }
}
