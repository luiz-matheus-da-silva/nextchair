import {
  ChangeDetectionStrategy,
  Component,
  inject,
  input,
  linkedSignal,
  signal,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { LucideBookmark, LucideBookmarkCheck, LucideStar } from '@lucide/angular';
import { Api, TitleSummary } from '../../core/api';

/** A poster with what is yours on it: your stars and a save button. */
@Component({
  selector: 'app-title-card',
  imports: [RouterLink, LucideBookmark, LucideBookmarkCheck, LucideStar],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="frame">
      <a [routerLink]="['/titles', title().id]" tabindex="-1" aria-hidden="true">
        @if (title().poster; as poster) {
          <img [src]="poster" alt="" width="342" height="513" loading="lazy" />
        } @else {
          <span class="blank">{{ title().name }}</span>
        }
      </a>
      <button
        type="button"
        class="save"
        [class.on]="saved()"
        [attr.aria-pressed]="saved()"
        [attr.aria-label]="'On your watchlist: ' + title().name"
        [disabled]="busy()"
        (click)="toggle()"
      >
        @if (saved()) {
          <svg lucideBookmarkCheck [size]="20"></svg>
        } @else {
          <svg lucideBookmark [size]="20"></svg>
        }
      </button>
      @if (title().stars; as stars) {
        <span class="stars">
          <svg lucideStar [size]="14"></svg> {{ stars }}<span class="visually-hidden"> of 5</span>
        </span>
      }
    </div>
    @if (caption()) {
      <a class="name" [routerLink]="['/titles', title().id]">{{ title().name }}</a>
      <span class="meta">{{ title().year }}, {{ title().kind }}</span>
    }
    @if (reason(); as why) {
      <span class="reason">{{ why }}</span>
    }
  `,
  styles: `
    :host {
      display: flex;
      flex-direction: column;
      min-width: 0;
    }
    .frame {
      position: relative;
      aspect-ratio: 2 / 3;
      overflow: hidden;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
      transition:
        transform 150ms ease-out,
        border-color 150ms ease-out;
    }
    :host > .frame {
      flex: none;
    }
    .frame:hover {
      border-color: var(--accent);
      transform: translateY(-2px);
    }
    .frame a,
    img,
    .blank {
      display: flex;
      width: 100%;
      height: 100%;
    }
    .frame a {
      color: inherit;
      text-decoration: none;
    }
    img {
      object-fit: cover;
    }
    /* No poster: the name stands where it would be. */
    .blank {
      align-items: flex-end;
      padding: 12px;
      color: var(--ink-muted);
      font-size: 1.25rem;
      font-weight: 700;
      line-height: 1.2;
    }
    .save {
      position: absolute;
      top: 6px;
      right: 6px;
      width: 44px;
      padding: 0;
      border-color: var(--line-strong);
      background: rgb(20 22 27 / 80%);
      color: var(--ink);
    }
    .save:hover:enabled {
      border-color: var(--accent);
      background: var(--paper);
    }
    .save.on {
      color: var(--accent);
    }
    .stars {
      position: absolute;
      top: 6px;
      left: 6px;
      display: flex;
      align-items: center;
      gap: 4px;
      padding: 2px 8px;
      border-radius: var(--radius-control);
      background: var(--accent);
      color: var(--accent-ink);
      font-size: 0.875rem;
      font-weight: 700;
    }
    .stars svg {
      fill: currentColor;
    }
    .name {
      margin-top: 8px;
      color: var(--ink);
      font-weight: 700;
      line-height: 1.3;
      text-decoration: none;
    }
    .name:hover {
      text-decoration: underline;
    }
    .meta,
    .reason {
      font-size: 0.875rem;
      color: var(--ink-muted);
    }
    .reason {
      margin-top: 4px;
      color: var(--ink);
    }
  `,
})
export class TitleCard {
  private readonly api = inject(Api);
  readonly title = input.required<TitleSummary>();
  readonly reason = input<string | null>(null);
  readonly caption = input(true);
  protected readonly saved = linkedSignal(() => this.title().in_watchlist);
  protected readonly busy = signal(false);

  protected toggle(): void {
    const next = !this.saved();
    this.busy.set(true);
    this.api.setWatchlist(this.title().id, next).subscribe({
      next: () => {
        this.saved.set(next);
        this.busy.set(false);
      },
      // The button keeps its old state, which is still the true one.
      error: () => this.busy.set(false),
    });
  }
}
