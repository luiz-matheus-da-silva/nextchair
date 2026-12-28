import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { TitleSummary } from '../../core/api';
import { TitleCard } from './title-card';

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
  styles: `
    :host {
      display: block;
      margin-top: 32px;
    }
    h2 {
      margin: 0 0 8px;
      font-size: 1.25rem;
    }
    .track {
      display: grid;
      grid-auto-flow: column;
      grid-auto-columns: clamp(132px, 38vw, 176px);
      gap: 12px;
      overflow-x: auto;
      /* Room for the lifted card and its focus ring. */
      padding: 4px 2px 12px;
      scroll-snap-type: x proximity;
    }
    app-title-card {
      scroll-snap-align: start;
    }
  `,
})
export class TitleRow {
  readonly heading = input.required<string>();
  readonly items = input.required<readonly TitleSummary[]>();
}
