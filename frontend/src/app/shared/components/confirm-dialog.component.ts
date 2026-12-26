import { CommonModule } from '@angular/common';
import { Component, HostListener, inject } from '@angular/core';

import { ConfirmDialogService } from '../../core/services/confirm-dialog.service';

@Component({
  selector: 'app-confirm-dialog',
  standalone: true,
  imports: [CommonModule],
  template: `
    <ng-container *ngIf="dialog.state$ | async as state">
      <div
        *ngIf="state.open"
        class="dialog-backdrop"
        (click)="onCancel()"
        role="presentation"
      >
        <div
          class="dialog-panel"
          [class.danger]="state.variant === 'danger'"
          (click)="$event.stopPropagation()"
          role="alertdialog"
          aria-modal="true"
          [attr.aria-label]="state.title"
        >
          <div class="sheet-handle" aria-hidden="true"></div>
          <div class="dialog-icon" [class.danger]="state.variant === 'danger'">
            <svg *ngIf="state.variant === 'danger'" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M3 6h18" />
              <path d="M8 6V4h8v2" />
              <path d="M19 6l-1 14H6L5 6" />
              <path d="M10 11v6M14 11v6" />
            </svg>
            <svg *ngIf="state.variant !== 'danger'" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
              <polyline points="16 17 21 12 16 7" />
              <line x1="21" y1="12" x2="9" y2="12" />
            </svg>
          </div>
          <h3>{{ state.title }}</h3>
          <p>{{ state.message }}</p>
          <div class="dialog-actions">
            <button type="button" class="btn-cancel" (click)="onCancel()">
              {{ state.cancelText }}
            </button>
            <button
              type="button"
              class="btn-confirm"
              [class.danger]="state.variant === 'danger'"
              (click)="onConfirm()"
            >
              {{ state.confirmText }}
            </button>
          </div>
        </div>
      </div>
    </ng-container>
  `,
  styles: [`
    .dialog-backdrop {
      position: fixed;
      inset: 0;
      z-index: 1000;
      display: grid;
      place-items: center;
      padding: 1rem;
      background: rgba(15, 23, 42, 0.52);
      backdrop-filter: blur(4px);
      -webkit-backdrop-filter: blur(4px);
      animation: fadeIn 0.18s ease-out;
    }

    .dialog-panel {
      width: 100%;
      max-width: 400px;
      background: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 16px;
      padding: 1.5rem;
      box-shadow: 0 24px 60px rgba(15, 23, 42, 0.24);
      animation: popIn 0.24s cubic-bezier(0.22, 1, 0.36, 1);
    }

    .sheet-handle {
      display: none;
    }

    .dialog-icon {
      width: 44px;
      height: 44px;
      border-radius: 12px;
      display: grid;
      place-items: center;
      background: #eef2ff;
      color: #4f46e5;
      margin-bottom: 1rem;

      &.danger {
        background: #fef2f2;
        color: #dc2626;
      }
    }

    h3 {
      margin: 0 0 0.45rem;
      font-size: 1.12rem;
      font-weight: 700;
      color: #0f172a;
      letter-spacing: -0.01em;
    }

    p {
      margin: 0 0 1.35rem;
      font-size: 0.92rem;
      line-height: 1.55;
      color: #475569;
      overflow-wrap: anywhere;
    }

    .dialog-actions {
      display: flex;
      gap: 0.65rem;
      justify-content: flex-end;
    }

    .btn-cancel,
    .btn-confirm {
      border-radius: 10px;
      padding: 0.65rem 1.15rem;
      min-height: 44px;
      font-size: 0.9rem;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.12s ease, background 0.15s ease, filter 0.15s ease;
    }

    .btn-cancel {
      background: #f1f5f9;
      color: #334155;
      border: 1px solid #e2e8f0;

      &:hover {
        background: #e2e8f0;
      }
    }

    .btn-confirm {
      background: #4f46e5;
      color: #fff;
      border: none;

      &:hover {
        filter: brightness(0.94);
      }

      &.danger {
        background: #dc2626;
      }
    }

    .btn-cancel:active,
    .btn-confirm:active {
      transform: scale(0.97);
    }

    @keyframes fadeIn {
      from { opacity: 0; }
      to { opacity: 1; }
    }

    @keyframes popIn {
      from { opacity: 0; transform: translateY(10px) scale(0.96); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }

    @keyframes sheetUp {
      from { opacity: 0.6; transform: translateY(100%); }
      to { opacity: 1; transform: translateY(0); }
    }

    @media (max-width: 520px) {
      .dialog-backdrop {
        align-items: end;
        padding: 0;
      }

      .dialog-panel {
        max-width: none;
        border-radius: 20px 20px 0 0;
        padding: 0.75rem 1.25rem calc(1.35rem + env(safe-area-inset-bottom));
        animation: sheetUp 0.28s cubic-bezier(0.22, 1, 0.36, 1);
      }

      .sheet-handle {
        display: block;
        width: 38px;
        height: 4px;
        border-radius: 999px;
        background: #cbd5e1;
        margin: 0 auto 1.1rem;
      }

      .dialog-actions {
        flex-direction: column-reverse;
      }

      .btn-cancel,
      .btn-confirm {
        width: 100%;
      }
    }
  `],
})
export class ConfirmDialogComponent {
  readonly dialog = inject(ConfirmDialogService);

  onConfirm(): void {
    this.dialog.resolve(true);
  }

  onCancel(): void {
    this.dialog.resolve(false);
  }

  @HostListener('document:keydown.escape')
  onEscape(): void {
    this.dialog.resolve(false);
  }
}
