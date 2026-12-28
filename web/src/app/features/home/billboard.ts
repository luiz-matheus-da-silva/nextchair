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
import { Suggested } from '../../core/api';
import { Bookmarks } from '../../core/bookmarks';
import { I18n } from '../../core/i18n';
import { Poster, toneOf } from '../../shared/ui/poster';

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
  template: `
    @if (pick().backdrop; as wall) {
      <div class="wall" [style.background-image]="'url(' + wall + ')'"></div>
    }
    <a class="art" [routerLink]="['/titles', pick().id]" tabindex="-1" aria-hidden="true">
      <app-poster [title]="pick()" [large]="true" />
    </a>
    <div class="about">
      <p class="eyebrow">
        <svg lucideSparkles [size]="16"></svg>
        {{ t(personal() ? 'tonight' : 'widelyKnown') }}
      </p>
      <h2>{{ pick().name }}</h2>
      <ul class="facts">
        <li class="kind">
          @if (pick().kind === 'movie') {
            <svg lucideFilm [size]="14"></svg>
          } @else {
            <svg lucideTv [size]="14"></svg>
          }
          {{ t(pick().kind) }}
        </li>
        <li>{{ pick().year }}</li>
        @for (genre of pick().genres.slice(0, 3); track genre) {
          <li class="genre">{{ genreName(genre) }}</li>
        }
      </ul>
      @if (pick().reason) {
        <p class="reason">{{ pick().reason }}.</p>
      }
      @if (pick().synopsis) {
        <p class="synopsis">{{ pick().synopsis }}</p>
      }
      <div class="actions">
        <a class="primary" [routerLink]="['/titles', pick().id]">
          <svg lucideInfo [size]="18"></svg> {{ t('details') }}
        </a>
        <button
          type="button"
          class="quiet"
          [attr.aria-pressed]="saved()"
          [disabled]="busy()"
          (click)="toggle()"
        >
          @if (busy()) {
            <svg lucideLoaderCircle class="spin" [size]="18"></svg>
          } @else if (saved()) {
            <svg lucideBookmarkCheck class="pop" [size]="18"></svg>
          } @else {
            <svg lucideBookmark [size]="18"></svg>
          }
          {{ t(saved() ? 'removeWatch' : 'addWatch') }}
        </button>
      </div>
      @if (!personal()) {
        <p class="note">
          {{ t('notPersonal') }} <a routerLink="/browse">{{ t('reviewFew') }}</a>
        </p>
      } @else if (reviews() < 3) {
        <p class="note">
          <a routerLink="/browse">{{ t('reviewMore') }}</a> {{ t('toSharpen') }}
        </p>
      }
    </div>
  `,
  styles: `
    :host {
      --tone: #5a4522;
      position: relative;
      isolation: isolate;
      display: grid;
      grid-template-columns: 240px minmax(0, 1fr);
      align-items: center;
      gap: 40px;
      margin-top: 24px;
      padding: 32px;
      overflow: hidden;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: linear-gradient(115deg, var(--tone), var(--surface) 60%);
      animation: arrive 240ms ease-out;
    }
    :host([data-tone='1']) {
      --tone: #1f4a4a;
    }
    :host([data-tone='2']) {
      --tone: #5c2f24;
    }
    :host([data-tone='3']) {
      --tone: #24405c;
    }
    :host([data-tone='4']) {
      --tone: #3f4a26;
    }
    /* A dark veil keeps the words readable over any picture. */
    .wall {
      position: absolute;
      inset: 0;
      z-index: -1;
      background-position: center 25%;
      background-size: cover;
    }
    .wall::after {
      content: '';
      position: absolute;
      inset: 0;
      background: linear-gradient(90deg, rgb(20 22 27 / 96%) 35%, rgb(20 22 27 / 62%));
    }
    .art {
      display: block;
      aspect-ratio: 2 / 3;
      overflow: hidden;
      border: 1px solid var(--line-strong);
      border-radius: var(--radius-card);
      box-shadow: 0 20px 48px rgb(0 0 0 / 55%);
      transition: transform 200ms ease-out;
    }
    .art:hover {
      transform: translateY(-4px);
    }
    .eyebrow {
      display: flex;
      align-items: center;
      gap: 6px;
      margin: 0 0 8px;
      color: var(--accent);
      font-weight: 700;
    }
    h2 {
      margin: 0;
      font-size: clamp(2rem, 5vw, 3.5rem);
      line-height: 1.05;
      letter-spacing: -0.02em;
      text-wrap: balance;
    }
    .facts {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      margin: 16px 0;
      padding: 0;
      list-style: none;
    }
    .facts li {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      line-height: 24px;
    }
    .facts .kind {
      padding: 0 8px;
      border-radius: var(--radius-control);
      background: var(--ink);
      color: var(--paper);
      font-size: 0.875rem;
      font-weight: 700;
    }
    .facts .genre {
      padding: 0 12px;
      border: 1px solid var(--line-strong);
      border-radius: 999px;
      font-size: 0.875rem;
    }
    .reason {
      margin: 0 0 8px;
      font-weight: 600;
    }
    .synopsis {
      display: -webkit-box;
      max-width: 62ch;
      margin: 0;
      overflow: hidden;
      -webkit-box-orient: vertical;
      -webkit-line-clamp: 3;
      line-height: 1.6;
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-top: 20px;
    }
    .primary {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      min-height: 44px;
      padding: 0 24px;
      border-radius: var(--radius-control);
      background: var(--accent);
      color: var(--accent-ink);
      font-weight: 600;
      text-decoration: none;
    }
    .primary:hover {
      background: var(--accent-hover);
    }
    .note {
      margin: 16px 0 0;
      color: var(--ink-muted);
      font-size: 0.875rem;
    }
    .note a {
      color: var(--accent);
    }
    @media (max-width: 600px) {
      :host {
        grid-template-columns: 1fr;
        justify-items: center;
        gap: 16px;
        padding: 20px 16px;
        text-align: center;
      }
      .wall::after {
        background: rgb(20 22 27 / 88%);
      }
      .art {
        width: 168px;
      }
      .eyebrow,
      .facts {
        justify-content: center;
      }
      .actions {
        flex-direction: column;
      }
      .primary {
        justify-content: center;
      }
    }
  `,
})
export class Billboard {
  private readonly i18n = inject(I18n);
  private readonly bookmarks = inject(Bookmarks);
  protected readonly t = this.i18n.t;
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
