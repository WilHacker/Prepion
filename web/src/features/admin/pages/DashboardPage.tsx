import { useQuery } from '@tanstack/react-query';
import { Estado } from '../../../shared/components/Estado';
import {
  obtenerResumen,
  recalibrarConocimiento,
  recolectarExamenes,
  type Recalibracion,
  type Recoleccion,
  type Resumen,
} from '../api/adminApi';
import { AccionAdmin } from '../components/AccionAdmin';

function cifras(r: Resumen): [string, string | number][] {
  return [
    ['Usuarios', r.usuarios],
    ['Respuestas registradas', r.respuestas],
    ['Preguntas publicadas', r.preguntasPublicadas],
    ['Exámenes descargados', r.examenesDescargados],
    ['Versión del banco', r.bancoVersion ?? 'Sin publicar'],
    [
      'Modelo de conocimiento',
      r.paqueteVersion === null ? 'Sin calibrar' : `v${r.paqueteVersion} · ${r.paqueteOrigen}`,
    ],
  ];
}

const resumirRecoleccion = (r: Recoleccion) =>
  `Encontrados: ${r.encontrados} · descargados: ${r.descargados.length} · ` +
  `pendientes: ${r.pendientes} · con error: ${r.errores.length}`;

const resumirRecalibracion = (r: Recalibracion) =>
  `Modelo v${r.version} con datos ${r.origen === 'real' ? 'reales' : 'simulados'}: ` +
  `${r.usuarios} usuarios, ${r.preguntas} preguntas y ${r.temas} temas.`;

export function DashboardPage() {
  const resumen = useQuery({ queryKey: ['resumen'], queryFn: obtenerResumen });

  return (
    <>
      <h1 className="text-2xl font-bold">Resumen del sistema</h1>
      <Estado consulta={resumen} cargando="Cargando el resumen…" />
      {resumen.data && (
        <dl className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {cifras(resumen.data).map(([etiqueta, valor]) => (
            <div key={etiqueta} className="rounded-xl border border-white/10 bg-surface p-5">
              <dt className="text-sm text-muted">{etiqueta}</dt>
              <dd className="mt-1 text-2xl font-bold text-glow">{valor}</dd>
            </div>
          ))}
        </dl>
      )}

      <h2 className="mt-12 text-xl font-bold">Tareas</h2>
      <div className="mt-5 grid gap-4 md:grid-cols-2">
        <AccionAdmin
          titulo="Recolectar exámenes"
          descripcion="Consulta el portal de la FCyT y descarga hasta 10 exámenes nuevos. Puede tardar un par de minutos."
          boton="Recolectar ahora"
          confirmacion="Se consultará el portal de la FCyT y se descargarán hasta 10 exámenes. ¿Continuar?"
          ejecutar={recolectarExamenes}
          resumir={resumirRecoleccion}
        />
        <AccionAdmin
          titulo="Recalibrar conocimiento"
          descripcion="Recalcula la dificultad y el dominio por tema y publica una versión nueva del modelo para la app."
          boton="Recalibrar modelo"
          confirmacion="Se publicará una versión nueva del modelo y las apps la descargarán. ¿Continuar?"
          ejecutar={recalibrarConocimiento}
          resumir={resumirRecalibracion}
        />
      </div>
    </>
  );
}
