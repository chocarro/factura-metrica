import { clientesDe, empleadosDe, esTitular, puedeGestionar, titularDe } from '@/services/equipo';
import { baseDeLineas, errorDeLinea, importeLinea } from '@/services/lineas';
import { anadirTelefono, quitarTelefono } from '@/services/telefonos';
import type { Usuario } from '@/types/usuario';

const usuario = (cambios: Partial<Usuario>) =>
  ({ id: 'u', rol: 'cliente', asesoriaId: 'as-1', ...cambios }) as Usuario;

const gestor = usuario({ id: 'g', rol: 'admin' });
const carlos = usuario({ id: 'c' });
const eva = usuario({ id: 'e', empleadorId: 'c' });
const ajeno = usuario({ id: 'x', asesoriaId: 'as-2' });
const todos = [gestor, carlos, eva, ajeno];

describe('Líneas de una factura (RF-15)', () => {
  const boli = { descripcion: 'Bolígrafo', cantidad: 2, precioUnitario: 1.5 };
  const goma = { descripcion: 'Goma', cantidad: 1, precioUnitario: 0.35 };

  it('suma el importe de cada concepto sin errores de redondeo', () => {
    expect(importeLinea(boli)).toBe(3);
    expect(baseDeLineas([boli, goma])).toBe(3.35);
  });

  it.each([
    [{ ...boli, descripcion: ' ' }],
    [{ ...boli, cantidad: 0 }],
    [{ ...boli, precioUnitario: -1 }],
    [{ ...boli, precioUnitario: Number.NaN }],
  ])('rechaza una línea incompleta', (linea) => {
    expect(errorDeLinea(linea)).not.toBeNull();
  });

  it('acepta una línea correcta', () => {
    expect(errorDeLinea(boli)).toBeNull();
  });
});

describe('Empleados de un autónomo (RF-16)', () => {
  it('los gastos de un empleado son del autónomo que lo tiene a su cargo', () => {
    expect(titularDe(eva)).toBe('c');
    expect(titularDe(carlos)).toBe('c');
    expect(esTitular(carlos)).toBe(true);
    expect(esTitular(eva)).toBe(false);
  });

  it('los empleados no cuentan como clientes de la asesoría', () => {
    expect(clientesDe(todos, 'as-1').map((u) => u.id)).toEqual(['c']);
    expect(empleadosDe(todos, 'c').map((u) => u.id)).toEqual(['e']);
  });

  it.each([
    [gestor, carlos, true],
    [gestor, eva, true],
    [carlos, eva, true],
    [eva, carlos, false],
    [carlos, ajeno, false],
    [gestor, ajeno, false],
  ])('%#: controla quién puede gestionar a quién', (actor, objetivo, esperado) => {
    expect(puedeGestionar(actor, objetivo)).toBe(esperado);
  });
});

describe('Teléfonos de la asesoría (RF-16)', () => {
  it('admite varios y no repite ninguno', () => {
    const lista = anadirTelefono(['924 000 111'], '600000001');
    expect(lista).toEqual(['924 000 111', '600000001']);
    expect(anadirTelefono(lista as string[], '924000111')).toBeNull();
    expect(anadirTelefono(lista as string[], 'abc')).toBeNull();
    expect(quitarTelefono(lista as string[], '924 000 111')).toEqual(['600000001']);
  });
});
