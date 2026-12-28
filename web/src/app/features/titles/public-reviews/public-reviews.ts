import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, input } from '@angular/core';
import { LucideUsers } from '@lucide/angular';
import { TitleDetail } from '../../../core/api/api.models';
import { RichText } from '../../../shared/ui/rich-text/rich-text';
import { ReviewDialog } from '../review-dialog/review-dialog';
import { I18n } from '../../../core/i18n/i18n';

/**
 * What the public says (FR-95). Blue, out of 10 and named TMDB, so that it is never taken for
 * the user's own yellow stars.
 */
@Component({
  selector: 'app-public-reviews',
  imports: [DatePipe, RichText, ReviewDialog, LucideUsers],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './public-reviews.html',
  styleUrl: './public-reviews.css',
})
export class PublicReviews {
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly decimal = this.i18n.decimal;
  readonly title = input.required<TitleDetail>();
  /** Reviews arrive in English, so there is nothing to translate into English. */
  protected readonly translatable = computed(() => this.i18n.language() !== 'en');
}
