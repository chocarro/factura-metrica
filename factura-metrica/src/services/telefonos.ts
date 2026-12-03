const sinEspacios = (numero: string) => numero.replace(/\s/g, '');

/** Devuelve la lista con el número nuevo, o `null` si no es válido o ya estaba. */
export function anadirTelefono(lista: string[], numero: string) {
  const limpio = numero.trim();
  if (!/^\+?\d{9,15}$/.test(sinEspacios(limpio))) return null;
  if (lista.some((t) => sinEspacios(t) === sinEspacios(limpio))) return null;
  return [...lista, limpio];
}

export function quitarTelefono(lista: string[], numero: string) {
  return lista.filter((t) => t !== numero);
}
