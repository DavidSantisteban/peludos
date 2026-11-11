/** Extrae el mensaje 'detail' del backend si existe; si no, el genérico. */
export function mensajeDeError(err: unknown, generico: string): string {
  if (err && typeof err === 'object' && 'error' in err) {
    const e = (err as { error?: { detail?: unknown } }).error;
    if (typeof e?.detail === 'string') return e.detail;
    if (Array.isArray(e?.detail)) {
      const primero = e.detail[0] as { msg?: string };
      if (primero?.msg) return primero.msg;
    }
  }
  return generico;
}
