import { DatePipe } from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  computed,
  inject,
  input,
  signal,
  viewChild,
} from '@angular/core';
import { LucideLanguages, LucideLoaderCircle, LucideUsers, LucideX } from '@lucide/angular';
import { HttpErrorResponse } from '@angular/common/http';
import { Subscription } from 'rxjs';
import { Api } from '../../../core/api/api';
import { PublicReview, TitleDetail } from '../../../core/api/api.models';
import { RichText } from '../../../shared/ui/rich-text/rich-text';
import { I18n } from '../../../core/i18n/i18n';

/**
 * What the public says (FR-95). Blue, out of 10 and named TMDB, so that it is never taken for
 * the user's own yellow stars.
 */
@Component({
  selector: 'app-public-reviews',
  imports: [DatePipe, RichText, LucideLanguages, LucideLoaderCircle, LucideUsers, LucideX],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './public-reviews.html',
  styleUrl: './public-reviews.css',
})
export class PublicReviews {
  private readonly i18n = inject(I18n);
  private readonly api = inject(Api);
  protected readonly t = this.i18n.t;
  protected readonly decimal = this.i18n.decimal;
  readonly title = input.required<TitleDetail>();
  /** The review being read in full. */
  protected readonly reading = signal<PublicReview | null>(null);
  private readonly dialog = viewChild.required<ElementRef<HTMLDialogElement>>('dialog');

  // The browser's own dialog keeps focus inside, closes on Escape and gives focus back.
  protected read(review: PublicReview): void {
    this.forget();
    this.reading.set(review);
    this.dialog().nativeElement.showModal?.();
  }

  protected close(): void {
    this.dialog().nativeElement.close?.();
  }

  /** Reviews arrive in English, so there is nothing to translate into English. */
  protected readonly translatable = computed(() => this.i18n.language() !== 'en');
  protected readonly translated = signal<string | null>(null);
  protected readonly translating = signal(false);
  protected readonly failure = signal<'quotaUsed' | 'translationFailed' | null>(null);
  private request?: Subscription;

  protected translate(review: PublicReview): void {
    const index = this.title().public_reviews?.indexOf(review) ?? -1;
    this.forget();
    this.translating.set(true);
    this.request = this.api
      .translateReview(this.title().id, index, this.i18n.language())
      .subscribe({
        next: ({ text }) => {
          this.translating.set(false);
          this.translated.set(text);
        },
        error: (error: HttpErrorResponse) => {
          this.translating.set(false);
          this.failure.set(error.status === 429 ? 'quotaUsed' : 'translationFailed');
        },
      });
  }

  protected original(): void {
    this.forget();
  }

  private forget(): void {
    this.request?.unsubscribe();
    this.translating.set(false);
    this.translated.set(null);
    this.failure.set(null);
  }

  /** A click outside the box lands on the dialog itself. */
  protected outside(event: MouseEvent): void {
    if (event.target === this.dialog().nativeElement) {
      this.close();
    }
  }
}
