import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { catchError, throwError } from 'rxjs';

import { ErrorResponse } from '../models/api.models';

/**
 * Normalizes FastAPI error responses matching our ErrorResponse envelope.
 * React/Node comparison: analogous to an Axios response error interceptor.
 */
export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  return next(req).pipe(
    catchError((error: HttpErrorResponse) => {
      const apiError = error.error as Partial<ErrorResponse> | undefined;
      const details = apiError?.error?.details as Array<{ msg?: string }> | null | undefined;
      const firstDetailMsg =
        Array.isArray(details) && details.length > 0 ? details[0]?.msg : undefined;

      let message = apiError?.error?.message || '';
      if (apiError?.error?.code === 'VALIDATION_ERROR' && firstDetailMsg) {
        message = firstDetailMsg.replace(/^Value error,\s*/i, '');
      }

      if (!message) {
        if (error.status === 0) {
          message = 'Unable to reach the server. Please check your internet connection and try again.';
        } else if (error.status === 502 || error.status === 503 || error.status === 504) {
          message = 'The server is waking up or temporarily unavailable. Please try again in a moment.';
        } else if (error.status === 429) {
          message = 'Too many requests. Please wait a moment and try again.';
        } else {
          message = error.message || 'An unexpected error occurred. Please try again.';
        }
      }

      return throwError(() => ({
        status: error.status,
        code: apiError?.error?.code ?? 'NETWORK_ERROR',
        message,
        requestId: apiError?.error?.request_id ?? error.headers.get('X-Request-ID'),
      }));
    })
  );
};
