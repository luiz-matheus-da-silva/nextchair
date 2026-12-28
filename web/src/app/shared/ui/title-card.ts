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
import { TitleSummary } from '../../core/api';
import { Bookmarks } from '../../core/bookmarks';
import { Poster } from './poster';

/** A poster with what is yours on it: your stars and a save button. */
import { I18n } from '../../core/i18n';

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
  template: `
    <div class="frame">
      <a [routerLink]="['/titles', title().id]" tabindex="-1" aria-hidden="true">
        <app-poster [title]="title()" />
      </a>
      <button
        type="button"
        class="save"
        [class.on]="saved()"
        [attr.aria-pressed]="saved()"
        [attr.aria-label]="t('onWatchlist', { name: title().name })"
        [disabled]="busy()"
        (click)="toggle()"
      >
        @if (busy()) {
          <svg lucideLoaderCircle class="spin" [size]="20"></svg>
        } @else if (saved()) {
          <svg lucideBookmarkCheck [class.pop]="touched()" [size]="20"></svg>
        } @else {
          <svg lucideBookmark [class.pop]="touched()" [size]="20"></svg>
        }
      </button>
      <span class="badge" [class.series]="title().kind === 'series'">
        @if (title().kind === 'movie') {
          <svg lucideFilm [size]="14"></svg>
        } @else {
          <svg lucideTv [size]="14"></svg>
        }
        {{ t(title().kind) }}
      </span>
      @if (title().stars; as stars) {
        <span class="stars">
          <svg lucideStar [size]="14"></svg> <span aria-hidden="true">{{ stars }}</span>
          <span class="visually-hidden">{{ t('ofFive', { n: stars }) }}</span>
        </span>
      }
    </div>
    @if (caption()) {
      <a class="name" [routerLink]="['/titles', title().id]" [attr.title]="title().name">
        {{ title().name }}
      </a>
      <span class="meta">{{ title().year }}</span>
      <ul class="tags">
        @for (genre of title().genres.slice(0, 2); track genre) {
          <li>{{ genreName(genre) }}</li>
        }
      </ul>
    }
    @if (reason(); as why) {
      <span class="reason">{{ why }}</span>
    }
  `,
  styles: `
    :host {
      display: flex;
      flex-direction: column;
      min-width: 0;
    }
    .frame {
      position: relative;
      aspect-ratio: 2 / 3;
      overflow: hidden;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
      transition:
        transform 150ms ease-out,
        border-color 150ms ease-out;
    }
    :host > .frame {
      flex: none;
    }
    .frame:hover {
      border-color: var(--accent);
      transform: translateY(-2px);
    }
    .frame a {
      display: flex;
      width: 100%;
      height: 100%;
      color: inherit;
      text-decoration: none;
    }
    .save {
      position: absolute;
      top: 6px;
      right: 6px;
      width: 44px;
      padding: 0;
      border-color: var(--line-strong);
      background: rgb(20 22 27 / 80%);
      color: var(--ink);
    }
    .save:hover:enabled {
      border-color: var(--accent);
      background: var(--paper);
    }
    .save.on {
      border-color: var(--accent);
      background: var(--accent);
      color: var(--accent-ink);
    }
    .save:disabled {
      opacity: 1;
    }
    .badge {
      position: absolute;
      top: 6px;
      left: 6px;
      display: flex;
      align-items: center;
      gap: 4px;
      padding: 2px 8px;
      border: 1px solid var(--line-strong);
      border-radius: var(--radius-control);
      background: rgb(20 22 27 / 85%);
      font-size: 0.75rem;
      font-weight: 700;
      pointer-events: none;
    }
    .badge.series {
      border-color: var(--series);
      color: var(--series);
    }
    .stars {
      position: absolute;
      top: 36px;
      left: 6px;
      display: flex;
      align-items: center;
      gap: 4px;
      padding: 2px 8px;
      border-radius: var(--radius-control);
      background: var(--accent);
      color: var(--accent-ink);
      font-size: 0.875rem;
      font-weight: 700;
    }
    .stars svg {
      fill: currentColor;
    }
    /* One line each, so that the cards in a row line up. */
    .name {
      overflow: hidden;
      white-space: nowrap;
      text-overflow: ellipsis;
      margin-top: 8px;
      color: var(--ink);
      font-weight: 700;
      line-height: 1.3;
      text-decoration: none;
    }
    .name:hover {
      text-decoration: underline;
    }
    .tags {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
      margin: 6px 0 0;
      padding: 0;
      list-style: none;
    }
    .tags li {
      padding: 0 8px;
      border: 1px solid var(--line);
      border-radius: 999px;
      background: var(--surface);
      color: var(--ink-muted);
      font-size: 0.75rem;
      line-height: 20px;
    }
    .meta,
    .reason {
      font-size: 0.875rem;
      color: var(--ink-muted);
    }
    .reason {
      margin-top: 4px;
      color: var(--ink);
    }
  `,
})
export class TitleCard {
  private readonly bookmarks = inject(Bookmarks);
  // The bounce answers a tap; it must not play just because a card appeared.
  protected readonly touched = signal(false);
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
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
