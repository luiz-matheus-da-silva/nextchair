import {
  ChangeDetectionStrategy,
  Component,
  inject,
  input,
  linkedSignal,
  signal,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import {
  LucideBookmark,
  LucideBookmarkCheck,
  LucideFilm,
  LucideLoaderCircle,
  LucideTv,
  LucideStar,
} from '@lucide/angular';
import { TitleSummary } from '../../../core/api/api';
import { Bookmarks } from '../../../core/watchlist/bookmarks';
import { Poster } from '../poster/poster';

/** A poster with what is yours on it: your stars and a save button. */
import { I18n } from '../../../core/i18n/i18n';
import { titleLink } from '../../../core/seo/title-link';

@Component({
  selector: 'app-title-card',
  imports: [
    RouterLink,
    Poster,
    LucideBookmark,
    LucideBookmarkCheck,
    LucideFilm,
    LucideLoaderCircle,
    LucideTv,
    LucideStar,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './title-card.html',
  styleUrl: './title-card.css',
})
export class TitleCard {
  protected readonly link = titleLink;
  private readonly bookmarks = inject(Bookmarks);
  // The bounce answers a tap; it must not play just because a card appeared.
  protected readonly touched = signal(false);
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly decimal = this.i18n.decimal;
  protected readonly genreName = this.i18n.genre;
  readonly title = input.required<TitleSummary>();
  readonly reason = input<string | null>(null);
  readonly caption = input(true);
  protected readonly saved = linkedSignal(() => this.title().in_watchlist);
  protected readonly busy = signal(false);

  protected toggle(): void {
    const next = !this.saved();
    this.busy.set(true);
    this.bookmarks.set(this.title(), next).subscribe({
      next: () => {
        this.touched.set(true);
        this.saved.set(next);
        this.busy.set(false);
      },
      // The button keeps its old state, which is still the true one.
      error: () => this.busy.set(false),
    });
  }
}
