/** Convierte un Date a formato aceptado por datetime-local (local, sin zona):
 * YYYY-MM-DDTHH:mm. */
export function toISOlokal(d: Date): string {
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

/** Convierte el valor de un input datetime-local (hora local) a ISO-8601 UTC
 * para enviarlo al backend sin ambiguedad de zona horaria. */
export function toUtcIso(localValue: string): string {
  return new Date(localValue).toISOString();
}

/** Formatea un ISO (UTC o local) como "YYYY-MM-DD HH:mm" en la zona local. */
export function formatearFechaLocal(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso.slice(0, 16).replace('T', ' ');
  return toISOlokal(d).replace('T', ' ');
}

/** Formatea un ISO (UTC o local) como "HH:mm" en la zona local. */
export function formatearHoraLocal(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso.slice(11, 16);
  return toISOlokal(d).slice(11, 16);
}
