import type { LineaFactura } from '@/types/gasto';

const redondearCentimos = (valor: number) => Math.round((valor + Number.EPSILON) * 100) / 100;

export function importeLinea({ cantidad, precioUnitario }: LineaFactura) {
  return redondearCentimos(cantidad * precioUnitario);
}

export function baseDeLineas(lineas: LineaFactura[]) {
  return redondearCentimos(lineas.reduce((suma, linea) => suma + importeLinea(linea), 0));
}

export function errorDeLinea({ descripcion, cantidad, precioUnitario }: LineaFactura) {
  if (!descripcion.trim()) return 'Indica el concepto.';
  if (!(cantidad > 0)) return 'La cantidad debe ser mayor que cero.';
  if (!(precioUnitario >= 0)) return 'El precio no es válido.';
  return null;
}
