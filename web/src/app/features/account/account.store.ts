import { Injectable, inject, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { Observable, catchError, map, of, tap, throwError } from 'rxjs';
import { I18n } from '../../core/i18n';
import { Account, Api } from '../../core/api';

/** Which account this browser uses (FR-56). */
@Injectable({ providedIn: 'root' })
export class AccountStore {
  private readonly api = inject(Api);
  private readonly i18n = inject(I18n);
  private readonly current = signal<Account | null>(null);
  readonly account = this.current.asReadonly();

  /** True when an account is in use, asking the server if this page does not know yet. */
  restore(): Observable<boolean> {
    if (this.current()) {
      return of(true);
    }
    return this.api.session().pipe(
      tap((account) => this.enter(account)),
      map(() => true),
      catchError((failure: HttpErrorResponse) =>
        failure.status === 401 ? of(false) : throwError(() => failure),
      ),
    );
  }

  create(name: string): Observable<Account> {
    const language = this.i18n.language();
    return this.api.createAccount(name, language).pipe(tap((account) => this.enter(account)));
  }

  use(id: string): Observable<Account> {
    return this.api.useAccount(id).pipe(tap((account) => this.enter(account)));
  }

  private enter(account: Account): void {
    this.current.set(account);
    this.i18n.adopt(account.language);
  }

  leave(): Observable<unknown> {
    return this.api.leave().pipe(tap(() => this.current.set(null)));
  }
}
