/** Convierte un Date a formato aceptado por datetime-local (local, sin zona):
 * YYYY-MM-DDTHH:mm. El backend lo parsea como datetime naive. */
export function toISOlokal(d: Date): string {
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}
