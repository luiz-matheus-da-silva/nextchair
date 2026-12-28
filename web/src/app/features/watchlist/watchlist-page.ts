import {
  ChangeDetectionStrategy,
  Component,
  effect,
  inject,
  signal,
  untracked,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { LucideBookmark } from '@lucide/angular';
import { Api, TitleSummary } from '../../core/api';
import { Bookmarks } from '../../core/bookmarks';
import { I18n } from '../../core/i18n';
import { TitleCard } from '../../shared/ui/title-card';

/** Everything saved for later (FR-77). */
@Component({
  selector: 'app-watchlist-page',
  imports: [RouterLink, TitleCard, LucideBookmark],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h1>{{ t('myList') }}</h1>
    @if (failed()) {
      <p role="alert">{{ t('titlesFailed') }}</p>
      <button type="button" class="quiet" (click)="load()">{{ t('tryAgain') }}</button>
    } @else if (items(); as list) {
      @if (list.length) {
        <p class="hint">{{ t('titleCount', { n: list.length }) }}</p>
        <div class="grid">
          @for (title of list; track title.id) {
            <app-title-card [title]="title" class="enter" [style.--i]="$index % 12" />
          }
        </div>
      } @else {
        <div class="empty">
          <svg lucideBookmark [size]="48" [strokeWidth]="1.5"></svg>
          <h2>{{ t('emptyList') }}</h2>
          <p>{{ t('emptyListText') }}</p>
          <a routerLink="/browse">{{ t('browseTitles') }}</a>
        </div>
      }
    } @else {
      <p class="visually-hidden" role="status">{{ t('loading') }}</p>
      <div class="grid">
        @for (n of [1, 2, 3, 4]; track n) {
          <div class="skeleton poster"></div>
        }
      </div>
    }
  `,
  styles: `
    :host {
      display: block;
      padding-bottom: 24px;
    }
    .empty {
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 64px 0;
      text-align: center;
      color: var(--ink-muted);
    }
    .empty h2 {
      margin: 16px 0 4px;
      color: var(--ink);
    }
    a {
      display: inline-flex;
      align-items: center;
      min-height: 44px;
      color: var(--accent);
      font-weight: 600;
    }
  `,
})
export class WatchlistPage {
  private readonly api = inject(Api);
  private readonly i18n = inject(I18n);
  private readonly bookmarks = inject(Bookmarks);
  protected readonly t = this.i18n.t;
  protected readonly items = signal<readonly TitleSummary[] | null>(null);
  protected readonly failed = signal(false);

  constructor() {
    // Loads now, and again after a removal, an undo or a change of language.
    effect(() => {
      this.i18n.language();
      this.bookmarks.version();
      untracked(() => this.load());
    });
  }

  protected load(): void {
    this.failed.set(false);
    this.api.watchlist().subscribe({
      next: (items) => this.items.set(items),
      error: () => this.failed.set(true),
    });
  }
}
