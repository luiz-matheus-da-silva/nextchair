import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { LucideSend } from '@lucide/angular';
import { Api, Home } from '../../core/api';
import { TitleCard } from '../../shared/ui/title-card';
import { TitleRow } from '../../shared/ui/title-row';
import { AccountStore } from '../account/account.store';
import { ChatStore } from '../chat/chat.store';

/** Where one arrives: ask in words, or take a pick (FR-72). */
@Component({
  selector: 'app-home-page',
  imports: [RouterLink, LucideSend, TitleCard, TitleRow],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h1>What do you feel like watching?</h1>
    <form (submit)="ask($event, box.value)">
      <label for="ask" class="visually-hidden">Ask NextWatch</label>
      <div class="row">
        <input
          #box
          id="ask"
          type="text"
          maxlength="500"
          autocomplete="off"
          placeholder="For example: a funny series from the 2000s"
        />
        <button type="submit"><svg lucideSend [size]="18"></svg> Ask</button>
      </div>
    </form>

    @if (home(); as h) {
      @if (h.pick; as pick) {
        <section class="pick">
          <app-title-card [title]="pick" [caption]="false" />
          <div>
            <h2>{{ h.personal ? 'Tonight, for you' : 'Widely known' }}</h2>
            <p class="what">{{ pick.name }}</p>
            <p class="hint">{{ pick.year }}, {{ pick.kind }}: {{ pick.genres.join(', ') }}</p>
            @if (pick.reason) {
              <p>{{ pick.reason }}.</p>
            }
            @if (!h.personal) {
              <p>
                I don't know your taste yet, so this is not picked for you.
                <a routerLink="/browse">Review a few titles you have seen.</a>
              </p>
            } @else if (h.reviews < 3) {
              <p><a routerLink="/browse">Review more titles</a> to make this sharper.</p>
            }
            <a class="go" [routerLink]="['/titles', pick.id]">See details</a>
          </div>
        </section>
      }
      @for (row of h.rows; track row.title) {
        <app-title-row [heading]="row.title" [items]="row.items" />
      }
    } @else if (failed()) {
      <p role="alert">Your home page could not be loaded.</p>
      <button type="button" class="quiet" (click)="load()">Try again</button>
    } @else {
      <p class="visually-hidden" role="status">Loading</p>
      <div class="skeleton pick-skeleton"></div>
      <div class="grid">
        @for (n of [1, 2, 3, 4, 5]; track n) {
          <div class="skeleton poster"></div>
        }
      </div>
    }
  `,
  styles: `
    :host {
      display: block;
      padding-bottom: 32px;
    }
    form {
      max-width: var(--column);
    }
    .pick {
      display: grid;
      grid-template-columns: minmax(120px, 220px) 1fr;
      gap: 24px;
      margin-top: 24px;
      padding: 16px;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
    }
    .pick h2 {
      margin: 0;
      font-size: 1rem;
      color: var(--accent);
    }
    .what {
      margin: 4px 0;
      font-size: 2rem;
      font-weight: 700;
      line-height: 1.15;
    }
    a {
      color: var(--accent);
    }
    .go {
      display: inline-flex;
      align-items: center;
      min-height: 44px;
      font-weight: 600;
    }
    .pick-skeleton {
      height: 260px;
      margin: 24px 0;
    }
    @media (max-width: 600px) {
      .pick {
        grid-template-columns: 112px 1fr;
        gap: 16px;
      }
      .what {
        font-size: 1.5rem;
      }
    }
  `,
})
export class HomePage {
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly chat = inject(ChatStore);
  private readonly account = inject(AccountStore).account;
  protected readonly home = signal<Home | null>(null);
  protected readonly failed = signal(false);

  constructor() {
    this.load();
  }

  protected load(): void {
    this.failed.set(false);
    this.api.home().subscribe({
      next: (home) => this.home.set(home),
      error: () => this.failed.set(true),
    });
  }

  /** The question continues as a conversation. */
  protected ask(event: Event, text: string): void {
    event.preventDefault();
    const account = this.account();
    if (!text.trim() || !account) {
      return;
    }
    this.chat.start(account.id, account.last);
    this.chat.send(text);
    void this.router.navigateByUrl('/chat');
  }
}
