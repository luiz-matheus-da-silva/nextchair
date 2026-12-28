import { LucideArrowRight, LucidePlay } from '@lucide/angular';
import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { Observable } from 'rxjs';
import { AccountStore } from './account.store';

@Component({
  selector: 'app-account-page',
  imports: [LucideArrowRight, LucidePlay],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <h1>Who is watching?</h1>
    <p>Your taste and watchlist stay with your account. No password.</p>

    <form (submit)="create($event, name.value)">
      <label for="name">Your name</label>
      <div class="row">
        <input #name id="name" type="text" maxlength="80" autocomplete="given-name" required />
        <button type="submit" [disabled]="busy()"><svg lucidePlay [size]="18"></svg> Start</button>
      </div>
    </form>

    <form (submit)="use($event, id.value)">
      <label for="id">Or return with your account ID</label>
      <div class="row">
        <input #id id="id" type="text" autocomplete="off" required />
        <button type="submit" class="quiet" [disabled]="busy()">
          Continue <svg lucideArrowRight [size]="18"></svg>
        </button>
      </div>
    </form>

    @if (error(); as message) {
      <p class="error" role="alert">{{ message }}</p>
    }
  `,
  styles: `
    :host {
      display: block;
      width: 100%;
      max-width: var(--column);
      margin-inline: auto;
      margin-top: 24px;
      padding: 24px;
      border: 1px solid var(--line);
      border-radius: var(--radius-card);
      background: var(--surface);
      animation: arrive 180ms ease-out;
    }
    h1 {
      margin-top: 0;
    }
    form {
      margin-top: 24px;
    }
    /* Returning is the less common path. */
    form + form {
      padding-top: 24px;
      border-top: 1px solid var(--line);
    }
    @media (max-width: 480px) {
      .row {
        flex-direction: column;
      }
      input {
        flex: none;
      }
    }
  `,
})
export class AccountPage {
  private readonly store = inject(AccountStore);
  private readonly router = inject(Router);
  protected readonly busy = signal(false);
  protected readonly error = signal<string | null>(null);

  protected create(event: Event, name: string): void {
    event.preventDefault();
    if (name.trim()) {
      this.enter(this.store.create(name.trim()));
    }
  }

  protected use(event: Event, id: string): void {
    event.preventDefault();
    if (id.trim()) {
      this.enter(this.store.use(id.trim()));
    }
  }

  private enter(request: Observable<unknown>): void {
    this.busy.set(true);
    this.error.set(null);
    request.subscribe({
      next: () => void this.router.navigateByUrl('/'),
      error: (failure: HttpErrorResponse) => {
        this.busy.set(false);
        this.error.set(
          failure.status === 404 || failure.status === 422
            ? 'There is no account with that ID.'
            : 'The assistant is not reachable. Is the API running?',
        );
      },
    });
  }
}
