import { Component, input } from '@angular/core';

export type IconName =
  | 'paw'
  | 'dog'
  | 'cat'
  | 'cart'
  | 'store'
  | 'bag'
  | 'calendar'
  | 'clock'
  | 'clinic'
  | 'stethoscope'
  | 'syringe'
  | 'pill'
  | 'bell'
  | 'chat'
  | 'receipt'
  | 'package'
  | 'bone'
  | 'toy'
  | 'collar'
  | 'sparkle'
  | 'pin'
  | 'phone'
  | 'mail'
  | 'note'
  | 'check'
  | 'alert'
  | 'star'
  | 'user'
  | 'users'
  | 'close'
  | 'flag'
  | 'plus'
  | 'arrow-right'
  | 'arrow-left'
  | 'menu'
  | 'female'
  | 'male'
  | 'building';

/**
 * Iconografia vectorial unificada de PeludOS (trazo redondeado 1.8px, 0 dependencias).
 * Reemplaza todos los emojis usados como iconos de interfaz.
 */
@Component({
  selector: 'app-icon',
  standalone: true,
  template: `
    <svg
      [attr.width]="size()"
      [attr.height]="size()"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      [attr.stroke-width]="strokeWidth()"
      stroke-linecap="round"
      stroke-linejoin="round"
      class="inline-block shrink-0"
      aria-hidden="true"
    >
      @switch (name()) {
        @case ('paw') {
          <circle cx="7" cy="8.5" r="2" />
          <circle cx="12" cy="6" r="2" />
          <circle cx="17" cy="8.5" r="2" />
          <circle cx="19" cy="13.5" r="1.6" />
          <path d="M8.2 14.5c0-2 1.7-3.5 3.8-3.5s3.8 1.5 3.8 3.5c0 1.4-.9 2.3-2 2.7-.6.2-1.2.8-1.8.8s-1.2-.6-1.8-.8c-1.1-.4-2-1.3-2-2.7Z" />
        }
        @case ('dog') {
          <path d="M10 5.5 7.5 3 5 6.5V11a7 7 0 0 0 14 0V6.5L16.5 3 14 5.5Z" />
          <circle cx="9.5" cy="11.5" r=".7" fill="currentColor" stroke="none" />
          <circle cx="14.5" cy="11.5" r=".7" fill="currentColor" stroke="none" />
          <path d="M11 14.5h2l-1 1.2-1-1.2Z" />
          <path d="M10 17a2.5 2.5 0 0 0 4 0" />
        }
        @case ('cat') {
          <path d="M5 12V5l4 3h6l4-3v7a7 7 0 0 1-14 0Z" />
          <circle cx="9.5" cy="12" r=".7" fill="currentColor" stroke="none" />
          <circle cx="14.5" cy="12" r=".7" fill="currentColor" stroke="none" />
          <path d="M11 14.5h2l-1 1-1-1Z" />
          <path d="M3 13h2.5M18.5 13H21M3.5 15.5l2-.5M18.5 15l2 .5" />
        }
        @case ('cart') {
          <circle cx="9" cy="20" r="1.5" />
          <circle cx="18" cy="20" r="1.5" />
          <path d="M3 4h2.2l2.3 11.2a1.5 1.5 0 0 0 1.5 1.2h8.6a1.5 1.5 0 0 0 1.5-1.2L21 7.5H6" />
        }
        @case ('store') {
          <path d="M4 9.5 5.5 4h13L20 9.5a2.5 2.5 0 0 1-4 2 2.5 2.5 0 0 1-4 0 2.5 2.5 0 0 1-4 0 2.5 2.5 0 0 1-4-2Z" />
          <path d="M5.5 11.5V20h13v-8.5" />
          <path d="M10 20v-5h4v5" />
        }
        @case ('bag') {
          <path d="M6 8h12l1 12H5L6 8Z" />
          <path d="M9 8V6a3 3 0 0 1 6 0v2" />
        }
        @case ('calendar') {
          <rect x="3" y="5" width="18" height="16" rx="3" />
          <path d="M16 3v4M8 3v4M3 10h18" />
        }
        @case ('clock') {
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7.5V12l3 2" />
        }
        @case ('clinic') {
          <rect x="4" y="4" width="16" height="16" rx="3" />
          <path d="M12 8v8M8 12h8" />
        }
        @case ('stethoscope') {
          <path d="M5 4v5a4 4 0 0 0 8 0V4" />
          <path d="M9 13v2a5 5 0 0 0 10 0v-2" />
          <circle cx="19" cy="11" r="2" />
          <path d="M4 4h2M12 4h2" />
        }
        @case ('syringe') {
          <path d="m18 2 4 4" />
          <path d="m17 7 3-3" />
          <path d="M19 9 8.7 19.3c-1 1-2.5 1-3.4 0l-.6-.6c-1-1-1-2.5 0-3.4L15 5" />
          <path d="m9 11 4 4M5 19l-3 3M14 4l6 6" />
        }
        @case ('pill') {
          <path d="m10.5 20.5 10-10a4.95 4.95 0 1 0-7-7l-10 10a4.95 4.95 0 1 0 7 7Z" />
          <path d="m8.5 8.5 7 7" />
        }
        @case ('bell') {
          <path d="M6 10a6 6 0 0 1 12 0c0 4 1.5 6 2 6.5H4c.5-.5 2-2.5 2-6.5Z" />
          <path d="M10 19a2 2 0 0 0 4 0" />
        }
        @case ('chat') {
          <path d="M21 11.5a8.5 8.5 0 0 1-12.5 7.5L3 20.5l1.5-5A8.5 8.5 0 1 1 21 11.5Z" />
        }
        @case ('receipt') {
          <path d="M5 3v18l2.5-1.5L10 21l2-1.5L14 21l2.5-1.5L19 21V3H5Z" />
          <path d="M8.5 8h7M8.5 12h7M8.5 16h4" />
        }
        @case ('package') {
          <path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z" />
          <path d="m12 12 8-4.5M12 12v9M12 12 4 7.5" />
        }
        @case ('bone') {
          <path d="M17 10c.7-.7 1.7-.9 2.5-.5a2.5 2.5 0 0 1-1 4.5 2.5 2.5 0 0 1-4.5 1c-.4-.8-.2-1.8.5-2.5l-5-5c-.7.7-1.7.9-2.5.5a2.5 2.5 0 0 1 1-4.5 2.5 2.5 0 0 1 4.5-1c.4.8.2 1.8-.5 2.5l5 5Z" />
        }
        @case ('toy') {
          <circle cx="12" cy="12" r="8" />
          <path d="M8.5 5.5c2 2.5 2 10.5 0 13M15.5 5.5c-2 2.5-2 10.5 0 13" />
        }
        @case ('collar') {
          <ellipse cx="12" cy="11" rx="8" ry="4.5" />
          <circle cx="12" cy="18" r="2.5" />
          <path d="M12 15.5V15" />
        }
        @case ('sparkle') {
          <path d="m12 3 2 6 6 2-6 2-2 6-2-6-6-2 6-2 2-6Z" />
        }
        @case ('pin') {
          <path d="M12 21s7-5.7 7-11a7 7 0 1 0-14 0c0 5.3 7 11 7 11Z" />
          <circle cx="12" cy="10" r="2.5" />
        }
        @case ('phone') {
          <path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2Z" />
        }
        @case ('mail') {
          <rect x="3" y="5" width="18" height="14" rx="2.5" />
          <path d="m4 7 8 6 8-6" />
        }
        @case ('note') {
          <path d="M6 3h9l4 4v14H6V3Z" />
          <path d="M15 3v4h4M9 11h6M9 15h6" />
        }
        @case ('check') {
          <path d="m5 12.5 4.5 4.5L19 7.5" />
        }
        @case ('alert') {
          <path d="M10.3 4.3 2.5 18a2 2 0 0 0 1.7 3h15.6a2 2 0 0 0 1.7-3L13.7 4.3a2 2 0 0 0-3.4 0Z" />
          <path d="M12 9.5v4.5M12 17h.01" />
        }
        @case ('star') {
          <path
            d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3 6.4 20.2l1.1-6.2L3 9.6l6.2-.9L12 3Z"
            [attr.fill]="filled() ? 'currentColor' : 'none'"
          />
        }
        @case ('user') {
          <circle cx="12" cy="8" r="4" />
          <path d="M4.5 20a7.5 7.5 0 0 1 15 0" />
        }
        @case ('users') {
          <circle cx="9" cy="8.5" r="3.5" />
          <path d="M2.5 19.5a6.5 6.5 0 0 1 13 0" />
          <circle cx="17" cy="9.5" r="2.5" />
          <path d="M17 14.5a5 5 0 0 1 4.5 5" />
        }
        @case ('close') {
          <path d="M6 6l12 12M18 6 6 18" />
        }
        @case ('flag') {
          <path d="M5 4v17M5 5h12l-2 4 2 4H5" />
        }
        @case ('plus') {
          <path d="M12 5v14M5 12h14" />
        }
        @case ('arrow-right') {
          <path d="M5 12h14m-6-6 6 6-6 6" />
        }
        @case ('arrow-left') {
          <path d="M19 12H5m6-6-6 6 6 6" />
        }
        @case ('menu') {
          <path d="M4 7h16M4 12h16M4 17h16" />
        }
        @case ('female') {
          <circle cx="12" cy="9" r="5" />
          <path d="M12 14v7M9 18h6" />
        }
        @case ('male') {
          <circle cx="10" cy="14" r="5" />
          <path d="m14 10 6-6M15 4h5v5" />
        }
        @case ('building') {
          <rect x="4" y="3" width="16" height="18" rx="2" />
          <path d="M9 8h2M13 8h2M9 12h2M13 12h2M10 21v-4h4v4" />
        }
      }
    </svg>
  `,
})
export class AppIcon {
  name = input.required<IconName>();
  size = input<number>(18);
  strokeWidth = input<number>(1.85);
  filled = input<boolean>(false);
}
