import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  computed,
  inject,
  input,
  linkedSignal,
  output,
  signal,
} from '@angular/core';
import {
  LucideCheck,
  LucideLoaderCircle,
  LucideLock,
  LucidePencil,
  LucidePenLine,
  LucideStar,
  LucideThumbsDown,
  LucideThumbsUp,
  LucideTrash2,
} from '@lucide/angular';
import { Observable } from 'rxjs';
import { Api, Review, TitleDetail } from '../../core/api';
import { I18n, Key } from '../../core/i18n';
import { Toasts } from '../../core/toasts';

const STARS = [1, 2, 3, 4, 5];
const WORDS: readonly Key[] = ['stars1', 'stars2', 'stars3', 'stars4', 'stars5'];
const LIMIT = 1000;

/** The user's opinion of a title: written, then shown, changed or taken back (FR-33). */
@Component({
  selector: 'app-review-card',
  imports: [
    LucideCheck,
    LucideLoaderCircle,
    LucideLock,
    LucidePencil,
    LucidePenLine,
    LucideStar,
    LucideThumbsDown,
    LucideThumbsUp,
    LucideTrash2,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h2><svg lucidePenLine [size]="20"></svg> {{ t('yourReview') }}</h2>

    @if (title().review; as review) {
      @if (!editing()) {
        <div class="saved">
          <p class="score">
            <span class="row-of-stars" aria-hidden="true">
              @for (n of allStars; track n) {
                <span [class.filled]="n <= review.stars"><svg lucideStar [size]="24"></svg></span>
              }
            </span>
            <strong>{{ word(review.stars) }}</strong>
            <span class="visually-hidden">{{ t('ofFive', { n: review.stars }) }}</span>
          </p>
          @if (review.text) {
            <blockquote>{{ review.text }}</blockquote>
          }
          @if (review.praised.length) {
            <p class="label"><svg lucideThumbsUp [size]="16"></svg> {{ t('praised') }}</p>
            <ul>
              @for (item of review.praised; track item) {
                <li>{{ item }}</li>
              }
            </ul>
          }
          @if (review.criticised.length) {
            <p class="label"><svg lucideThumbsDown [size]="16"></svg> {{ t('criticised') }}</p>
            <ul class="bad">
              @for (item of review.criticised; track item) {
                <li>{{ item }}</li>
              }
            </ul>
          }
          <div class="actions">
            <button type="button" class="quiet" [disabled]="busy()" (click)="edit()">
              <svg lucidePencil [size]="18"></svg> {{ t('editReview') }}
            </button>
            <button type="button" class="danger" [disabled]="busy()" (click)="remove(review)">
              @if (busy()) {
                <svg lucideLoaderCircle class="spin" [size]="18"></svg>
              } @else {
                <svg lucideTrash2 [size]="18"></svg>
              }
              {{ t('deleteReview') }}
            </button>
          </div>
        </div>
      }
    }

    @if (!title().review || editing()) {
      <form (submit)="save($event)">
        <fieldset (mouseleave)="hovered.set(0)">
          <legend>{{ t('stars') }}</legend>
          @for (n of allStars; track n) {
            <label [class.filled]="n <= (hovered() || stars())" (mouseenter)="hovered.set(n)">
              <input
                type="radio"
                name="stars"
                class="visually-hidden"
                [value]="n"
                [checked]="stars() === n"
                (change)="stars.set(n)"
              />
              <svg lucideStar [size]="30"></svg>
              <span class="visually-hidden">{{ t('ofFive', { n }) }}</span>
            </label>
          }
          <span class="word" aria-hidden="true">{{ word(hovered() || stars()) }}</span>
        </fieldset>
        <label for="review">{{ t('thoughts') }}</label>
        <textarea
          id="review"
          rows="5"
          [attr.maxlength]="limit"
          [value]="text()"
          (input)="write($event)"
          aria-describedby="review-note"
        ></textarea>
        <p class="note" id="review-note">
          <span><svg lucideLock [size]="14"></svg> {{ t('private') }}</span>
          <span class="count">{{ text().length }}/{{ limit }}</span>
        </p>
        <div class="actions">
          <button type="submit" [disabled]="busy() || !stars()">
            @if (busy()) {
              <svg lucideLoaderCircle class="spin" [size]="18"></svg>
            } @else {
              <svg lucideCheck [size]="18"></svg>
            }
            {{ t('saveReview') }}
          </button>
          @if (title().review) {
            <button type="button" class="quiet" [disabled]="busy()" (click)="editing.set(false)">
              {{ t('cancel') }}
            </button>
          }
        </div>
      </form>
    }
  `,
  styles: `
    :host {
      display: block;
      scroll-margin-top: calc(var(--bar) + 16px);
      padding: 24px;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
    }
    h2 {
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 0 0 16px;
      font-size: 1.25rem;
    }
    h2 svg {
      color: var(--accent);
    }
    .saved,
    form {
      animation: arrive 200ms ease-out;
    }
    .score {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
      margin: 0;
      color: var(--accent);
      font-size: 1.125rem;
    }
    .row-of-stars {
      display: flex;
      gap: 4px;
    }
    .row-of-stars span {
      display: flex;
      color: var(--line-strong);
    }
    .row-of-stars .filled svg,
    fieldset .filled svg {
      fill: currentColor;
      color: var(--accent);
    }
    blockquote {
      margin: 16px 0 0;
      padding: 12px 16px;
      border-radius: var(--radius-control);
      background: var(--paper);
      white-space: pre-line;
      overflow-wrap: anywhere;
    }
    .label {
      display: flex;
      align-items: center;
      gap: 6px;
      margin: 16px 0 8px;
      font-weight: 600;
    }
    ul {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 0;
      padding: 0;
      list-style: none;
    }
    li {
      padding: 2px 12px;
      border: 1px solid var(--success);
      border-radius: 999px;
      font-size: 0.875rem;
    }
    .bad li {
      border-color: var(--danger);
    }
    fieldset {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      margin: 0 0 16px;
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
      transform: scale(1.15);
    }
    /* The radio is hidden, so its focus ring is drawn on the star. */
    fieldset label:focus-within {
      outline: 2px solid var(--accent);
    }
    .word {
      margin-left: 12px;
      color: var(--accent);
      font-weight: 700;
    }
    textarea {
      width: 100%;
      padding: 12px;
      border: 1px solid var(--line-strong);
      border-radius: var(--radius-control);
      background: var(--paper);
      color: var(--ink);
      font: inherit;
      resize: vertical;
    }
    .note {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      margin: 8px 0 0;
      color: var(--ink-muted);
      font-size: 0.875rem;
    }
    .note svg {
      vertical-align: -2px;
    }
    .count {
      font-variant-numeric: tabular-nums;
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 20px;
    }
    /* Kept apart from the common action, and quiet until aimed at. */
    .danger {
      margin-left: auto;
      border-color: transparent;
      background: transparent;
      color: var(--danger);
    }
    .danger:hover:enabled {
      border-color: var(--danger);
      background: transparent;
    }
  `,
})
export class ReviewCard {
  private readonly api = inject(Api);
  private readonly toasts = inject(Toasts);
  private readonly element = inject<ElementRef<HTMLElement>>(ElementRef);
  protected readonly t = inject(I18n).t;
  protected readonly allStars = STARS;
  protected readonly limit = LIMIT;
  readonly title = input.required<TitleDetail>();
  /** The title as it is after a change. */
  readonly changed = output<TitleDetail>();

  // Follows the saved review, so that rewording the title does not wipe what is being typed.
  private readonly saved = computed(() => JSON.stringify([this.title().id, this.title().review]));
  protected readonly stars = linkedSignal({
    source: this.saved,
    computation: () => this.title().review?.stars ?? 0,
  });
  protected readonly text = linkedSignal({
    source: this.saved,
    computation: () => this.title().review?.text ?? '',
  });
  protected readonly editing = linkedSignal({ source: this.saved, computation: () => false });
  protected readonly hovered = signal(0);
  protected readonly busy = signal(false);

  /** Brings the card into view, ready to be used. */
  focus(): void {
    const host = this.element.nativeElement;
    host.scrollIntoView?.({ behavior: 'smooth', block: 'start' });
    host.querySelector<HTMLElement>('input, button')?.focus({ preventScroll: true });
  }

  protected word(stars: number): string {
    return stars ? this.t(WORDS[stars - 1]) : '';
  }

  protected write(event: Event): void {
    this.text.set((event.target as HTMLTextAreaElement).value);
  }

  protected edit(): void {
    this.editing.set(true);
  }

  protected save(event: Event): void {
    event.preventDefault();
    this.act(this.api.saveReview(this.title().id, this.stars(), this.text()), (saved) => {
      this.editing.set(false);
      this.changed.emit(saved);
      this.toasts.show('success', this.t('reviewSaved'));
    });
  }

  /** Removed at once, with a way back, rather than asking first. */
  protected remove(review: Review): void {
    const title = this.title();
    this.act(this.api.deleteReview(title.id), () => {
      this.changed.emit({ ...title, review: null, stars: null, verdict: null });
      this.toasts.show('success', this.t('reviewDeleted'), {
        label: this.t('undo'),
        run: () => this.restore(title.id, review),
      });
    });
  }

  private restore(id: string, review: Review): void {
    this.act(this.api.saveReview(id, review.stars, review.text), (saved) =>
      this.changed.emit(saved),
    );
  }

  private act<T>(request: Observable<T>, done: (value: T) => void): void {
    this.busy.set(true);
    request.subscribe({
      next: (value) => {
        this.busy.set(false);
        done(value);
      },
      // What was typed stays in the form, to be sent again.
      error: () => {
        this.busy.set(false);
        this.toasts.show('error', this.t('actionFailed'));
      },
    });
  }
}
