import { Component, input } from '@angular/core';

export type IllustrationKind =
  | 'logo'
  | 'dog'
  | 'cat'
  | 'pet'
  | 'empty-pets'
  | 'empty-citas'
  | 'empty-store'
  | 'empty-cart'
  | 'empty-orders';

/**
 * Ilustraciones vectoriales propias de PeludOS en paleta Cartilla Veterinaria Tactil
 * (verde pino #1F5E4B, naranja collar #E86A33, amarillo chapa #F2B705, lino #F6F3EB).
 */
@Component({
  selector: 'app-pet-illustration',
  standalone: true,
  template: `
    @switch (kind()) {
      @case ('logo') {
        <svg [attr.width]="size()" [attr.height]="size()" viewBox="0 0 40 40" fill="none" aria-hidden="true">
          <rect width="40" height="40" rx="13" fill="#E86A33" />
          <circle cx="13.5" cy="15.5" r="2.7" fill="#FFFDF8" />
          <circle cx="20" cy="12" r="2.9" fill="#FFFDF8" />
          <circle cx="26.5" cy="15.5" r="2.7" fill="#FFFDF8" />
          <path
            d="M13.8 24.4c0-3 2.8-5.4 6.2-5.4s6.2 2.4 6.2 5.4c0 2.2-1.5 3.6-3.2 4.1-.9.3-1.9 1-3 1s-2.1-.7-3-1c-1.7-.5-3.2-1.9-3.2-4.1Z"
            fill="#FFFDF8"
          />
          <circle cx="20" cy="24.8" r="1.8" fill="#F2B705" />
        </svg>
      }
      @case ('dog') {
        <svg [attr.width]="size()" [attr.height]="size()" viewBox="0 0 64 64" fill="none" aria-hidden="true">
          <rect width="64" height="64" rx="18" fill="#FDECE4" />
          <path d="M16 26c-4 1-6 6-4 11 1.5 3.5 5 4 7 2" fill="#E86A33" />
          <path d="M48 26c4 1 6 6 4 11-1.5 3.5-5 4-7 2" fill="#E86A33" />
          <rect x="17" y="18" width="30" height="30" rx="14" fill="#FFFDF8" stroke="#1F5E4B" stroke-width="2.4" />
          <circle cx="26" cy="31" r="2.2" fill="#1D2B27" />
          <circle cx="38" cy="31" r="2.2" fill="#1D2B27" />
          <ellipse cx="32" cy="36.5" rx="3.4" ry="2.4" fill="#1F5E4B" />
          <path d="M28.5 41c1.8 2 5.2 2 7 0" stroke="#1F5E4B" stroke-width="2.2" stroke-linecap="round" />
          <circle cx="32" cy="51" r="4" fill="#F2B705" stroke="#1F5E4B" stroke-width="2" />
        </svg>
      }
      @case ('cat') {
        <svg [attr.width]="size()" [attr.height]="size()" viewBox="0 0 64 64" fill="none" aria-hidden="true">
          <rect width="64" height="64" rx="18" fill="#E2F0EB" />
          <path d="M18 30V16l10 8h8l10-8v14c0 10-6.5 17-14 17s-14-7-14-17Z" fill="#FFFDF8" stroke="#1F5E4B" stroke-width="2.4" stroke-linejoin="round" />
          <path d="M21 21l4 3.5M43 21l-4 3.5" stroke="#E86A33" stroke-width="2.4" stroke-linecap="round" />
          <circle cx="26.5" cy="33" r="2.2" fill="#1D2B27" />
          <circle cx="37.5" cy="33" r="2.2" fill="#1D2B27" />
          <path d="M30 37.5h4l-2 2-2-2Z" fill="#E86A33" />
          <path d="M13 35h6M45 35h6M14 39l5-1M45 38l5 1" stroke="#1F5E4B" stroke-width="1.8" stroke-linecap="round" />
        </svg>
      }
      @case ('pet') {
        <svg [attr.width]="size()" [attr.height]="size()" viewBox="0 0 64 64" fill="none" aria-hidden="true">
          <rect width="64" height="64" rx="18" fill="#FEF6D8" />
          <circle cx="23" cy="24" r="4.2" fill="#1F5E4B" />
          <circle cx="32" cy="19.5" r="4.5" fill="#1F5E4B" />
          <circle cx="41" cy="24" r="4.2" fill="#1F5E4B" />
          <path d="M22.5 38.5c0-4.6 4.2-8.2 9.5-8.2s9.5 3.6 9.5 8.2c0 3.3-2.2 5.4-4.8 6.2-1.4.4-2.9 1.6-4.7 1.6s-3.3-1.2-4.7-1.6c-2.6-.8-4.8-2.9-4.8-6.2Z" fill="#E86A33" />
        </svg>
      }
      @case ('empty-pets') {
        <svg [attr.width]="size()" [attr.height]="size()" viewBox="0 0 96 96" fill="none" aria-hidden="true">
          <rect x="8" y="12" width="80" height="72" rx="22" fill="#EFEADF" />
          <rect x="20" y="24" width="56" height="48" rx="14" fill="#FFFDF8" stroke="#1F5E4B" stroke-width="2.4" />
          <circle cx="40" cy="44" r="3" fill="#E86A33" />
          <circle cx="48" cy="39" r="3.2" fill="#E86A33" />
          <circle cx="56" cy="44" r="3" fill="#E86A33" />
          <path d="M40.5 54.5c0-3.4 3.3-6 7.5-6s7.5 2.6 7.5 6c0 2.5-1.8 4-3.8 4.6-1.1.3-2.3 1.2-3.7 1.2s-2.6-.9-3.7-1.2c-2-.6-3.8-2.1-3.8-4.6Z" fill="#1F5E4B" />
          <circle cx="72" cy="26" r="8" fill="#F2B705" stroke="#1F5E4B" stroke-width="2.2" />
          <path d="M72 22.5v7M68.5 26h7" stroke="#1F5E4B" stroke-width="2.2" stroke-linecap="round" />
        </svg>
      }
      @case ('empty-citas') {
        <svg [attr.width]="size()" [attr.height]="size()" viewBox="0 0 96 96" fill="none" aria-hidden="true">
          <rect x="8" y="12" width="80" height="72" rx="22" fill="#E2F0EB" />
          <rect x="22" y="26" width="52" height="46" rx="12" fill="#FFFDF8" stroke="#1F5E4B" stroke-width="2.4" />
          <path d="M22 38h52" stroke="#1F5E4B" stroke-width="2.4" />
          <path d="M35 20v10M61 20v10" stroke="#1F5E4B" stroke-width="2.6" stroke-linecap="round" />
          <rect x="31" y="46" width="12" height="10" rx="3" fill="#FDECE4" stroke="#E86A33" stroke-width="2" />
          <path d="M50 49h15M50 56h10" stroke="#1F5E4B" stroke-width="2.2" stroke-linecap="round" />
        </svg>
      }
      @case ('empty-store') {
        <svg [attr.width]="size()" [attr.height]="size()" viewBox="0 0 96 96" fill="none" aria-hidden="true">
          <rect x="8" y="12" width="80" height="72" rx="22" fill="#FDECE4" />
          <path d="M24 38 28 24h40l4 14a6 6 0 0 1-12 0 6 6 0 0 1-12 0 6 6 0 0 1-12 0 6 6 0 0 1-12 0Z" fill="#E86A33" stroke="#1F5E4B" stroke-width="2.4" stroke-linejoin="round" />
          <path d="M28 43v27h40V43" fill="#FFFDF8" stroke="#1F5E4B" stroke-width="2.4" stroke-linejoin="round" />
          <rect x="41" y="54" width="14" height="16" rx="3" fill="#FEF6D8" stroke="#1F5E4B" stroke-width="2.2" />
        </svg>
      }
      @case ('empty-cart') {
        <svg [attr.width]="size()" [attr.height]="size()" viewBox="0 0 96 96" fill="none" aria-hidden="true">
          <rect x="8" y="12" width="80" height="72" rx="22" fill="#FEF6D8" />
          <path d="M24 32h8l7 28h26l5-19H35" stroke="#1F5E4B" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="#FFFDF8" />
          <circle cx="42" cy="69" r="4" fill="#E86A33" stroke="#1F5E4B" stroke-width="2.2" />
          <circle cx="62" cy="69" r="4" fill="#E86A33" stroke="#1F5E4B" stroke-width="2.2" />
        </svg>
      }
      @case ('empty-orders') {
        <svg [attr.width]="size()" [attr.height]="size()" viewBox="0 0 96 96" fill="none" aria-hidden="true">
          <rect x="8" y="12" width="80" height="72" rx="22" fill="#EFEADF" />
          <path d="M48 22 72 35v26L48 74 24 61V35l24-13Z" fill="#FFFDF8" stroke="#1F5E4B" stroke-width="2.4" stroke-linejoin="round" />
          <path d="M48 48 72 35M48 48v26M48 48 24 35" stroke="#1F5E4B" stroke-width="2.2" />
          <path d="M36 28.5 60 41.5" stroke="#E86A33" stroke-width="3" stroke-linecap="round" />
        </svg>
      }
    }
  `,
})
export class PetIllustration {
  kind = input.required<IllustrationKind>();
  size = input<number>(64);
}
