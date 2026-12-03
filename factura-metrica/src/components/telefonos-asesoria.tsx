import AsyncStorage from '@react-native-async-storage/async-storage';
import { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Boton } from '@/components/boton';
import { CampoTexto } from '@/components/campo-texto';
import { Tarjeta } from '@/components/tarjeta';
import { ThemedText } from '@/components/themed-text';
import { Spacing } from '@/constants/theme';
import { anadirTelefono, quitarTelefono } from '@/services/telefonos';
import type { Asesoria } from '@/types/usuario';

const clave = (asesoriaId: string) => `@facturametrica/v2/telefonos/${asesoriaId}`;

export const olvidarTelefonos = (asesoriaId: string) => AsyncStorage.removeItem(clave(asesoriaId));

/** Teléfonos de la asesoría: puede tener varios y solo el gestor los cambia (RF-16). */
export function TelefonosAsesoria({ asesoria, editable }: { asesoria: Asesoria; editable?: boolean }) {
  const [telefonos, setTelefonos] = useState<string[]>([asesoria.telefono]);
  const [nuevo, setNuevo] = useState('');
  const [error, setError] = useState(false);

  useEffect(() => {
    AsyncStorage.getItem(clave(asesoria.id))
      .then((guardados) => guardados && setTelefonos(JSON.parse(guardados)))
      .catch(() => {});
  }, [asesoria.id]);

  function guardar(lista: string[]) {
    setTelefonos(lista);
    AsyncStorage.setItem(clave(asesoria.id), JSON.stringify(lista)).catch(() => {});
  }

  function anadir() {
    const lista = anadirTelefono(telefonos, nuevo);
    setError(!lista);
    if (!lista) return;
    guardar(lista);
    setNuevo('');
  }

  return (
    <Tarjeta>
      <ThemedText type="smallBold">Teléfonos de la asesoría</ThemedText>
      {telefonos.map((telefono) => (
        <View key={telefono} style={styles.fila}>
          <ThemedText type="small" style={styles.flex}>
            {telefono}
          </ThemedText>
          {editable && (
            <ThemedText
              type="small"
              themeColor="textSecondary"
              accessibilityRole="button"
              onPress={() => guardar(quitarTelefono(telefonos, telefono))}>
              Quitar
            </ThemedText>
          )}
        </View>
      ))}
      {editable && (
        <>
          <CampoTexto
            etiqueta="Nuevo teléfono"
            value={nuevo}
            onChangeText={setNuevo}
            keyboardType="phone-pad"
            placeholder="600 000 000"
            error={error && 'Número no válido o ya añadido.'}
          />
          <Boton titulo="Añadir teléfono" variante="secundario" onPress={anadir} />
        </>
      )}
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
  },
});
