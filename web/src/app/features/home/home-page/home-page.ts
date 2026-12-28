import {
  ChangeDetectionStrategy,
  Component,
  effect,
  inject,
  signal,
  untracked,
} from '@angular/core';
import { Router } from '@angular/router';
import { LucideSend } from '@lucide/angular';
import { Api, Home } from '../../../core/api/api';
import { TitleRow } from '../../../shared/ui/title-row/title-row';
import { AccountStore } from '../../../core/account/account.store';
import { ChatStore } from '../../chat/chat.store';
import { Billboard } from '../billboard/billboard';

/** Where one arrives: ask in words, or take a pick (FR-72). */
import { I18n } from '../../../core/i18n/i18n';

@Component({
  selector: 'app-home-page',
  imports: [Billboard, LucideSend, TitleRow],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './home-page.html',
  styles: `
    :host {
      display: block;
      padding-bottom: 32px;
    }
    form {
      max-width: var(--column);
    }
    a {
      color: var(--accent);
    }
    .pick-skeleton {
      height: 260px;
      margin: 24px 0;
    }
  `,
})
export class HomePage {
  private readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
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
