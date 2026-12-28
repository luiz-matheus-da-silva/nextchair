import { ChangeDetectionStrategy, Component, computed, inject, input } from '@angular/core';
import { LucideTv } from '@lucide/angular';
import { Offer } from '../../../core/api/api.models';
import { I18n } from '../../../core/i18n/i18n';

const WAYS = ['stream', 'rent', 'buy'] as const;

/** The services a title can be watched on in Brazil (FR-96). */
@Component({
  selector: 'app-where-to-watch',
  imports: [LucideTv],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './where-to-watch.html',
  styleUrl: './where-to-watch.css',
})
export class WhereToWatch {
  protected readonly t = inject(I18n).t;
  readonly offers = input.required<readonly Offer[]>();
  protected readonly groups = computed(() =>
    WAYS.map((way) => ({ way, offers: this.offers().filter((o) => o.way === way) })).filter(
      (group) => group.offers.length,
    ),
  );
}
