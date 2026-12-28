import { LucideArrowRight, LucidePlay } from '@lucide/angular';
import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { Observable } from 'rxjs';
import { AccountStore } from '../../../core/account/account.store';
import { I18n, Key } from '../../../core/i18n/i18n';

@Component({
  selector: 'app-account-page',
  imports: [LucideArrowRight, LucidePlay],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './account-page.html',
  styleUrl: './account-page.css',
})
export class AccountPage {
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  private readonly store = inject(AccountStore);
  private readonly router = inject(Router);
  protected readonly busy = signal(false);
  protected readonly error = signal<Key | null>(null);

  protected create(event: Event, name: string): void {
    event.preventDefault();
    if (name.trim()) {
      this.enter(this.store.create(name.trim()));
    }
  }

  protected use(event: Event, id: string): void {
    event.preventDefault();
    if (id.trim()) {
      this.enter(this.store.use(id.trim()));
    }
  }

  private enter(request: Observable<unknown>): void {
    this.busy.set(true);
    this.error.set(null);
    request.subscribe({
      next: () => void this.router.navigateByUrl('/'),
      error: (failure: HttpErrorResponse) => {
        this.busy.set(false);
        // Anything else is an outage, which has its own page.
        if (failure.status === 404 || failure.status === 422) {
          this.error.set('noAccount');
        }
      },
    });
  }
}
