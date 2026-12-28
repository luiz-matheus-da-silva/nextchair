import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { LucideCheck, LucideTriangleAlert, LucideX } from '@lucide/angular';
import { I18n } from '../../core/i18n';
import { LIFETIME, Toast, Toasts } from '../../core/toasts';

/** Where the notices appear. The region is always there, so that screen readers hear them. */
@Component({
  selector: 'app-toast-host',
  imports: [LucideCheck, LucideTriangleAlert, LucideX],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="stack" role="status">
      @for (toast of toasts.all(); track toast.id) {
        <div
          class="toast"
          (mouseenter)="toasts.hold(toast.id)"
          (mouseleave)="toasts.release(toast.id)"
          (focusin)="toasts.hold(toast.id)"
          (focusout)="toasts.release(toast.id)"
        >
          <span class="mark">
            @if (toast.kind === 'error') {
              <svg lucideTriangleAlert [size]="18"></svg>
            } @else {
              <svg lucideCheck [size]="18" [strokeWidth]="3"></svg>
            }
          </span>
          <span class="text">{{ toast.text }}</span>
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
          <i class="timer" aria-hidden="true" [style.animation-duration.ms]="lifetime"></i>
        </div>
      }
    </div>
  `,
  styles: `
    /* Bottom middle, above the phone's tabs. */
    .stack {
      position: fixed;
      bottom: calc(var(--tabs) + 16px);
      left: 50%;
      transform: translateX(-50%);
      z-index: 10;
      display: flex;
      flex-direction: column;
      gap: 8px;
      width: min(420px, calc(100vw - 32px));
    }
    .toast {
      position: relative;
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 10px 8px 12px 12px;
      overflow: hidden;
      border: 1px solid var(--accent);
      border-radius: var(--radius-card);
      background: var(--surface);
      box-shadow: 0 16px 40px rgb(0 0 0 / 55%);
      animation: slide-in 260ms cubic-bezier(0.23, 1, 0.32, 1);
    }
    .mark {
      display: grid;
      flex: none;
      place-items: center;
      width: 32px;
      height: 32px;
      border-radius: 50%;
      background: var(--accent);
      color: var(--accent-ink);
      animation: pop 360ms ease-out 120ms;
    }
    .text {
      flex: 1;
      font-weight: 600;
      line-height: 1.35;
    }
    button {
      border-color: transparent;
      background: transparent;
    }
    button:hover:enabled {
      background: var(--line);
    }
    .action {
      padding: 0 12px;
      color: var(--accent);
    }
    .close {
      width: 44px;
      padding: 0;
      color: var(--ink-muted);
    }
    /* How long it stays. It starts again when the pointer leaves. */
    .timer {
      position: absolute;
      bottom: 0;
      left: 0;
      width: 100%;
      height: 3px;
      background: var(--accent);
      transform-origin: left;
      animation: run-out linear forwards;
    }
    .toast:hover .timer,
    .toast:focus-within .timer {
      animation-name: none;
    }
    @keyframes run-out {
      to {
        transform: scaleX(0);
      }
    }
    @keyframes slide-in {
      from {
        opacity: 0;
        transform: translateY(16px) scale(0.96);
      }
    }
  `,
})
export class ToastHost {
  protected readonly toasts = inject(Toasts);
  protected readonly t = inject(I18n).t;
  protected readonly lifetime = LIFETIME;

  protected act(toast: Toast): void {
    this.toasts.dismiss(toast.id);
    toast.action?.run();
  }
}
