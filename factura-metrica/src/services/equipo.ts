import type { Usuario } from '@/types/usuario';

/** El autónomo al que pertenecen los gastos que registra este usuario. */
export const titularDe = (usuario: Usuario) => usuario.empleadorId ?? usuario.id;

export const esTitular = (usuario: Usuario) => usuario.rol === 'cliente' && !usuario.empleadorId;

export function clientesDe(usuarios: Usuario[], asesoriaId: string) {
  return usuarios.filter((u) => esTitular(u) && u.asesoriaId === asesoriaId);
}

export function empleadosDe(usuarios: Usuario[], titularId: string) {
  return usuarios.filter((u) => u.empleadorId === titularId);
}

/** El gestor lleva a los clientes de su asesoría y cada autónomo a sus empleados (RNF-06). */
export function puedeGestionar(actor: Usuario, objetivo: Usuario) {
  if (actor.id === objetivo.id) return true;
  if (objetivo.empleadorId === actor.id) return true;
  return actor.rol === 'admin' && objetivo.rol === 'cliente' && objetivo.asesoriaId === actor.asesoriaId;
}
