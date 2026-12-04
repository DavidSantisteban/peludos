import { HttpInterceptorFn } from '@angular/common/http';

/**
 * Antepone /api a toda peticion relativa dirigida al backend.
 * Evita colisiones entre rutas SPA (/mascotas, /pedidos) y endpoints REST
 * al recargar la pagina en nginx o ng serve.
 */
export const apiPrefixInterceptor: HttpInterceptorFn = (req, next) => {
  if (req.url.startsWith('/') && !req.url.startsWith('/api/') && req.url !== '/api') {
    return next(req.clone({ url: `/api${req.url}` }));
  }
  return next(req);
};
