import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { TitleSummary } from '../../../core/api/api';
import { TitleCard } from '../title-card/title-card';

/** A heading over posters that scroll sideways. */
@Component({
  selector: 'app-title-row',
  imports: [TitleCard],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h2>{{ heading() }}</h2>
    <div class="track">
      @for (item of items(); track item.id) {
        <app-title-card [title]="item" />
      }
    </div>
  `,
  styleUrl: './title-row.css',
})
export class TitleRow {
  readonly heading = input.required<string>();
  readonly items = input.required<readonly TitleSummary[]>();
}
