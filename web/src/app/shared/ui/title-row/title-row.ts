import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  afterRenderEffect,
  inject,
  input,
  signal,
  viewChild,
} from '@angular/core';
import { LucideChevronLeft, LucideChevronRight } from '@lucide/angular';
import { TitleSummary } from '../../../core/api/api';
import { I18n } from '../../../core/i18n/i18n';
import { TitleCard } from '../title-card/title-card';

// Part of the last card stays in view after moving, so that one does not lose their place.
const PAGE = 0.85;
let rows = 0;

/** A heading over posters that scroll sideways, by swipe, wheel, keyboard or arrows. */
@Component({
  selector: 'app-title-row',
  imports: [TitleCard, LucideChevronLeft, LucideChevronRight],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './title-row.html',
  styleUrl: './title-row.css',
})
export class TitleRow {
  protected readonly t = inject(I18n).t;
  readonly heading = input.required<string>();
  readonly items = input.required<readonly TitleSummary[]>();
  protected readonly id = `row-${++rows}`;
  /** Whether there is more to see on each side. */
  protected readonly before = signal(false);
  protected readonly after = signal(false);
  private readonly track = viewChild.required<ElementRef<HTMLElement>>('track');

  constructor() {
    const destroyed = inject(DestroyRef);
    let watching: ResizeObserver | undefined;
    afterRenderEffect(() => {
      this.items();
      const track = this.track().nativeElement;
      if (!watching && typeof ResizeObserver !== 'undefined') {
        watching = new ResizeObserver(() => this.measure());
        watching.observe(track);
      }
      this.measure();
    });
    destroyed.onDestroy(() => watching?.disconnect());
  }

  protected measure(): void {
    const { scrollLeft, scrollWidth, clientWidth } = this.track().nativeElement;
    this.before.set(scrollLeft > 4);
    this.after.set(scrollLeft + clientWidth < scrollWidth - 4);
  }

  protected move(direction: 1 | -1): void {
    const track = this.track().nativeElement;
    track.scrollBy({ left: direction * track.clientWidth * PAGE });
  }
}
