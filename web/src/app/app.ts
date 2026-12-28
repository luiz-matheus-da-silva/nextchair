import {
  LucideBookmark,
  LucideCheck,
  LucideCopy,
  LucideGlobe,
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
    RouterLink,
    RouterLinkActive,
    LucideHouse,
    LucideLayoutGrid,
    LucideMessageCircle,
    LucideBookmark,
    LucideCheck,
    LucideCopy,
    LucideGlobe,
    LucideLogOut,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <header>
      <div class="bar">
        <a class="brand" routerLink="/">
          <img src="logo.svg" alt="" width="33" height="32" />NextWatch
        </a>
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
        <div class="tools">
          <label class="language">
            <span class="visually-hidden">{{ t('language') }}</span>
            <svg lucideGlobe [size]="18"></svg>
            <select (change)="choose($event)">
              @for (code of languages; track code) {
                <option [value]="code" [selected]="code === i18n.language()">
                  {{ names[code] }}
                </option>
              }
            </select>
            <span class="code" aria-hidden="true">{{ i18n.language() }}</span>
          </label>
          @if (accounts.account(); as account) {
            <button
              type="button"
              class="avatar"
              popovertarget="account-menu"
              [attr.aria-label]="account.name"
            >
              {{ account.name.charAt(0).toUpperCase() }}
            </button>
            <div id="account-menu" popover>
              <p>{{ account.name }}</p>
              <button type="button" (click)="copy(account.id)">
                @if (copied()) {
                  <svg lucideCheck [size]="18"></svg>
                } @else {
                  <svg lucideCopy [size]="18"></svg>
                }
                {{ t(copied() ? 'copied' : 'copyId') }}
              </button>
              <button type="button" (click)="leave()">
                <svg lucideLogOut [size]="18"></svg> {{ t('switch') }}
              </button>
            </div>
          }
        </div>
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
  `,
  styles: `
    :host {
      display: flex;
      flex-direction: column;
      min-height: 100dvh;
      padding-bottom: var(--tabs);
    }
    /* One bar that stays. No blur behind it: that would trap the phone's fixed tab bar. */
    header {
      position: sticky;
      top: 0;
      z-index: 5;
      border-bottom: 1px solid var(--line);
      background: var(--surface);
    }
    .bar {
      display: flex;
      align-items: center;
      gap: 32px;
      height: calc(var(--bar) - 1px);
      max-width: calc(var(--wide) + 32px);
      margin: 0 auto;
      padding: 0 16px;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 8px;
      min-height: 44px;
      color: var(--ink);
      font-size: 1.25rem;
      font-weight: 700;
      letter-spacing: -0.01em;
      text-decoration: none;
    }
    nav {
      display: flex;
      gap: 4px;
    }
    nav a {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      min-height: 44px;
      padding: 0 16px;
      border-radius: 999px;
      color: var(--ink-muted);
      font-weight: 600;
      text-decoration: none;
      transition:
        background-color 150ms ease-out,
        color 150ms ease-out;
    }
    nav a:hover {
      background: var(--line);
      color: var(--ink);
    }
    nav a.on {
      background: rgb(242 181 68 / 16%);
      color: var(--accent);
    }
    .tools {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-left: auto;
    }
    .language {
      position: relative;
      display: flex;
      align-items: center;
      margin: 0;
    }
    .language > svg {
      position: absolute;
      left: 12px;
      color: var(--ink-muted);
      pointer-events: none;
    }
    .language select {
      padding: 0 8px 0 36px;
      border-color: var(--line);
      border-radius: 999px;
    }
    .code {
      display: none;
    }
    .avatar {
      width: 44px;
      padding: 0;
      border-radius: 50%;
      font-size: 1.125rem;
    }
    /* Account actions are rare: they wait behind the initial. */
    #account-menu {
      position: fixed;
      inset: auto;
      top: calc(var(--bar) - 4px);
      right: max(16px, calc((100vw - var(--wide)) / 2));
      min-width: 220px;
      margin: 0;
      padding: 8px;
      border: 1px solid var(--line-strong);
      border-radius: var(--radius-card);
      background: var(--surface);
      color: var(--ink);
      box-shadow: 0 16px 40px rgb(0 0 0 / 50%);
    }
    #account-menu:popover-open {
      display: flex;
      flex-direction: column;
      gap: 4px;
      animation: arrive 150ms ease-out;
    }
    #account-menu p {
      margin: 0;
      padding: 8px 12px;
      border-bottom: 1px solid var(--line);
      font-weight: 700;
    }
    #account-menu button {
      justify-content: flex-start;
      padding: 0 12px;
      border-color: transparent;
      background: transparent;
      color: var(--ink);
    }
    #account-menu button:hover {
      background: var(--line);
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
    /* Narrower than the four labelled tabs need: they move to the bottom of the screen. */
    @media (max-width: 800px) {
      .bar {
        gap: 8px;
      }
      nav {
        position: fixed;
        inset: auto 0 0 0;
        justify-content: space-around;
        gap: 0;
        border-top: 1px solid var(--line);
        background: var(--surface);
      }
      nav a {
        flex: 1;
        flex-direction: column;
        justify-content: center;
        gap: 2px;
        min-width: 0;
        min-height: 56px;
        padding: 0;
        border-radius: 0;
        font-size: 0.8125rem;
        text-align: center;
      }
      nav a:hover,
      nav a.on {
        background: transparent;
      }
      /* The picker shows two letters; the whole list opens from them. */
      .language {
        width: 76px;
        height: 44px;
      }
      .language select {
        position: absolute;
        inset: 0;
        width: 100%;
        opacity: 0;
      }
      .language:focus-within {
        outline: 2px solid var(--accent);
      }
      .language {
        justify-content: center;
        border: 1px solid var(--line);
        border-radius: 999px;
      }
      .code {
        display: block;
        padding-left: 24px;
        text-transform: uppercase;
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
