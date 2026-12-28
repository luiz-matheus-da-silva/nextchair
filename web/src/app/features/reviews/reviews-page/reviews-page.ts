import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { LucideChevronRight, LucideLoaderCircle, LucideStar } from '@lucide/angular';
import { Api, ReviewedTitle } from '../../../core/api/api';
import { I18n } from '../../../core/i18n/i18n';
import { Poster } from '../../../shared/ui/poster/poster';
import { byDay } from './by-day';
import { titleLink } from '../../../core/seo/title-link';

const STARS = [1, 2, 3, 4, 5];

/** What you have said, the last written first, under the day it was written. Each row opens the title (FR-90). */
@Component({
  selector: 'app-reviews-page',
  imports: [RouterLink, Poster, LucideChevronRight, LucideLoaderCircle, LucideStar],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './reviews-page.html',
  styleUrl: './reviews-page.css',
})
export class ReviewsPage {
  protected readonly link = titleLink;
  private readonly api = inject(Api);
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly allStars = STARS;
  protected readonly items = signal<readonly ReviewedTitle[] | null>(null);
  protected readonly total = signal(0);
  protected readonly cursor = signal<string | null>(null);
  protected readonly busy = signal(false);
  protected readonly failed = signal(false);
  protected readonly days = computed(() => byDay(this.items() ?? [], this.i18n.language()));

  constructor() {
    this.load();
  }

  protected load(): void {
    this.busy.set(true);
    this.failed.set(false);
    this.api.reviews(this.cursor()).subscribe({
      next: (page) => {
        this.items.update((shown) => [...(shown ?? []), ...page.items]);
        this.cursor.set(page.next_cursor);
        this.total.set(page.total);
        this.busy.set(false);
      },
      error: () => {
        this.busy.set(false);
        this.failed.set(true);
      },
    });
  }
}
