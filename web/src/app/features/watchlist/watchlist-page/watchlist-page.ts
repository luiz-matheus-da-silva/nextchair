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
import { Api, TitleSummary } from '../../../core/api/api';
import { Bookmarks } from '../../../core/watchlist/bookmarks';
import { I18n } from '../../../core/i18n/i18n';
import { TitleCard } from '../../../shared/ui/title-card/title-card';

/** Everything saved for later (FR-77). */
@Component({
  selector: 'app-watchlist-page',
  imports: [RouterLink, TitleCard, LucideBookmark],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './watchlist-page.html',
  styleUrl: './watchlist-page.css',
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
