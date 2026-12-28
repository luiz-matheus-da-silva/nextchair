import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { LucideBookmark, LucideStar } from '@lucide/angular';
import { TitleSummary } from '../../core/api';

/** One title in a grid. There are no posters, so the name carries the card. */
@Component({
  selector: 'app-title-card',
  imports: [RouterLink, LucideBookmark, LucideStar],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <a [routerLink]="['/titles', title().id]">
      <span class="name">{{ title().name }}</span>
      <span class="meta">{{ title().year }}, {{ title().kind }}</span>
      <span class="meta">{{ title().genres.join(', ') }}</span>
      @if (reason(); as why) {
        <span class="reason">{{ why }}</span>
      }
      @if (title().stars || title().in_watchlist) {
        <span class="mine">
          @if (title().stars; as stars) {
            <svg lucideStar class="filled" [size]="16"></svg> {{ stars }} of 5
          }
          @if (title().in_watchlist) {
            <svg lucideBookmark [size]="16"></svg> On your watchlist
          }
        </span>
      }
    </a>
  `,
  styles: `
    :host,
    a {
      display: flex;
      flex-direction: column;
    }
    a {
      flex: 1;
      gap: 4px;
      padding: 16px;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
      color: var(--ink);
      text-decoration: none;
      transition:
        transform 150ms ease-out,
        border-color 150ms ease-out;
    }
    a:hover {
      border-color: var(--accent);
      transform: translateY(-2px);
    }
    .name {
      font-size: 1.125rem;
      font-weight: 700;
      line-height: 1.3;
    }
    .meta {
      font-size: 0.875rem;
      color: var(--ink-muted);
    }
    .reason {
      margin-top: 8px;
      font-size: 0.9375rem;
    }
    /* Pushed down, so that what is yours lines up across a row. */
    .mine {
      display: flex;
      align-items: center;
      gap: 4px;
      margin-top: auto;
      padding-top: 8px;
      font-size: 0.875rem;
      color: var(--accent);
    }
    .filled {
      fill: currentColor;
    }
  `,
})
export class TitleCard {
  readonly title = input.required<TitleSummary>();
  readonly reason = input<string | null>(null);
}
