import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, input, signal } from '@angular/core';
import { LucideUsers } from '@lucide/angular';
import { TitleDetail } from '../../../core/api/api.models';
import { I18n } from '../../../core/i18n/i18n';

/**
 * What the public says (FR-95). Blue, out of 10 and named TMDB, so that it is never taken for
 * the user's own yellow stars.
 */
@Component({
  selector: 'app-public-reviews',
  imports: [DatePipe, LucideUsers],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './public-reviews.html',
  styleUrl: './public-reviews.css',
})
export class PublicReviews {
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly decimal = this.i18n.decimal;
  readonly title = input.required<TitleDetail>();
  /** The reviews shown in full. */
  protected readonly open = signal<ReadonlySet<number>>(new Set());

  protected toggle(index: number): void {
    this.open.update((open) => {
      const next = new Set(open);
      if (!next.delete(index)) {
        next.add(index);
      }
      return next;
    });
  }
}
