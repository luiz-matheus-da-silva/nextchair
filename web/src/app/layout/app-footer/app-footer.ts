import { ChangeDetectionStrategy, Component, effect, inject, signal } from '@angular/core';
import { AccountStore } from '../../core/account/account.store';
import { Api } from '../../core/api/api';
import { I18n } from '../../core/i18n/i18n';

@Component({
  selector: 'app-footer',
  imports: [],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './app-footer.html',
  styleUrl: './app-footer.css',
})
export class AppFooter {
  protected readonly t = inject(I18n).t;
  /** The credit is shown only where TMDB's images are (FR-71). */
  protected readonly posters = signal(false);

  constructor() {
    const api = inject(Api);
    const accounts = inject(AccountStore);
    effect(() => {
      if (accounts.account()) {
        api.facets().subscribe({
          next: (facets) => this.posters.set(facets.posters),
          error: () => undefined,
        });
      }
    });
  }
}
