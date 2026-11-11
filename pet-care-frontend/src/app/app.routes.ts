import { Routes } from '@angular/router';
import { authGuard, adminGuard, profesionalGuard } from './core/guards';

export const routes: Routes = [
  {
    path: 'login',
    loadComponent: () => import('./features/auth/login/login').then((m) => m.Login),
  },
  {
    path: 'registro',
    loadComponent: () => import('./features/auth/registro/registro').then((m) => m.Registro),
  },
  {
    path: '',
    canActivate: [authGuard],
    loadComponent: () => import('./features/shell/shell').then((m) => m.Shell),
    children: [
      {
        path: '',
        loadComponent: () => import('./features/home/home').then((m) => m.Home),
      },
      {
        path: 'mascotas',
        loadComponent: () => import('./features/mascotas/mascotas').then((m) => m.Mascotas),
      },
      {
        path: 'mascotas/nueva',
        loadComponent: () =>
          import('./features/mascotas/mascota-form/mascota-form').then((m) => m.MascotaForm),
      },
      {
        path: 'mascotas/:id',
        loadComponent: () =>
          import('./features/mascotas/mascota-form/mascota-form').then((m) => m.MascotaForm),
      },
      {
        path: 'mascotas/:id/salud',
        loadComponent: () => import('./features/salud/salud').then((m) => m.Salud),
      },
      {
        path: 'citas/nueva',
        loadComponent: () => import('./features/citas/cita-nueva').then((m) => m.CitaNueva),
      },
      {
        path: 'citas/:id',
        loadComponent: () => import('./features/citas/cita').then((m) => m.CitaDetalle),
      },
      {
        path: 'citas',
        loadComponent: () => import('./features/citas/citas').then((m) => m.Citas),
      },
      {
        path: 'tienda',
        loadComponent: () => import('./features/tienda/tienda').then((m) => m.Tienda),
      },
      {
        path: 'carrito',
        loadComponent: () => import('./features/tienda/carrito').then((m) => m.CarritoPage),
      },
      {
        path: 'pedidos',
        loadComponent: () => import('./features/tienda/pedidos').then((m) => m.Pedidos),
      },
      {
        path: 'profesional',
        canActivate: [profesionalGuard],
        children: [
          {
            path: '',
            loadComponent: () =>
              import('./features/profesional/profesional').then((m) => m.ProfesionalPortal),
          },
          {
            path: 'pedidos',
            loadComponent: () =>
              import('./features/profesional/pedidos/pedidos').then(
                (m) => m.PedidosVeterinaria,
              ),
          },
        ],
      },
      {
        path: 'admin',
        canActivate: [adminGuard],
        children: [
          {
            path: '',
            loadComponent: () =>
              import('./features/admin/admin-home/admin-home').then((m) => m.AdminHome),
          },
          {
            path: 'usuarios',
            loadComponent: () =>
              import('./features/admin/usuarios/usuarios').then((m) => m.AdminUsuarios),
          },
          {
            path: 'profesionales',
            loadComponent: () =>
              import('./features/admin/profesionales/profesionales').then(
                (m) => m.AdminProfesionales,
              ),
          },
          {
            path: 'veterinarias',
            loadComponent: () =>
              import('./features/admin/veterinarias/veterinarias').then(
                (m) => m.AdminVeterinarias,
              ),
          },
          {
            path: 'productos',
            loadComponent: () =>
              import('./features/admin/productos/productos').then((m) => m.AdminProductos),
          },
          {
            path: 'pedidos',
            loadComponent: () =>
              import('./features/admin/pedidos/pedidos').then((m) => m.AdminPedidos),
          },
        ],
      },
    ],
  },
  { path: '**', redirectTo: '' },
];
