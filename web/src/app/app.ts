import {
  LucideCheck,
  LucideCopy,
  LucideHouse,
  LucideLayoutGrid,
  LucideLogOut,
  LucideMessageCircle,
} from '@lucide/angular';
import { ChangeDetectionStrategy, Component, effect, inject, signal } from '@angular/core';
import { Api } from './core/api';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AccountStore } from './features/account/account.store';

@Component({
  selector: 'app-root',
  imports: [
    RouterOutlet,
    RouterLink,
    RouterLinkActive,
    LucideHouse,
    LucideLayoutGrid,
    LucideMessageCircle,
    LucideCheck,
    LucideCopy,
    LucideLogOut,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <header>
      <div class="bar">
        <span class="brand"><img src="logo.svg" alt="" width="33" height="32" />NextWatch</span>
        @if (accounts.account(); as account) {
          <span class="who">{{ account.name }}</span>
          <button type="button" class="quiet" (click)="copy(account.id)">
            @if (copied()) {
              <svg lucideCheck [size]="18"></svg>
            } @else {
              <svg lucideCopy [size]="18"></svg>
            }
            {{ copied() ? 'Copied' : 'Copy ID' }}
          </button>
          <button type="button" class="quiet" (click)="leave()">
            <svg lucideLogOut [size]="18"></svg> Switch
          </button>
        }
      </div>
    </header>
    <main>
      <router-outlet />
    </main>
    @if (posters()) {
      <footer>
        <a href="https://www.themoviedb.org" target="_blank" rel="noopener">
          <img src="tmdb.svg" alt="TMDB" width="92" height="12" />
        </a>
        This product uses the TMDB API but is not endorsed or certified by TMDB.
      </footer>
    }
    @if (accounts.account()) {
      <nav aria-label="Main">
        <a
          routerLink="/"
          routerLinkActive="on"
          ariaCurrentWhenActive="page"
          [routerLinkActiveOptions]="{ exact: true }"
          ><svg lucideHouse [size]="20"></svg> Home</a
        >
        <a routerLink="/browse" routerLinkActive="on" ariaCurrentWhenActive="page"
          ><svg lucideLayoutGrid [size]="20"></svg> Browse</a
        >
        <a routerLink="/chat" routerLinkActive="on" ariaCurrentWhenActive="page"
          ><svg lucideMessageCircle [size]="20"></svg> Chat</a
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
    .who {
      margin-left: auto;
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
    footer img {
      margin-right: 8px;
      vertical-align: baseline;
    }
    @media (max-width: 600px) {
      nav {
        order: 1;
        position: sticky;
        bottom: 0;
        z-index: 2;
        justify-content: space-around;
        border-top: 1px solid var(--line);
        background: var(--surface);
      }
      nav a {
        flex-direction: column;
        justify-content: center;
        gap: 0;
        min-width: 72px;
        min-height: 56px;
        border-bottom: 0;
        font-size: 0.875rem;
      }
      nav a.on {
        color: var(--accent);
      }
    }
  `,
})
export class App {
  protected readonly accounts = inject(AccountStore);
  private readonly router = inject(Router);
  protected readonly copied = signal(false);
  /** The credit is shown only where TMDB's images are (FR-71). */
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
}
