import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { tap } from 'rxjs';

/** Where to go when something is not running, remembering the way back (FR-76). */
export function outage(router: Router, why: 'offline' | 'ai', from: string) {
  return router.createUrlTree(['/unavailable'], { queryParams: { why, from } });
}

/** A request that never reached a working API leads to the error page. */
export const watchOutage: HttpInterceptorFn = (request, next) => {
  const router = inject(Router);
  return next(request).pipe(
    tap({
      error: (failure: HttpErrorResponse) => {
        // 0 is no network; a proxy in front of a stopped API answers with a 5xx.
        const down = failure.status === 0 || failure.status >= 500;
        if (down && !router.url.startsWith('/unavailable')) {
          void router.navigateByUrl(outage(router, 'offline', router.url));
        }
      },
    }),
  );
};
