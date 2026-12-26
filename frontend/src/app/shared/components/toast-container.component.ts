import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';

import { ToastService } from '../../core/services/toast.service';

@Component({
  selector: 'app-toast-container',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="toast-stack" aria-live="polite" aria-atomic="true">
      <div
        *ngFor="let t of toast.toasts$ | async"
        class="toast"
        [class]="t.type"
        role="status"
      >
        <span class="dot" aria-hidden="true"></span>
        <span class="msg">{{ t.message }}</span>
        <button type="button" class="close" (click)="toast.dismiss(t.id)" aria-label="Dismiss">
          ×
        </button>
      </div>
    </div>
  `,
  styles: [`
    .toast-stack {
      position: fixed;
      top: 1rem;
      right: 1rem;
      z-index: 1100;
      display: flex;
      flex-direction: column;
      gap: 0.55rem;
      width: min(360px, calc(100vw - 2rem));
      pointer-events: none;
    }

    .toast {
      pointer-events: auto;
      display: flex;
      align-items: center;
      gap: 0.65rem;
      background: #0f172a;
      color: #f8fafc;
      border: 1px solid rgba(148, 163, 184, 0.22);
      border-radius: 12px;
      padding: 0.78rem 0.9rem;
      font-size: 0.88rem;
      font-weight: 500;
      box-shadow: 0 14px 35px rgba(15, 23, 42, 0.28);
      animation: toastSlideIn 0.26s cubic-bezier(0.22, 1, 0.36, 1);
    }

    .dot {
      width: 8px;
      height: 8px;
      border-radius: 999px;
      flex-shrink: 0;
      background: #818cf8;
    }

    .toast.success .dot { background: #34d399; }
    .toast.error .dot { background: #f87171; }
    .toast.info .dot { background: #60a5fa; }

    .msg {
      flex: 1;
      line-height: 1.4;
      overflow-wrap: anywhere;
    }

    .close {
      background: none;
      border: none;
      color: #94a3b8;
      font-size: 1.15rem;
      line-height: 1;
      padding: 0 0.15rem;
      cursor: pointer;

      &:hover {
        color: #fff;
      }
    }

    @keyframes toastSlideIn {
      from { opacity: 0; transform: translateY(-10px) scale(0.96); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }

    @media (max-width: 640px) {
      .toast-stack {
        top: auto;
        right: 0.75rem;
        left: 0.75rem;
        bottom: calc(0.85rem + env(safe-area-inset-bottom));
        width: auto;
      }

      @keyframes toastSlideIn {
        from { opacity: 0; transform: translateY(14px) scale(0.96); }
        to { opacity: 1; transform: translateY(0) scale(1); }
      }
    }
  `],
})
export class ToastContainerComponent {
  readonly toast = inject(ToastService);
}
