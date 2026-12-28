import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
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
import { LucideLanguages, LucideLoaderCircle, LucideStar, LucideX } from '@lucide/angular';
import { Subscription } from 'rxjs';
import { Api } from '../../../core/api/api';
import { PublicReview } from '../../../core/api/api.models';
import { I18n } from '../../../core/i18n/i18n';
import { RichText } from '../../../shared/ui/rich-text/rich-text';

/** One public review read in full, in the language on screen (FR-95, FR-103). */
@Component({
  selector: 'app-review-dialog',
  imports: [DatePipe, RichText, LucideLanguages, LucideLoaderCircle, LucideStar, LucideX],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './review-dialog.html',
  styleUrl: './review-dialog.css',
})
export class ReviewDialog {
  private readonly i18n = inject(I18n);
  private readonly api = inject(Api);
  protected readonly t = this.i18n.t;
  readonly titleId = input.required<string>();
  protected readonly reading = signal<PublicReview | null>(null);
  private readonly dialog = viewChild.required<ElementRef<HTMLDialogElement>>('dialog');
  /** Where the review stands among the title's: how the server is told which one. */
  private index = 0;

  /** Reviews arrive in English, so there is nothing to translate into English. */
  protected readonly translatable = computed(() => this.i18n.language() !== 'en');
  protected readonly ownLanguage = computed(() => this.i18n.languageName(this.i18n.language()));
  protected readonly translated = signal<string | null>(null);
  protected readonly wanted = signal(false);
  protected readonly showing = computed(() => this.wanted() && this.translated() !== null);
  protected readonly translating = signal(false);
  /** The translation is what was asked to be seen and is not here yet. */
  protected readonly loading = computed(() => this.wanted() && this.translating());
  protected readonly failure = signal<'quotaUsed' | 'translationFailed' | null>(null);
  private request?: Subscription;

  // The browser's own dialog keeps focus inside, closes on Escape and gives focus back.
  open(review: PublicReview, index: number): void {
    this.forget();
    this.index = index;
    this.reading.set(review);
    this.dialog().nativeElement.showModal?.();
    if (this.translatable()) {
      this.translate();
    }
  }

  protected close(): void {
    this.dialog().nativeElement.close?.();
  }

  /** Asked for once: going back and forth afterwards costs nothing. */
  protected translate(): void {
    this.wanted.set(true);
    if (this.translating() || this.translated() !== null) {
      return;
    }
    this.failure.set(null);
    this.translating.set(true);
    this.request = this.api
      .translateReview(this.titleId(), this.index, this.i18n.language())
      .subscribe({
        next: ({ text }) => {
          this.translating.set(false);
          this.translated.set(text);
        },
        error: (error: HttpErrorResponse) => {
          this.translating.set(false);
          this.wanted.set(false);
          this.failure.set(error.status === 429 ? 'quotaUsed' : 'translationFailed');
        },
      });
  }

  protected original(): void {
    this.wanted.set(false);
  }

  private forget(): void {
    this.request?.unsubscribe();
    this.wanted.set(false);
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
