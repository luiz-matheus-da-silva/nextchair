import { HttpErrorResponse } from '@angular/common/http';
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
import { Api, Review, TitleDetail } from '../../../core/api/api';
import { I18n, Key } from '../../../core/i18n/i18n';
import { Toasts } from '../../../core/notices/toasts';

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
  templateUrl: './review-card.html',
  styleUrl: './review-card.css',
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
      error: (error: HttpErrorResponse) => {
        this.busy.set(false);
        this.toasts.show('error', this.t(error.status === 429 ? 'tooFast' : 'actionFailed'));
      },
    });
  }
}
