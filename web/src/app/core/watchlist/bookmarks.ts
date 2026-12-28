import { Injectable, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, tap } from 'rxjs';
import { Api, TitleSummary } from '../api/api';
import { I18n } from '../i18n/i18n';
import { Toasts } from '../notices/toasts';

/** The one way the screens change the watchlist, so that each change is announced alike. */
@Injectable({ providedIn: 'root' })
export class Bookmarks {
  private readonly api = inject(Api);
  private readonly toasts = inject(Toasts);
  private readonly router = inject(Router);
  private readonly t = inject(I18n).t;
  private readonly changes = signal(0);
  /** Grows with every saved change, for whoever shows the list. */
  readonly version = this.changes.asReadonly();

  set(title: TitleSummary, listed: boolean): Observable<unknown> {
    return this.api.setWatchlist(title.id, listed).pipe(
      tap({
        next: () => {
          this.changes.update((n) => n + 1);
          this.announce(title, listed);
        },
        error: () => this.toasts.show('error', this.t('saveFailed')),
      }),
    );
  }

  private announce(title: TitleSummary, listed: boolean): void {
    const text = this.t(listed ? 'savedToast' : 'removedToast', { name: title.name });
    const action = listed
      ? { label: this.t('view'), run: () => void this.router.navigateByUrl('/watchlist') }
      : {
          label: this.t('undo'),
          run: () => this.set(title, true).subscribe({ error: () => undefined }),
        };
    this.toasts.show('success', text, action);
  }
}
