import {
  ChangeDetectionStrategy,
  Component,
  computed,
  effect,
  inject,
  signal,
  untracked,
} from '@angular/core';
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
import { Api, TitleDetail, TitleSummary } from '../../core/api';
import { Bookmarks } from '../../core/bookmarks';
import { Poster, toneOf } from '../../shared/ui/poster';
import { TitleRow } from '../../shared/ui/title-row';
import { ReviewCard } from './review-card';

/** One title, its watchlist button and the user's review (FR-33). */
import { I18n } from '../../core/i18n';

@Component({
  selector: 'app-title-page',
  imports: [
    TitleRow,
    ReviewCard,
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
  template: `
    <a class="back" routerLink="/browse"
      ><svg lucideArrowLeft [size]="18"></svg> {{ t('browse') }}</a
    >
    @if (title(); as title) {
      <header class="hero" [attr.data-tone]="tone(title)">
        @if (title.backdrop) {
          <div class="wall" [style.background-image]="'url(' + title.backdrop + ')'"></div>
        }
        <div class="art">
          <app-poster [title]="title" [alt]="t('posterOf', { name: title.name })" [large]="true" />
        </div>
        <div class="head">
          <h1>{{ title.name }}</h1>
          @if (title.description) {
            <p class="tagline">{{ title.description }}</p>
          }
          <ul class="facts">
            <li class="kind">
              @if (title.kind === 'movie') {
                <svg lucideFilm [size]="14"></svg>
              } @else {
                <svg lucideTv [size]="14"></svg>
              }
              {{ t(title.kind) }}
            </li>
            <li><svg lucideCalendar [size]="16"></svg> {{ title.year }}</li>
            @if (title.stars) {
              <li class="mine"><svg lucideStar [size]="16"></svg> {{ title.stars }}/5</li>
            }
          </ul>
          <ul class="genres">
            @for (genre of title.genres; track genre) {
              <li>
                <a routerLink="/browse" [queryParams]="{ genre }">{{ genreName(genre) }}</a>
              </li>
            }
          </ul>
          <div class="actions">
            <button
              type="button"
              [class.quiet]="title.in_watchlist"
              [attr.aria-pressed]="title.in_watchlist"
              [disabled]="busy()"
              (click)="toggleWatchlist(title)"
            >
              @if (title.in_watchlist) {
                <svg lucideBookmarkCheck class="pop" [size]="18"></svg> {{ t('removeWatch') }}
              } @else {
                <svg lucideBookmark [size]="18"></svg> {{ t('addWatch') }}
              }
            </button>
            <button type="button" class="quiet" (click)="review.focus()">
              <svg lucidePenLine [size]="18"></svg> {{ t('yourReview') }}
            </button>
          </div>
        </div>
      </header>

      <div class="body">
        <div class="story">
          @if (title.synopsis) {
            <section>
              <h2><svg lucideText [size]="20"></svg> {{ t('synopsis') }}</h2>
              <p class="synopsis">{{ title.synopsis }}</p>
              <a class="source" [href]="title.synopsis_url" target="_blank" rel="noopener">
                {{ t('wikipedia') }}
              </a>
            </section>
          }
          @if (title.directors.length) {
            <section>
              <h2><svg lucideClapperboard [size]="20"></svg> {{ t('directedBy') }}</h2>
              <p>{{ title.directors.join(', ') }}</p>
            </section>
          }
          @if (title.cast.length) {
            <section>
              <h2><svg lucideUsers [size]="20"></svg> {{ t('cast') }}</h2>
              <ul class="cast">
                @for (person of title.cast; track person) {
                  <li>
                    <span class="initial" aria-hidden="true">{{ person.charAt(0) }}</span>
                    {{ person }}
                  </li>
                }
              </ul>
            </section>
          }
        </div>

        <app-review-card #review [title]="title" (changed)="apply($event)" />
      </div>
      @if (similar().length) {
        <app-title-row [heading]="t('moreLike')" [items]="similar()" />
      }
    } @else if (failed()) {
      <p role="alert">{{ t('titleFailed') }}</p>
    } @else {
      <p class="visually-hidden" role="status">{{ t('loading') }}</p>
      <div class="skeleton" style="height: 420px"></div>
    }
  `,
  styles: `
    :host {
      display: block;
      padding-bottom: 32px;
    }
    .back {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      min-height: 44px;
      color: var(--accent);
    }
    .hero {
      --tone: #5a4522;
      position: relative;
      isolation: isolate;
      display: grid;
      grid-template-columns: 260px minmax(0, 1fr);
      align-items: end;
      gap: 40px;
      padding: 40px 32px 32px;
      overflow: hidden;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: linear-gradient(115deg, var(--tone), var(--surface) 65%);
      animation: arrive 240ms ease-out;
    }
    .hero[data-tone='1'] {
      --tone: #1f4a4a;
    }
    .hero[data-tone='2'] {
      --tone: #5c2f24;
    }
    .hero[data-tone='3'] {
      --tone: #24405c;
    }
    .hero[data-tone='4'] {
      --tone: #3f4a26;
    }
    .wall {
      position: absolute;
      inset: 0;
      z-index: -1;
      background-position: center 20%;
      background-size: cover;
    }
    /* Darkest where the words are. */
    .wall::after {
      content: '';
      position: absolute;
      inset: 0;
      background:
        linear-gradient(90deg, rgb(20 22 27 / 94%) 30%, rgb(20 22 27 / 40%)),
        linear-gradient(transparent 40%, rgb(20 22 27 / 85%));
    }
    .art {
      aspect-ratio: 2 / 3;
      overflow: hidden;
      border: 1px solid var(--line-strong);
      border-radius: var(--radius-card);
      box-shadow: 0 24px 56px rgb(0 0 0 / 60%);
    }
    h1 {
      margin: 0;
      font-size: clamp(2.25rem, 5vw, 4rem);
      line-height: 1.05;
      letter-spacing: -0.02em;
      text-wrap: balance;
    }
    .tagline {
      margin: 8px 0 0;
      color: var(--ink-muted);
      font-size: 1.125rem;
    }
    .tagline::first-letter {
      text-transform: uppercase;
    }
    ul {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 0;
      padding: 0;
      list-style: none;
    }
    .facts {
      gap: 16px;
      margin: 16px 0 12px;
    }
    .facts li {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .facts .kind {
      padding: 0 10px;
      border-radius: var(--radius-control);
      background: var(--ink);
      color: var(--paper);
      font-size: 0.875rem;
      font-weight: 700;
    }
    .facts .mine {
      color: var(--accent);
      font-weight: 700;
    }
    .mine svg {
      fill: currentColor;
    }
    .genres a {
      display: inline-flex;
      align-items: center;
      min-height: 44px;
      padding: 0 16px;
      border: 1px solid var(--line-strong);
      border-radius: 999px;
      background: rgb(20 22 27 / 50%);
      color: var(--ink);
      text-decoration: none;
      transition: border-color 150ms ease-out;
    }
    .genres a:hover {
      border-color: var(--accent);
      color: var(--accent);
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-top: 20px;
    }
    /* Reading on the left, your part on the right. */
    .body {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(320px, 420px);
      align-items: start;
      gap: 48px;
      margin-top: 32px;
    }
    section + section {
      margin-top: 32px;
    }
    h2 {
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 0 0 12px;
      font-size: 1.25rem;
    }
    h2 svg {
      color: var(--accent);
    }
    section p {
      max-width: 65ch;
      margin: 0;
    }
    .synopsis {
      white-space: pre-line;
      font-size: 1.0625rem;
      line-height: 1.7;
    }
    .source {
      display: inline-flex;
      align-items: center;
      min-height: 44px;
      color: var(--accent);
      font-size: 0.875rem;
    }
    .cast {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
      gap: 12px;
    }
    .cast li {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .initial {
      display: grid;
      flex: none;
      place-items: center;
      width: 40px;
      height: 40px;
      border: 1px solid var(--line-strong);
      border-radius: 50%;
      background: var(--surface);
      color: var(--accent);
      font-weight: 700;
    }
    @media (max-width: 900px) {
      .body {
        grid-template-columns: 1fr;
        gap: 32px;
      }
    }
    @media (max-width: 600px) {
      .hero {
        grid-template-columns: 1fr;
        justify-items: center;
        gap: 16px;
        padding: 24px 16px;
        text-align: center;
      }
      .wall::after {
        background: rgb(20 22 27 / 86%);
      }
      .art {
        width: 200px;
      }
      ul,
      .actions {
        justify-content: center;
      }
      .actions {
        flex-direction: column;
      }
    }
  `,
})
export class TitlePage {
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly genreName = this.i18n.genre;
  private readonly api = inject(Api);
  protected readonly tone = (title: TitleDetail) => toneOf(title.genres);
  protected readonly title = signal<TitleDetail | null>(null);
  protected readonly busy = signal(false);
  protected readonly failed = signal(false);
  private readonly bookmarks = inject(Bookmarks);

  protected readonly similar = signal<readonly TitleSummary[]>([]);

  constructor() {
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
      this.api.title(id).subscribe((title) => this.title.set(title));
      this.api.similar(id).subscribe((similar) => this.similar.set(similar));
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
    this.api.similar(id).subscribe((similar) => this.similar.set(similar));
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
