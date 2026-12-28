import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { LucideArrowLeft, LucideBookmark, LucideBookmarkMinus, LucideStar } from '@lucide/angular';
import { Observable, map, tap } from 'rxjs';
import { Api, TitleDetail, TitleSummary } from '../../core/api';
import { TitleRow } from '../../shared/ui/title-row';

const STARS = [1, 2, 3, 4, 5];

/** One title, its watchlist button and the user's review (FR-33). */
@Component({
  selector: 'app-title-page',
  imports: [TitleRow, RouterLink, LucideArrowLeft, LucideBookmark, LucideBookmarkMinus, LucideStar],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <a class="back" routerLink="/browse"><svg lucideArrowLeft [size]="18"></svg> Browse</a>
    @if (title(); as t) {
      <div class="layout">
        <div class="art">
          @if (t.poster) {
            <img [src]="t.poster" [alt]="'Poster of ' + t.name" width="342" height="513" />
          } @else {
            <span aria-hidden="true">{{ t.name }}</span>
          }
        </div>
        <div class="facts">
          <h1>{{ t.name }}</h1>
          <p class="hint">{{ t.year }}, {{ t.kind }}: {{ t.genres.join(', ') }}</p>
          @if (t.description) {
            <p>{{ t.description }}</p>
          }
          @if (t.directors.length) {
            <p><strong>By</strong> {{ t.directors.join(', ') }}</p>
          }
          @if (t.cast.length) {
            <p><strong>With</strong> {{ t.cast.join(', ') }}</p>
          }
          <button type="button" class="quiet" [disabled]="busy()" (click)="toggleWatchlist(t)">
            @if (t.in_watchlist) {
              <svg lucideBookmarkMinus [size]="18"></svg> Remove from watchlist
            } @else {
              <svg lucideBookmark [size]="18"></svg> Add to watchlist
            }
          </button>

          <form (submit)="save($event, t)">
            <h2>Your review</h2>
            <fieldset>
              <legend>Stars</legend>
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
                  <span class="visually-hidden">{{ n }} of 5</span>
                </label>
              }
            </fieldset>
            <label for="review">What did you think? (optional)</label>
            <textarea
              id="review"
              rows="4"
              maxlength="1000"
              [value]="text()"
              (input)="write($event)"
              aria-describedby="review-note"
            ></textarea>
            <p class="hint" id="review-note">
              Only you see it. The assistant reads it to choose better for you.
            </p>
            <div class="actions">
              <button type="submit" [disabled]="busy() || !stars()">Save review</button>
              @if (t.review) {
                <button type="button" class="quiet" [disabled]="busy()" (click)="remove(t)">
                  Delete review
                </button>
              }
            </div>
          </form>
          <p role="status">{{ message() }}</p>
          @if (t.review; as review) {
            @if (review.praised.length) {
              <p><strong>You praised:</strong> {{ review.praised.join(', ') }}</p>
            }
            @if (review.criticised.length) {
              <p><strong>You criticised:</strong> {{ review.criticised.join(', ') }}</p>
            }
          }
        </div>
      </div>
      @if (similar().length) {
        <app-title-row heading="More like this" [items]="similar()" />
      }
    } @else {
      <p role="status">{{ message() || 'Loading' }}</p>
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
    .layout {
      display: grid;
      grid-template-columns: minmax(200px, 300px) minmax(0, var(--column));
      gap: 32px;
      margin-top: 8px;
    }
    .art {
      position: sticky;
      top: 16px;
      align-self: start;
      display: flex;
      align-items: flex-end;
      aspect-ratio: 2 / 3;
      overflow: hidden;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
    }
    .art img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
    .art span {
      padding: 16px;
      color: var(--ink-muted);
      font-size: 1.5rem;
      font-weight: 700;
    }
    h1 {
      margin-top: 0;
    }
    @media (max-width: 700px) {
      .layout {
        grid-template-columns: 1fr;
        gap: 16px;
      }
      .art {
        position: static;
        width: 180px;
      }
    }
    form {
      margin-top: 24px;
      padding: 16px;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
    }
    h2 {
      margin: 0 0 8px;
      font-size: 1.25rem;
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
    }
    fieldset label:hover {
      color: var(--accent-hover);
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
    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
  `,
})
export class TitlePage {
  private readonly api = inject(Api);
  protected readonly allStars = STARS;
  protected readonly title = signal<TitleDetail | null>(null);
  protected readonly stars = signal(0);
  protected readonly text = signal('');
  protected readonly busy = signal(false);
  protected readonly message = signal('');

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
  }

  private open(id: string): void {
    this.title.set(null);
    this.similar.set([]);
    this.message.set('');
    this.api.title(id).subscribe({
      next: (title) => this.show(title),
      error: () => this.message.set('This title could not be loaded.'),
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
      this.message.set('Review saved.');
    });
  }

  protected remove(title: TitleDetail): void {
    this.act(this.api.deleteReview(title.id), () => {
      this.show({ ...title, review: null, stars: null, verdict: null });
      this.message.set('Review deleted.');
    });
  }

  protected toggleWatchlist(title: TitleDetail): void {
    const listed = !title.in_watchlist;
    this.act(this.api.setWatchlist(title.id, listed), () =>
      this.title.set({ ...title, in_watchlist: listed }),
    );
  }

  private show(title: TitleDetail): void {
    this.title.set(title);
    this.stars.set(title.review?.stars ?? 0);
    this.text.set(title.review?.text ?? '');
  }

  private act<T>(request: Observable<T>, done: (value: T) => void): void {
    this.busy.set(true);
    this.message.set('');
    request.subscribe({
      next: (value) => {
        done(value);
        this.busy.set(false);
      },
      // What was typed stays in the form, to be sent again.
      error: () => {
        this.message.set('That did not work. Please try again.');
        this.busy.set(false);
      },
    });
  }
}
