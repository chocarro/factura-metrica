import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Boton } from '@/components/boton';
import { CampoTexto } from '@/components/campo-texto';
import { Tarjeta } from '@/components/tarjeta';
import { ThemedText } from '@/components/themed-text';
import { Spacing } from '@/constants/theme';
import { useSesion, useUsuario } from '@/context/sesion-context';
import { empleadosDe } from '@/services/equipo';

/** Personas a cargo del autónomo: suben gastos a su nombre con su propio acceso (RF-16). */
export function Empleados() {
  const titular = useUsuario();
  const { usuarios, crearEmpleado, eliminarUsuario } = useSesion();
  const [nombre, setNombre] = useState('');
  const [email, setEmail] = useState('');
  const [contrasena, setContrasena] = useState('');
  const [puesto, setPuesto] = useState('');
  const [error, setError] = useState<string | null>(null);

  async function anadir() {
    const fallo = await crearEmpleado({ nombre, email, contrasena, puesto });
    setError(fallo);
    if (fallo) return;
    setNombre('');
    setEmail('');
    setContrasena('');
    setPuesto('');
  }

  return (
    <Tarjeta>
      <ThemedText type="smallBold">Mis empleados</ThemedText>
      {empleadosDe(usuarios, titular.id).map((empleado) => (
        <View key={empleado.id} style={styles.fila}>
          <View style={styles.flex}>
            <ThemedText type="smallBold">{empleado.nombre}</ThemedText>
            <ThemedText type="small" themeColor="textSecondary">
              {[empleado.puesto, empleado.email].filter(Boolean).join(' · ')}
            </ThemedText>
          </View>
          <ThemedText
            type="small"
            themeColor="textSecondary"
            accessibilityRole="button"
            onPress={() => eliminarUsuario(empleado.id)}>
            Quitar
          </ThemedText>
        </View>
      ))}
      <CampoTexto etiqueta="Nombre" value={nombre} onChangeText={setNombre} />
      <CampoTexto
        etiqueta="Correo"
        value={email}
        onChangeText={setEmail}
        autoCapitalize="none"
        keyboardType="email-address"
      />
      <CampoTexto etiqueta="Contraseña" value={contrasena} onChangeText={setContrasena} secureTextEntry />
      <CampoTexto etiqueta="Puesto (opcional)" value={puesto} onChangeText={setPuesto} />
      <Boton titulo="Añadir empleado" variante="secundario" onPress={anadir} />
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
});
