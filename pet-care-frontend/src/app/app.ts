import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';

/** Root mínimo: el shell se decide por ruta (login/registro vs zona privada). */
@Component({
  selector: 'app-root',
  imports: [RouterOutlet],
  template: `<router-outlet />`,
})
export class App {}
