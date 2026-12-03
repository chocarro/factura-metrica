import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Boton } from '@/components/boton';
import { CampoTexto } from '@/components/campo-texto';
import { Tarjeta } from '@/components/tarjeta';
import { ThemedText } from '@/components/themed-text';
import { Spacing } from '@/constants/theme';
import { errorDeLinea, importeLinea } from '@/services/lineas';
import type { LineaFactura } from '@/types/gasto';
import { formatearImporte } from '@/utils/formato';

interface LineasFacturaProps {
  lineas: LineaFactura[];
  onCambio: (lineas: LineaFactura[]) => void;
}

const leerNumero = (texto: string) => (texto.trim() ? Number(texto.replace(',', '.')) : Number.NaN);

/** Detalle de la factura: cada concepto con su cantidad y precio (RF-15). */
export function LineasFactura({ lineas, onCambio }: LineasFacturaProps) {
  const [descripcion, setDescripcion] = useState('');
  const [cantidad, setCantidad] = useState('1');
  const [precio, setPrecio] = useState('');
  const [error, setError] = useState<string | null>(null);

  function anadir() {
    const linea = {
      descripcion: descripcion.trim(),
      cantidad: leerNumero(cantidad),
      precioUnitario: leerNumero(precio),
    };
    const fallo = errorDeLinea(linea);
    setError(fallo);
    if (fallo) return;
    onCambio([...lineas, linea]);
    setDescripcion('');
    setCantidad('1');
    setPrecio('');
  }

  return (
    <Tarjeta>
      <ThemedText type="smallBold">Líneas de la factura (opcional)</ThemedText>
      {lineas.map((linea, i) => (
        <View key={`${i}-${linea.descripcion}`} style={styles.fila}>
          <ThemedText type="small" style={styles.flex}>
            {linea.cantidad} × {linea.descripcion}
          </ThemedText>
          <ThemedText type="smallBold">{formatearImporte(importeLinea(linea))}</ThemedText>
          <ThemedText
            type="small"
            themeColor="textSecondary"
            accessibilityRole="button"
            onPress={() => onCambio(lineas.filter((_, j) => j !== i))}>
            Quitar
          </ThemedText>
        </View>
      ))}
      <CampoTexto etiqueta="Concepto" value={descripcion} onChangeText={setDescripcion} placeholder="Bolígrafo" />
      <View style={styles.campos}>
        <View style={styles.flex}>
          <CampoTexto etiqueta="Cantidad" value={cantidad} onChangeText={setCantidad} keyboardType="decimal-pad" />
        </View>
        <View style={styles.flex}>
          <CampoTexto
            etiqueta="Precio unitario (€)"
            value={precio}
            onChangeText={setPrecio}
            keyboardType="decimal-pad"
            placeholder="0,00"
          />
        </View>
      </View>
      <Boton titulo="Añadir línea" variante="secundario" onPress={anadir} />
      {error && <ThemedText type="small">{error}</ThemedText>}
    </Tarjeta>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
  },
  fila: {
    flexDirection: 'row',
    gap: Spacing.two,
    alignItems: 'center',
  },
  campos: {
    flexDirection: 'row',
    gap: Spacing.two,
  },
});
