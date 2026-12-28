import { Injectable, inject, signal } from '@angular/core';
import { Observable, catchError, map, of, tap } from 'rxjs';
import { Account, Api } from '../../core/api';

/** Which account this browser uses (FR-56). */
@Injectable({ providedIn: 'root' })
export class AccountStore {
  private readonly api = inject(Api);
  private readonly current = signal<Account | null>(null);
  readonly account = this.current.asReadonly();

  /** True when an account is in use, asking the server if this page does not know yet. */
  restore(): Observable<boolean> {
    if (this.current()) {
      return of(true);
    }
    return this.api.session().pipe(
      tap((account) => this.current.set(account)),
      map(() => true),
      catchError(() => of(false)),
    );
  }

  create(name: string): Observable<Account> {
    return this.api.createAccount(name).pipe(tap((account) => this.current.set(account)));
  }

  use(id: string): Observable<Account> {
    return this.api.useAccount(id).pipe(tap((account) => this.current.set(account)));
  }

  leave(): Observable<unknown> {
    return this.api.leave().pipe(tap(() => this.current.set(null)));
  }
}
