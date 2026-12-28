import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { catchError, map, of } from 'rxjs';
import { outage } from '../../core/outage';
import { AccountStore } from './account.store';

export const needsAccount: CanActivateFn = (_route, state) => {
  const router = inject(Router);
  return inject(AccountStore)
    .restore()
    .pipe(
      map((found) => found || router.parseUrl('/account')),
      // Not "no account" but "no answer": say so instead of asking who is watching.
      catchError(() => of(outage(router, 'offline', state.url))),
    );
};
