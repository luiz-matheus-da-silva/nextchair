import { preview } from '../../../shared/ui/images';
import {
  ChangeDetectionStrategy,
  Component,
  computed,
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
  LucideInfo,
  LucideLoaderCircle,
  LucideSparkles,
  LucideTv,
} from '@lucide/angular';
import { Suggested } from '../../../core/api/api';
import { Bookmarks } from '../../../core/watchlist/bookmarks';
import { I18n } from '../../../core/i18n/i18n';
import { Poster, toneOf } from '../../../shared/ui/poster/poster';
import { titleLink } from '../../../core/seo/title-link';

/** The one pick the home page leads with (FR-72). */
@Component({
  selector: 'app-billboard',
  imports: [
    RouterLink,
    Poster,
    LucideBookmark,
    LucideBookmarkCheck,
    LucideFilm,
    LucideInfo,
    LucideLoaderCircle,
    LucideSparkles,
    LucideTv,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[attr.data-tone]': 'tone()' },
  templateUrl: './billboard.html',
  styleUrl: './billboard.css',
})
export class Billboard {
  protected readonly link = titleLink;
  protected readonly preview = preview;
  private readonly i18n = inject(I18n);
  private readonly bookmarks = inject(Bookmarks);
  protected readonly t = this.i18n.t;
  protected readonly decimal = this.i18n.decimal;
  protected readonly genreName = this.i18n.genre;
  readonly pick = input.required<Suggested>();
  readonly personal = input.required<boolean>();
  readonly reviews = input.required<number>();
  protected readonly tone = computed(() => toneOf(this.pick().genres));
  protected readonly saved = linkedSignal(() => this.pick().in_watchlist);
  protected readonly busy = signal(false);

  protected toggle(): void {
    const next = !this.saved();
    this.busy.set(true);
    this.bookmarks.set(this.pick(), next).subscribe({
      next: () => {
        this.saved.set(next);
        this.busy.set(false);
      },
      // The toast already said so.
      error: () => this.busy.set(false),
    });
  }
}
