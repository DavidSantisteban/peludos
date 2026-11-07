import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { AuthService } from './auth.service';

/**
 * Agrega Authorization: Bearer <token> a cada request saliente.
 * Un 401 limpia la sesion y manda al login (token vencido o invalido).
 */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(AuthService);
  const router = inject(Router);

  const token = auth.token();
  const conAuth = token
    ? req.clone({ headers: req.headers.set('Authorization', `Bearer ${token}`) })
    : req;

  return next(conAuth).pipe(
    catchError((err: unknown) => {
      // Login y register responden 401/400 legítimamente: ahí no cerramos sesión.
      const es401 = err instanceof HttpErrorResponse && err.status === 401;
      const reqDeAuth = req.url.includes('/auth/login') || req.url.includes('/auth/register');
      if (es401 && !reqDeAuth) {
        auth.logout();
        router.navigate(['/login']);
      }
      return throwError(() => err);
    }),
  );
};
