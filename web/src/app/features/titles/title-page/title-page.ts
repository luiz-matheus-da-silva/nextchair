import { preview } from '../../../shared/ui/images';
import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  effect,
  inject,
  signal,
  untracked,
} from '@angular/core';
import { Location } from '@angular/common';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import {
  LucideArrowLeft,
  LucideBookmark,
  LucideBookmarkCheck,
  LucideCalendar,
  LucideClapperboard,
  LucideFilm,
  LucidePenLine,
  LucideStar,
  LucideText,
  LucideTv,
  LucideUsers,
} from '@lucide/angular';
import { map, tap } from 'rxjs';
import { Api, TitleDetail, TitleSummary } from '../../../core/api/api';
import { Bookmarks } from '../../../core/watchlist/bookmarks';
import { Poster, toneOf } from '../../../shared/ui/poster/poster';
import { TitleRow } from '../../../shared/ui/title-row/title-row';
import { ReviewCard } from '../review-card/review-card';
import { PublicReviews } from '../public-reviews/public-reviews';
import { WhereToWatch } from '../where-to-watch/where-to-watch';

/** One title, its watchlist button and the user's review (FR-33). */
import { Viewing } from '../../chat/chat-dock/viewing';
import { PageMeta } from '../../../core/seo/page-meta';
import { titleLink } from '../../../core/seo/title-link';
import { I18n } from '../../../core/i18n/i18n';
import { Toasts } from '../../../core/notices/toasts';

@Component({
  selector: 'app-title-page',
  imports: [
    TitleRow,
    ReviewCard,
    PublicReviews,
    WhereToWatch,
    Poster,
    RouterLink,
    LucideArrowLeft,
    LucideBookmark,
    LucideBookmarkCheck,
    LucideCalendar,
    LucideClapperboard,
    LucideFilm,
    LucidePenLine,
    LucideStar,
    LucideText,
    LucideTv,
    LucideUsers,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './title-page.html',
  styleUrl: './title-page.css',
})
export class TitlePage {
  private readonly toasts = inject(Toasts);
  protected readonly preview = preview;
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly decimal = this.i18n.decimal;
  protected readonly genreName = this.i18n.genre;
  private readonly api = inject(Api);
  protected readonly tone = (title: TitleDetail) => toneOf(title.genres);
  protected readonly title = signal<TitleDetail | null>(null);
  protected readonly busy = signal(false);
  protected readonly failed = signal(false);
  private readonly bookmarks = inject(Bookmarks);

  protected readonly similar = signal<readonly TitleSummary[]>([]);

  constructor() {
    const meta = inject(PageMeta);
    const location = inject(Location);
    effect(() => {
      const title = this.title();
      if (!title) return;
      // The address takes the name in the language on screen, whichever link led here.
      const path = titleLink(title).join('/');
      if (location.path().split('?')[0] !== path) {
        location.replaceState(path);
      }
      meta.set({
        name: `${title.name} (${title.year})`,
        description: title.synopsis || title.description,
        path,
        index: false,
      });
    });
    const viewing = inject(Viewing);
    effect(() => viewing.title.set(this.title()?.name ?? null));
    inject(DestroyRef).onDestroy(() => viewing.title.set(null));
    // Following "More like this" changes the address while this page stays.
    inject(ActivatedRoute)
      .paramMap.pipe(
        map((params) => params.get('id') ?? ''),
        tap((id) => this.open(id)),
        takeUntilDestroyed(),
      )
      .subscribe();
    // A new language rewords the title and leaves the review being typed alone.
    effect(() => {
      this.i18n.language();
      untracked(() => this.reword());
    });
  }

  private reword(): void {
    const id = this.title()?.id;
    if (id) {
      this.api.title(id).subscribe({
        next: (title) => this.title.set(title),
        error: () => this.toasts.show('error', this.t('actionFailed')),
      });
      this.loadSimilar(id);
    }
  }

  private open(id: string): void {
    this.title.set(null);
    this.similar.set([]);
    this.failed.set(false);
    this.api.title(id).subscribe({
      next: (title) => this.title.set(title),
      error: () => this.failed.set(true),
    });
    this.loadSimilar(id);
  }

  private loadSimilar(id: string): void {
    this.api.similar(id).subscribe({
      next: (similar) => this.similar.set(similar),
      error: () => this.toasts.show('error', this.t('actionFailed')),
    });
  }

  protected apply(title: TitleDetail): void {
    this.title.set(title);
  }

  protected toggleWatchlist(title: TitleDetail): void {
    const listed = !title.in_watchlist;
    this.busy.set(true);
    this.bookmarks.set(title, listed).subscribe({
      next: () => {
        this.title.set({ ...title, in_watchlist: listed });
        this.busy.set(false);
      },
      // The toast already said so.
      error: () => this.busy.set(false),
    });
  }
}
