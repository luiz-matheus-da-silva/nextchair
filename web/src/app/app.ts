import { LucideCheck, LucideCopy, LucideLogOut } from '@lucide/angular';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AccountStore } from './features/account/account.store';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, LucideCheck, LucideCopy, LucideLogOut],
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
      @if (accounts.account()) {
        <nav aria-label="Main">
          <a
            routerLink="/"
            routerLinkActive="on"
            ariaCurrentWhenActive="page"
            [routerLinkActiveOptions]="{ exact: true }"
            >Chat</a
          >
          <a routerLink="/titles" routerLinkActive="on" ariaCurrentWhenActive="page">All titles</a>
          <a routerLink="/for-you" routerLinkActive="on" ariaCurrentWhenActive="page">For you</a>
        </nav>
      }
    </header>
    <main>
      <router-outlet />
    </main>
  `,
  styles: `
    :host {
      display: flex;
      flex-direction: column;
      min-height: 100dvh;
    }
    header {
      border-bottom: 1px solid var(--line);
      background: var(--surface);
      padding: 8px 16px 0;
    }
    .bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      min-height: 44px;
      gap: 8px;
      max-width: var(--column);
      margin: 0 auto;
    }
    /* Account actions are secondary: they must not compete with the conversation. */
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
    nav {
      display: flex;
      gap: 24px;
      max-width: var(--column);
      margin: 0 auto;
    }
    nav a {
      display: inline-flex;
      align-items: center;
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
      max-width: calc(var(--column) + 32px);
      margin: 0 auto;
      padding: 16px 16px 0;
    }
  `,
})
export class App {
  protected readonly accounts = inject(AccountStore);
  private readonly router = inject(Router);
  protected readonly copied = signal(false);

  /** The ID is how to come back from another browser (FR-02). */
  protected copy(id: string): void {
    void navigator.clipboard.writeText(id).then(() => this.copied.set(true));
  }

  protected leave(): void {
    this.copied.set(false);
    this.accounts.leave().subscribe(() => void this.router.navigateByUrl('/account'));
  }
}
