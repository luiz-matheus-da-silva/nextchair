import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { Router, RouterOutlet } from '@angular/router';
import { AccountStore } from './features/account/account.store';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <header>
      <div class="bar">
        <span class="brand">NextChair</span>
        @if (accounts.account(); as account) {
          <span class="who">{{ account.name }}</span>
          <button type="button" class="quiet" (click)="copy(account.id)">
            {{ copied() ? 'Copied' : 'Copy ID' }}
          </button>
          <button type="button" class="quiet" (click)="leave()">Switch account</button>
        }
      </div>
    </header>
    <main>
      <router-outlet />
    </main>
  `,
  styles: `
    header {
      border-bottom: 1px solid var(--line);
      background: var(--surface);
      padding: 12px 16px;
    }
    .bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
      max-width: var(--column);
      margin: 0 auto;
    }
    .who {
      margin-left: auto;
    }
    .brand {
      font-weight: 700;
      color: var(--pole);
    }
    main {
      max-width: var(--column);
      margin: 0 auto;
      padding: 16px;
    }
  `,
})
export class App {
  protected readonly accounts = inject(AccountStore);
  private readonly router = inject(Router);
  protected readonly copied = signal(false);

  /** The ID is how to come back from another browser (FR-56). */
  protected copy(id: string): void {
    void navigator.clipboard.writeText(id).then(() => this.copied.set(true));
  }

  protected leave(): void {
    this.copied.set(false);
    this.accounts.leave().subscribe(() => void this.router.navigateByUrl('/account'));
  }
}
