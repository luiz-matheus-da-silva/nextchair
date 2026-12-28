import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { map } from 'rxjs';
import { AccountStore } from './account.store';

export const needsAccount: CanActivateFn = () => {
  const router = inject(Router);
  return inject(AccountStore)
    .restore()
    .pipe(map((found) => found || router.parseUrl('/account')));
};
