import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { ActivatedRouteSnapshot, RouterStateSnapshot } from '@angular/router';
import { AuthService } from './auth.service';

/**
 * Lógica común de sesión. Si hay token pero el perfil todavía no se
 * cargó (recarga de página), lo pide una única vez a /usuarios/me.
 * Devuelve true o una UrlTree al /login.
 */
async function verificarSesion(
  router: Router,
  state: RouterStateSnapshot,
): Promise<boolean | ReturnType<Router['createUrlTree']>> {
  const auth = inject(AuthService);

  if (!auth.token()) {
    return router.createUrlTree(['/login'], { queryParams: { returnUrl: state.url } });
  }

  try {
    if (!auth.usuario()) {
      await auth.loadUsuario();
    }
    return true;
  } catch {
    auth.logout();
    return router.createUrlTree(['/login'], { queryParams: { returnUrl: state.url } });
  }
}

/** authGuard: exige sesión. */
export const authGuard: CanActivateFn = (route: ActivatedRouteSnapshot, state) =>
  verificarSesion(inject(Router), state);

/**
 * adminGuard: exige sesión Y rol 'administrador' (fuente: GET /usuarios/me).
 * Un cliente logueado que intenta /admin es redirigido a /.
 */
export const adminGuard: CanActivateFn = async (route, state) => {
  const auth = inject(AuthService);
  const router = inject(Router);

  const sesionOk = await verificarSesion(router, state);
  if (sesionOk !== true) {
    return sesionOk;
  }

  return auth.esAdmin() ? true : router.createUrlTree(['/']);
};

/**
 * profesionalGuard: exige sesión Y rol 'profesional'.
 * La cuenta profesional se crea desde el panel; un cliente que intenta
 * /profesional vuelve a /.
 */
export const profesionalGuard: CanActivateFn = async (route, state) => {
  const auth = inject(AuthService);
  const router = inject(Router);

  const sesionOk = await verificarSesion(router, state);
  if (sesionOk !== true) {
    return sesionOk;
  }

  return auth.esProfesional() ? true : router.createUrlTree(['/']);
};

/**
 * gestorGuard: exige sesion Y rol 'gestor'.
 * La cuenta gestor la crea el admin desde el panel; un cliente que
 * intenta /gestor vuelve a /.
 */
export const gestorGuard: CanActivateFn = async (route, state) => {
  const auth = inject(AuthService);
  const router = inject(Router);

  const sesionOk = await verificarSesion(router, state);
  if (sesionOk !== true) {
    return sesionOk;
  }

  return auth.esGestor() ? true : router.createUrlTree(['/']);
};
