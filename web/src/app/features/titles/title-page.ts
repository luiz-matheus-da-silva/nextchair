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
  LucideCheck,
  LucideClapperboard,
  LucideFilm,
  LucideLock,
  LucidePenLine,
  LucideStar,
  LucideText,
  LucideThumbsDown,
  LucideThumbsUp,
  LucideTrash2,
  LucideTv,
  LucideUsers,
} from '@lucide/angular';
import { Observable, map, tap } from 'rxjs';
import { Api, TitleDetail, TitleSummary } from '../../core/api';
import { Bookmarks } from '../../core/bookmarks';
import { Toasts } from '../../core/toasts';
import { Poster } from '../../shared/ui/poster';
import { TitleRow } from '../../shared/ui/title-row';

const STARS = [1, 2, 3, 4, 5];

/** One title, its watchlist button and the user's review (FR-33). */
import { I18n } from '../../core/i18n';

@Component({
  selector: 'app-title-page',
  imports: [
    TitleRow,
    Poster,
    RouterLink,
    LucideArrowLeft,
    LucideBookmark,
    LucideBookmarkCheck,
    LucideCalendar,
    LucideCheck,
    LucideClapperboard,
    LucideFilm,
    LucideLock,
    LucidePenLine,
    LucideStar,
    LucideText,
    LucideThumbsDown,
    LucideThumbsUp,
    LucideTrash2,
    LucideTv,
    LucideUsers,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <a class="back" routerLink="/browse"
      ><svg lucideArrowLeft [size]="18"></svg> {{ t('browse') }}</a
    >
    @if (title(); as title) {
      @if (title.backdrop) {
        <div class="backdrop" [style.background-image]="'url(' + title.backdrop + ')'"></div>
      }
      <div class="layout" [class.over]="title.backdrop">
        <div class="art">
          <app-poster [title]="title" [alt]="t('posterOf', { name: title.name })" [large]="true" />
        </div>
        <div class="facts">
          <h1>{{ title.name }}</h1>
          <ul class="meta">
            <li><svg lucideCalendar [size]="18"></svg> {{ title.year }}</li>
            <li>
              @if (title.kind === 'movie') {
                <svg lucideFilm [size]="18"></svg>
              } @else {
                <svg lucideTv [size]="18"></svg>
              }
              {{ t(title.kind) }}
            </li>
            @if (title.stars) {
              <li class="mine"><svg lucideStar [size]="18"></svg> {{ title.stars }}/5</li>
            }
          </ul>
          <ul class="chips">
            @for (genre of title.genres; track genre) {
              <li>
                <a routerLink="/browse" [queryParams]="{ genre }">{{ genreName(genre) }}</a>
              </li>
            }
          </ul>
          <button
            type="button"
            class="watch"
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

          @if (title.description) {
            <section>
              <h2><svg lucideText [size]="20"></svg> {{ t('synopsis') }}</h2>
              <p>{{ title.description }}</p>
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
              <ul class="chips plain">
                @for (person of title.cast; track person) {
                  <li>
                    <span>{{ person }}</span>
                  </li>
                }
              </ul>
            </section>
          }

          <form (submit)="save($event, title)">
            <h2><svg lucidePenLine [size]="20"></svg> {{ t('yourReview') }}</h2>
            <fieldset>
              <legend>{{ t('stars') }}</legend>
              @for (n of allStars; track n) {
                <label [class.filled]="n <= stars()">
                  <input
                    type="radio"
                    name="stars"
                    class="visually-hidden"
                    [value]="n"
                    [checked]="stars() === n"
                    (change)="stars.set(n)"
                  />
                  <svg lucideStar [size]="28"></svg>
                  <span class="visually-hidden">{{ t('ofFive', { n }) }}</span>
                </label>
              }
            </fieldset>
            <label for="review">{{ t('thoughts') }}</label>
            <textarea
              id="review"
              rows="4"
              maxlength="1000"
              [value]="text()"
              (input)="write($event)"
              aria-describedby="review-note"
            ></textarea>
            <p class="hint" id="review-note">
              <svg lucideLock [size]="14"></svg> {{ t('private') }}
            </p>
            <div class="actions">
              <button type="submit" [disabled]="busy() || !stars()">
                <svg lucideCheck [size]="18"></svg> {{ t('saveReview') }}
              </button>
              @if (title.review) {
                <button type="button" class="quiet" [disabled]="busy()" (click)="remove(title)">
                  <svg lucideTrash2 [size]="18"></svg> {{ t('deleteReview') }}
                </button>
              }
            </div>
            @if (title.review; as review) {
              @if (review.praised.length) {
                <p class="read">
                  <svg lucideThumbsUp [size]="18"></svg>
                  <strong>{{ t('praised') }}</strong> {{ review.praised.join(', ') }}
                </p>
              }
              @if (review.criticised.length) {
                <p class="read">
                  <svg lucideThumbsDown [size]="18"></svg>
                  <strong>{{ t('criticised') }}</strong> {{ review.criticised.join(', ') }}
                </p>
              }
            }
          </form>
        </div>
      </div>
      @if (similar().length) {
        <app-title-row [heading]="t('moreLike')" [items]="similar()" />
      }
    } @else if (failed()) {
      <p role="alert">{{ t('titleFailed') }}</p>
    } @else {
      <p class="visually-hidden" role="status">{{ t('loading') }}</p>
      <div class="layout">
        <div class="skeleton poster"></div>
        <div class="skeleton" style="height: 320px"></div>
      </div>
    }
  `,
  styles: `
    :host {
      display: block;
      padding-bottom: 24px;
    }
    .back {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      min-height: 44px;
      color: var(--accent);
    }
    .backdrop {
      height: clamp(160px, 32vw, 380px);
      border-radius: var(--radius-card);
      background-position: center 20%;
      background-size: cover;
      mask-image: linear-gradient(#000 45%, transparent);
    }
    /* The poster climbs into the wallpaper. */
    .layout.over {
      position: relative;
      margin-top: -96px;
    }
    .layout {
      display: grid;
      grid-template-columns: minmax(200px, 320px) minmax(0, var(--column));
      justify-content: center;
      gap: 40px;
      margin-top: 8px;
      animation: arrive 220ms ease-out;
    }
    .art {
      position: sticky;
      top: 16px;
      align-self: start;
      aspect-ratio: 2 / 3;
      overflow: hidden;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      box-shadow: 0 16px 40px rgb(0 0 0 / 40%);
    }
    h1 {
      margin: 0 0 8px;
      font-size: clamp(2rem, 4vw, 2.75rem);
      line-height: 1.1;
      text-wrap: balance;
    }
    ul {
      display: flex;
      flex-wrap: wrap;
      margin: 0 0 12px;
      padding: 0;
      list-style: none;
    }
    .meta {
      gap: 16px;
      color: var(--ink-muted);
    }
    .meta li {
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .meta .mine {
      color: var(--accent);
      font-weight: 700;
    }
    .mine svg {
      fill: currentColor;
    }
    .chips {
      gap: 8px;
    }
    .chips a,
    .chips span {
      display: inline-flex;
      align-items: center;
      padding: 0 14px;
      border: 1px solid var(--line-strong);
      border-radius: 999px;
      color: var(--ink);
      text-decoration: none;
    }
    .chips a {
      min-height: 44px;
    }
    .chips a:hover {
      border-color: var(--accent);
      color: var(--accent);
    }
    .plain span {
      min-height: 32px;
      border-color: var(--line);
      background: var(--surface);
    }
    .watch {
      margin: 4px 0 8px;
    }
    section {
      margin-top: 24px;
    }
    section p {
      margin: 0;
      max-width: 65ch;
    }
    h2 {
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 0 0 8px;
      font-size: 1.125rem;
    }
    h2 svg {
      color: var(--accent);
    }
    form {
      margin-top: 32px;
      padding: 20px;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
    }
    fieldset {
      display: flex;
      margin: 0 0 12px;
      padding: 0;
      border: 0;
    }
    legend {
      padding: 0;
      font-weight: 600;
    }
    fieldset label {
      display: grid;
      place-items: center;
      width: 44px;
      height: 44px;
      margin: 0;
      border-radius: var(--radius-control);
      color: var(--line-strong);
      cursor: pointer;
      transition: transform 120ms ease-out;
    }
    fieldset label:hover {
      color: var(--accent-hover);
      transform: scale(1.12);
    }
    /* The radio is hidden, so its focus ring is drawn on the star. */
    fieldset label:focus-within {
      outline: 2px solid var(--accent);
    }
    fieldset .filled {
      color: var(--accent);
    }
    .filled svg {
      fill: currentColor;
    }
    textarea {
      width: 100%;
      padding: 8px 12px;
      border: 1px solid var(--line-strong);
      border-radius: var(--radius-control);
      background: var(--paper);
      color: var(--ink);
      font: inherit;
      resize: vertical;
    }
    .hint svg {
      vertical-align: -2px;
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .read {
      margin: 12px 0 0;
    }
    .read svg {
      vertical-align: -3px;
      color: var(--accent);
    }
    @media (max-width: 700px) {
      .layout {
        grid-template-columns: 1fr;
        gap: 20px;
      }
      .art,
      .layout > .skeleton.poster {
        position: static;
        width: 200px;
        justify-self: center;
      }
    }
  `,
})
export class TitlePage {
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly genreName = this.i18n.genre;
  private readonly api = inject(Api);
  protected readonly allStars = STARS;
  protected readonly title = signal<TitleDetail | null>(null);
  protected readonly stars = signal(0);
  protected readonly text = signal('');
  protected readonly busy = signal(false);
  protected readonly failed = signal(false);
  private readonly toasts = inject(Toasts);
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
      next: (title) => this.show(title),
      error: () => this.failed.set(true),
    });
    this.api.similar(id).subscribe((similar) => this.similar.set(similar));
  }

  protected write(event: Event): void {
    this.text.set((event.target as HTMLTextAreaElement).value);
  }

  protected save(event: Event, title: TitleDetail): void {
    event.preventDefault();
    this.act(this.api.saveReview(title.id, this.stars(), this.text()), (saved) => {
      this.show(saved);
      this.toasts.show('success', this.t('reviewSaved'));
    });
  }

  protected remove(title: TitleDetail): void {
    this.act(this.api.deleteReview(title.id), () => {
      this.show({ ...title, review: null, stars: null, verdict: null });
      this.toasts.show('success', this.t('reviewDeleted'));
    });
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

  private show(title: TitleDetail): void {
    this.title.set(title);
    this.stars.set(title.review?.stars ?? 0);
    this.text.set(title.review?.text ?? '');
  }

  private act<T>(request: Observable<T>, done: (value: T) => void): void {
    this.busy.set(true);
    request.subscribe({
      next: (value) => {
        done(value);
        this.busy.set(false);
      },
      // What was typed stays in the form, to be sent again.
      error: () => {
        this.toasts.show('error', this.t('actionFailed'));
        this.busy.set(false);
      },
    });
  }
}
