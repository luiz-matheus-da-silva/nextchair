import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { retry, throwError, timer } from 'rxjs';

const ATTEMPTS = 2;
const FIRST_WAIT = 400;
// No network, a timeout, or a server or proxy that may answer the next time.
const PASSING = [0, 408, 500, 502, 503, 504];

/**
 * Tries again what failed in passing (NFR-10). A POST is left alone: sent twice, a chat message
 * or a new account would happen twice.
 */
export const retryPassing: HttpInterceptorFn = (request, next) => {
  if (request.method === 'POST') {
    return next(request);
  }
  return next(request).pipe(
    retry({
      count: ATTEMPTS,
      delay: (failure: HttpErrorResponse, attempt) =>
        PASSING.includes(failure.status)
          ? timer(FIRST_WAIT * 2 ** (attempt - 1))
          : throwError(() => failure),
    }),
  );
};
