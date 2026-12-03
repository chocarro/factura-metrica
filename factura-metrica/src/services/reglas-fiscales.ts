import {
  CATEGORIAS,
  LIMITE_FACTURA_SIMPLIFICADA,
  LIMITE_MANUTENCION_DIA,
} from '@/constants/fiscal';
import type { DatosExtraidos, Semaforo } from '@/types/gasto';
import { esFestivoNacional, esFinDeSemana } from '@/utils/festivos';
import { esNifValido } from '@/utils/nif';

/**
 * Motor de reglas fiscales preventivas (RF-05).
 *
 * Implementa el algoritmo de evaluación del Diagrama de Flujo de Control de la memoria.
 * Es la versión local de las reglas que en producción ejecutará el backend FastAPI.
 */

export interface ResultadoEvaluacion {
  semaforo: Semaforo;
  motivoRiesgo?: string;
  preguntaAsesor?: string;
  cuentaPgc: string;
}

/** Patrón Strategy: cada regla decide sola si el gasto tiene un problema. */
export interface ReglaFiscal {
  evaluar(datos: DatosExtraidos, categoria: Categoria): ResultadoEvaluacion | null;
}

type Categoria = (typeof CATEGORIAS)[DatosExtraidos['categoria']];

/** Lectura incompleta: revisión manual del comprobante. */
const errorLectura: ReglaFiscal = {
  evaluar(datos, categoria) {
    if (!datos.nifEmisor || !esNifValido(datos.nifEmisor) || !(datos.total > 0)) {
      return {
        semaforo: 'amarillo',
        cuentaPgc: categoria.cuentaPgc,
        motivoRiesgo:
          'Error de lectura: no se ha podido leer un NIF válido del emisor o el importe del comprobante.',
        preguntaAsesor:
          'No encuentro el NIF del establecimiento. Corrige los datos si puedes y cuéntanos para qué actividad profesional fue este gasto.',
      };
    }
    return null;
  },
};

/** Gasto manifiestamente no afecto: es concluyente. */
const noAfecto: ReglaFiscal = {
  evaluar(datos, categoria) {
    if (categoria.noAfecto) {
      return {
        semaforo: 'rojo',
        cuentaPgc: categoria.cuentaPgc,
        motivoRiesgo:
          datos.categoria === 'multas'
            ? 'Las multas y sanciones no son gasto deducible (art. 15 LIS, aplicable por el art. 28 LIRPF).'
            : 'Los gastos de consumo personal no están afectos a la actividad y no son deducibles.',
      };
    }
    return null;
  },
};

/** Sábado, domingo o festivo nacional. */
const finDeSemana: ReglaFiscal = {
  evaluar(datos, categoria) {
    const fecha = new Date(datos.fechaEmision);
    if (esFinDeSemana(fecha) || esFestivoNacional(fecha)) {
      const cuando = esFinDeSemana(fecha) ? 'en fin de semana' : 'en un día festivo';
      return {
        semaforo: 'amarillo',
        cuentaPgc: categoria.cuentaPgc,
        motivoRiesgo: `Riesgo de fin de semana: gasto realizado ${cuando}. La AEAT suele cuestionarlo si no se acredita la relación con la actividad.`,
        preguntaAsesor: `Hola, detectamos este gasto ${cuando}. Para que Hacienda te lo acepte, ¿con qué cliente fue? Introduce su nombre/NIF o descríbenos brevemente el motivo profesional.`,
      };
    }
    return null;
  },
};

/** Manutención por encima del límite diario. */
const manutencion: ReglaFiscal = {
  evaluar(datos, categoria) {
    if (categoria.manutencion && datos.total > LIMITE_MANUTENCION_DIA) {
      return {
        semaforo: 'amarillo',
        cuentaPgc: categoria.cuentaPgc,
        motivoRiesgo: `Exceso de manutención: supera el límite de ${LIMITE_MANUTENCION_DIA} €/día sin pernocta.`,
        preguntaAsesor:
          'Esta comida supera el límite diario de manutención. ¿Fue una reunión con un cliente o proveedor? Indícanos con quién y el motivo.',
      };
    }
    return null;
  },
};

/** Factura simplificada de más de 400 € sin datos del receptor. */
const nifReceptor: ReglaFiscal = {
  evaluar(datos, categoria) {
    if (!datos.nifReceptor && datos.total > LIMITE_FACTURA_SIMPLIFICADA) {
      return {
        semaforo: 'amarillo',
        cuentaPgc: categoria.cuentaPgc,
        motivoRiesgo: `Falta NIF del receptor: un ticket de más de ${LIMITE_FACTURA_SIMPLIFICADA} € necesita factura completa con tus datos.`,
        preguntaAsesor:
          'Este importe necesita una factura completa con tu NIF. Pídela al proveedor y, mientras tanto, cuéntanos el motivo profesional de la compra.',
      };
    }
    return null;
  },
};

/** El orden es la prioridad: gana la primera regla que avisa. */
export const REGLAS: readonly ReglaFiscal[] = [
  errorLectura,
  noAfecto,
  finDeSemana,
  manutencion,
  nifReceptor,
];

export function evaluarGasto(datos: DatosExtraidos): ResultadoEvaluacion {
  const categoria = CATEGORIAS[datos.categoria];
  for (const regla of REGLAS) {
    const resultado = regla.evaluar(datos, categoria);
    if (resultado) return resultado;
  }
  return { semaforo: 'verde', cuentaPgc: categoria.cuentaPgc };
}
