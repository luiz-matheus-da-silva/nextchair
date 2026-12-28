import {
  LucideBookmark,
  LucideCheck,
  LucideCopy,
  LucideHouse,
  LucideLayoutGrid,
  LucideLogOut,
  LucideMessageCircle,
} from '@lucide/angular';
import { ChangeDetectionStrategy, Component, effect, inject, signal } from '@angular/core';
import { Api } from './core/api';
import { I18n, LANGUAGES, LANGUAGE_NAMES, Language } from './core/i18n';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { ToastHost } from './shared/ui/toast-host';
import { AccountStore } from './features/account/account.store';

@Component({
  selector: 'app-root',
  imports: [
    RouterOutlet,
    ToastHost,
    LucideBookmark,
    RouterLink,
    RouterLinkActive,
    LucideHouse,
    LucideLayoutGrid,
    LucideMessageCircle,
    LucideBookmark,
    LucideCheck,
    LucideCopy,
    LucideLogOut,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <header>
      <div class="bar">
        <span class="brand"><img src="logo.svg" alt="" width="33" height="32" />NextWatch</span>
        <label class="language">
          <span class="visually-hidden">{{ t('language') }}</span>
          <select (change)="choose($event)">
            @for (code of languages; track code) {
              <option [value]="code" [selected]="code === i18n.language()">
                {{ names[code] }}
              </option>
            }
          </select>
        </label>
        @if (accounts.account(); as account) {
          <span class="who">{{ account.name }}</span>
          <button type="button" class="quiet" (click)="copy(account.id)">
            @if (copied()) {
              <svg lucideCheck [size]="18"></svg>
            } @else {
              <svg lucideCopy [size]="18"></svg>
            }
            <span class="label">{{ t(copied() ? 'copied' : 'copyId') }}</span>
          </button>
          <button type="button" class="quiet" (click)="leave()">
            <svg lucideLogOut [size]="18"></svg> <span class="label">{{ t('switch') }}</span>
          </button>
        }
      </div>
    </header>
    <main>
      <router-outlet />
    </main>
    <app-toast-host />
    @if (posters()) {
      <footer>
        <a href="https://fanart.tv" target="_blank" rel="noopener">{{ t('artCredit') }}</a>
      </footer>
    }
    @if (accounts.account()) {
      <nav [attr.aria-label]="t('mainNav')">
        <a
          routerLink="/"
          routerLinkActive="on"
          ariaCurrentWhenActive="page"
          [routerLinkActiveOptions]="{ exact: true }"
          ><svg lucideHouse [size]="20"></svg> {{ t('home') }}</a
        >
        <a routerLink="/browse" routerLinkActive="on" ariaCurrentWhenActive="page"
          ><svg lucideLayoutGrid [size]="20"></svg> {{ t('browse') }}</a
        >
        <a routerLink="/chat" routerLinkActive="on" ariaCurrentWhenActive="page"
          ><svg lucideMessageCircle [size]="20"></svg> {{ t('chat') }}</a
        >
        <a routerLink="/watchlist" routerLinkActive="on" ariaCurrentWhenActive="page"
          ><svg lucideBookmark [size]="20"></svg> {{ t('myList') }}</a
        >
      </nav>
    }
  `,
  styles: `
    :host {
      display: flex;
      flex-direction: column;
      min-height: 100dvh;
    }
    header {
      order: -2;
      border-bottom: 1px solid var(--line);
      background: var(--surface);
      padding: 8px 16px;
    }
    .bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      min-height: 44px;
      gap: 8px;
      max-width: var(--wide);
      margin: 0 auto;
    }
    /* Account actions are secondary: they must not compete with the content. */
    .bar button {
      padding: 0 12px;
      border-color: transparent;
      color: var(--accent);
    }
    .language {
      margin: 0 0 0 auto;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 1.25rem;
      font-weight: 700;
      color: var(--ink);
    }
    /* Under the header on a wide screen; a tab bar at the bottom of a phone. */
    nav {
      order: -1;
      display: flex;
      gap: 24px;
      width: 100%;
      max-width: calc(var(--wide) + 32px);
      margin: 0 auto;
      padding: 0 16px;
    }
    nav a {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      min-height: 44px;
      border-bottom: 2px solid transparent;
      color: var(--ink-muted);
      font-weight: 600;
      text-decoration: none;
    }
    nav a:hover,
    nav a.on {
      color: var(--ink);
    }
    nav a.on {
      border-bottom-color: var(--accent);
    }
    main {
      display: flex;
      flex: 1;
      flex-direction: column;
      width: 100%;
      min-width: 0;
      max-width: calc(var(--wide) + 32px);
      margin: 0 auto;
      padding: 16px 16px 0;
    }
    footer {
      padding: 16px;
      color: var(--ink-muted);
      font-size: 0.875rem;
      text-align: center;
    }
    footer a {
      color: var(--accent);
    }
    @media (max-width: 600px) {
      /* Icons alone keep the header on one line; the words stay for screen readers. */
      .label {
        position: absolute;
        width: 1px;
        height: 1px;
        overflow: hidden;
        clip-path: inset(50%);
        white-space: nowrap;
      }
      .who {
        display: none;
      }
      .bar button {
        width: 44px;
        padding: 0;
      }
      /* Four tabs share the width, each with its icon over its word. */
      nav a {
        flex: 1;
        flex-direction: column;
        justify-content: center;
        gap: 2px;
        min-width: 0;
        min-height: 56px;
        font-size: 0.8125rem;
        text-align: center;
      }
      nav {
        gap: 0;
        padding: 0;
        order: 1;
        position: sticky;
        bottom: 0;
        z-index: 2;
        justify-content: space-around;
        border-top: 1px solid var(--line);
        background: var(--surface);
      }
      nav a {
        border-bottom: 0;
      }
      nav a.on {
        color: var(--accent);
      }
    }
  `,
})
export class App {
  protected readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly languages = LANGUAGES;
  protected readonly names = LANGUAGE_NAMES;
  private readonly api = inject(Api);
  protected readonly accounts = inject(AccountStore);
  private readonly router = inject(Router);
  protected readonly copied = signal(false);
  /** The credit is shown only where fanart.tv's images are (FR-71). */
  protected readonly posters = signal(false);

  constructor() {
    const api = inject(Api);
    effect(() => {
      if (this.accounts.account()) {
        api.facets().subscribe((facets) => this.posters.set(facets.posters));
      }
    });
  }

  /** The ID is how to come back from another browser (FR-02). */
  protected copy(id: string): void {
    void navigator.clipboard.writeText(id).then(() => this.copied.set(true));
  }

  protected leave(): void {
    this.copied.set(false);
    this.accounts.leave().subscribe(() => void this.router.navigateByUrl('/account'));
  }

  protected choose(event: Event): void {
    const language = (event.target as HTMLSelectElement).value as Language;
    if (!this.accounts.account()) {
      this.i18n.adopt(language);
      return;
    }
    // The screen changes once the server has it, so that reloaded texts arrive translated.
    this.api.chooseLanguage(language).subscribe(() => this.i18n.adopt(language));
  }
}
