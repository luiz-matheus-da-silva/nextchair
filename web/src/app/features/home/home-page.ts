import {
  ChangeDetectionStrategy,
  Component,
  effect,
  inject,
  signal,
  untracked,
} from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { LucideSend } from '@lucide/angular';
import { Api, Home } from '../../core/api';
import { TitleCard } from '../../shared/ui/title-card';
import { TitleRow } from '../../shared/ui/title-row';
import { AccountStore } from '../account/account.store';
import { ChatStore } from '../chat/chat.store';

/** Where one arrives: ask in words, or take a pick (FR-72). */
import { I18n } from '../../core/i18n';

@Component({
  selector: 'app-home-page',
  imports: [RouterLink, LucideSend, TitleCard, TitleRow],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h1>{{ t('feelLike') }}</h1>
    <form (submit)="ask($event, box.value)">
      <label for="ask" class="visually-hidden">{{ t('askLabel') }}</label>
      <div class="row">
        <input
          #box
          id="ask"
          type="text"
          maxlength="500"
          autocomplete="off"
          [placeholder]="t('example')"
        />
        <button type="submit"><svg lucideSend [size]="18"></svg> {{ t('ask') }}</button>
      </div>
    </form>

    @if (home(); as h) {
      @if (h.pick; as pick) {
        <section
          class="pick"
          [class.wall]="pick.backdrop"
          [style.--wall]="pick.backdrop ? 'url(' + pick.backdrop + ')' : null"
        >
          <app-title-card [title]="pick" [caption]="false" />
          <div>
            <h2>{{ t(h.personal ? 'tonight' : 'widelyKnown') }}</h2>
            <p class="what">{{ pick.name }}</p>
            <p class="hint">{{ pick.year }}, {{ t(pick.kind) }}: {{ genres(pick.genres) }}</p>
            @if (pick.reason) {
              <p>{{ pick.reason }}.</p>
            }
            @if (!h.personal) {
              <p>
                {{ t('notPersonal') }}
                <a routerLink="/browse">{{ t('reviewFew') }}</a>
              </p>
            } @else if (h.reviews < 3) {
              <p>
                <a routerLink="/browse">{{ t('reviewMore') }}</a> {{ t('toSharpen') }}
              </p>
            }
            <a class="go" [routerLink]="['/titles', pick.id]">{{ t('details') }}</a>
          </div>
        </section>
      }
      @for (row of h.rows; track row.title) {
        <app-title-row [heading]="row.title" [items]="row.items" />
      }
    } @else if (failed()) {
      <p role="alert">{{ t('homeFailed') }}</p>
      <button type="button" class="quiet" (click)="load()">{{ t('tryAgain') }}</button>
    } @else {
      <p class="visually-hidden" role="status">{{ t('loading') }}</p>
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
    /* A dark veil keeps the words readable over any picture. */
    .pick.wall {
      background:
        linear-gradient(90deg, var(--surface) 30%, rgb(29 32 39 / 78%)),
        var(--wall) center / cover;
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
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly genres = this.i18n.genres;
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly chat = inject(ChatStore);
  private readonly account = inject(AccountStore).account;
  protected readonly home = signal<Home | null>(null);
  protected readonly failed = signal(false);

  constructor() {
    // Loads now, and again in the new language when it changes.
    effect(() => {
      this.i18n.language();
      untracked(() => this.load());
    });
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
