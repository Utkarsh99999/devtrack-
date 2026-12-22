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
      const message =
        apiError?.error?.message ||
        (error.status === 0
          ? 'Cannot reach the DevTrack API server. Ensure Docker Compose is running.'
          : error.message || 'An unexpected HTTP error occurred.');

      return throwError(() => ({
        status: error.status,
        code: apiError?.error?.code ?? 'NETWORK_ERROR',
        message,
        requestId: apiError?.error?.request_id ?? error.headers.get('X-Request-ID'),
      }));
    })
  );
};
