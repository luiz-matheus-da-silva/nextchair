import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Api, Recommendations } from '../../core/api';
import { TitleCard } from '../../shared/ui/title-card';

/** Below this, the page asks for more reviews (FR-63). */
const ENOUGH_REVIEWS = 3;

/** "Recommended for you": computed by the server without a model (FR-61 to FR-63). */
@Component({
  selector: 'app-for-you-page',
  imports: [RouterLink, TitleCard],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h1>Recommended for you</h1>
    @if (result(); as r) {
      @if (!r.personal) {
        <p>
          I don't know your taste yet, so these are well-known titles, not picked for you.
          <a routerLink="/titles">Review a few you have seen.</a>
        </p>
      } @else if (r.reviews < enough) {
        <p>
          Based on what you have told me so far.
          <a routerLink="/titles">Review more titles</a> to make this sharper.
        </p>
      }
      <div class="grid">
        @for (item of r.items; track item.id) {
          <app-title-card [title]="item" [reason]="item.reason" />
        } @empty {
          <p>Nothing left to suggest. Try changing your reviews.</p>
        }
      </div>
    } @else if (failed()) {
      <p role="alert">Your recommendations could not be loaded.</p>
      <button type="button" class="quiet" (click)="load()">Try again</button>
    } @else {
      <p role="status">Loading</p>
    }
  `,
  styles: `
    :host {
      display: block;
      padding-bottom: 24px;
    }
    a {
      color: var(--accent);
    }
  `,
})
export class ForYouPage {
  private readonly api = inject(Api);
  protected readonly enough = ENOUGH_REVIEWS;
  protected readonly result = signal<Recommendations | null>(null);
  protected readonly failed = signal(false);

  constructor() {
    this.load();
  }

  protected load(): void {
    this.failed.set(false);
    this.api.recommendations().subscribe({
      next: (result) => this.result.set(result),
      error: () => this.failed.set(true),
    });
  }
}
