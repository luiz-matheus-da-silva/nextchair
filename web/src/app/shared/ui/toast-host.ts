import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { LucideCircleAlert, LucideCircleCheck, LucideX } from '@lucide/angular';
import { I18n } from '../../core/i18n';
import { Toast, Toasts } from '../../core/toasts';

/** Where the notices appear. The region is always there, so that screen readers hear them. */
@Component({
  selector: 'app-toast-host',
  imports: [LucideCircleAlert, LucideCircleCheck, LucideX],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="stack" role="status">
      @for (toast of toasts.all(); track toast.id) {
        <div class="toast" [class.error]="toast.kind === 'error'">
          @if (toast.kind === 'error') {
            <svg lucideCircleAlert [size]="20"></svg>
          } @else {
            <svg lucideCircleCheck [size]="20"></svg>
          }
          <span>{{ toast.text }}</span>
          @if (toast.action; as action) {
            <button type="button" class="action" (click)="act(toast)">{{ action.label }}</button>
          }
          <button
            type="button"
            class="close"
            [attr.aria-label]="t('close')"
            (click)="toasts.dismiss(toast.id)"
          >
            <svg lucideX [size]="18"></svg>
          </button>
        </div>
      }
    </div>
  `,
  styles: `
    /* Above the phone's tab bar. */
    .stack {
      position: fixed;
      right: 16px;
      bottom: 72px;
      z-index: 10;
      display: flex;
      flex-direction: column;
      gap: 8px;
      width: min(400px, calc(100vw - 32px));
    }
    @media (min-width: 601px) {
      .stack {
        bottom: 24px;
      }
    }
    .toast {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 8px 8px 8px 12px;
      border: 1px solid var(--line-strong);
      border-left: 4px solid var(--success);
      border-radius: var(--radius-control);
      background: var(--surface);
      box-shadow: 0 8px 24px rgb(0 0 0 / 45%);
      animation: slide-in 220ms ease-out;
    }
    .toast > svg {
      flex: none;
      color: var(--success);
    }
    .toast.error {
      border-left-color: var(--danger);
    }
    .toast.error > svg {
      color: var(--danger);
    }
    span {
      flex: 1;
    }
    button {
      border-color: transparent;
      background: transparent;
    }
    button:hover:enabled {
      border-color: var(--accent);
      background: transparent;
    }
    .action {
      padding: 0 8px;
      color: var(--accent);
    }
    .close {
      width: 44px;
      padding: 0;
      color: var(--ink-muted);
    }
    @keyframes slide-in {
      from {
        opacity: 0;
        transform: translateX(24px);
      }
    }
  `,
})
export class ToastHost {
  protected readonly toasts = inject(Toasts);
  protected readonly t = inject(I18n).t;

  protected act(toast: Toast): void {
    this.toasts.dismiss(toast.id);
    toast.action?.run();
  }
}
