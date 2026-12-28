import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { LucideCheck, LucideTriangleAlert, LucideX } from '@lucide/angular';
import { I18n } from '../../../core/i18n/i18n';
import { LIFETIME, Toast, Toasts } from '../../../core/notices/toasts';

/** Where the notices appear. The region is always there, so that screen readers hear them. */
@Component({
  selector: 'app-toast-host',
  imports: [LucideCheck, LucideTriangleAlert, LucideX],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './toast-host.html',
  styleUrl: './toast-host.css',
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
