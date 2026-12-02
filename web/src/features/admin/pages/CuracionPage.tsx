import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, useParams } from 'react-router-dom';
import { mensajeDeError } from '../../../shared/api/mensajeDeError';
import { Estado } from '../../../shared/components/Estado';
import { obtenerPreguntas, obtenerTemas, publicarPreguntas } from '../api/adminApi';
import { TarjetaCuracion } from '../components/TarjetaCuracion';
import { useBorradores } from '../components/useBorradores';
import { VisorPdf } from '../components/VisorPdf';
import { aEntrada, explicacionPorDefecto, problemaDe, type EntradaCurada } from '../logica/curacion';

const LISTA_TEMAS = 'temas-publicados';

export function CuracionPage() {
  const { archivo = '' } = useParams();
  return <Curacion key={archivo} archivo={archivo} />;
}

function Curacion({ archivo }: { archivo: string }) {
  const clienteConsultas = useQueryClient();
  const preguntas = useQuery({
    queryKey: ['preguntas', archivo],
    queryFn: () => obtenerPreguntas(archivo),
    staleTime: Infinity,
  });
  const temas = useQuery({ queryKey: ['temas'], queryFn: obtenerTemas });
  const { borradorDe, cambiar, descartar } = useBorradores(archivo);
  const publicar = useMutation({
    mutationFn: (entradas: EntradaCurada[]) => publicarPreguntas(archivo, entradas),
    onSuccess: (_, entradas) => {
      descartar(entradas.map((e) => e.codigo));
      void clienteConsultas.invalidateQueries({ queryKey: ['resumen'] });
      void clienteConsultas.invalidateQueries({ queryKey: ['temas'] });
    },
  });

  const marcadas = (preguntas.data ?? []).filter((p) => borradorDe(p).respuesta);
  const conImagen = marcadas.filter((p) => borradorDe(p).imagen);
  const conProblemas = marcadas.filter((p) => problemaDe(borradorDe(p)));
  const nombresDeTema = new Set((temas.data ?? []).flatMap((m) => m.temas.map((t) => t.nombre)));

  function enviar() {
    const aviso = `Preguntas a publicar: ${marcadas.length}. La app descargará una versión nueva del banco. ¿Confirmas que revisaste las respuestas?`;
    if (window.confirm(aviso)) {
      publicar.mutate(marcadas.map((p) => aEntrada(p, archivo, borradorDe(p))));
    }
  }

  return (
    <>
      <Link to="/admin/examenes" className="text-sm font-semibold text-sky">
        ← Volver al catálogo
      </Link>
      <h1 className="mt-2 text-xl font-bold break-all">Curar {archivo}</h1>

      <div className="mt-4 grid gap-6 lg:grid-cols-2">
        <VisorPdf archivo={archivo} />
        <section aria-label="Preguntas extraídas" className="space-y-4">
          <Estado consulta={preguntas} cargando="Extrayendo las preguntas del PDF…" />
          {preguntas.data?.length === 0 && (
            <p className="text-muted">El extractor no encontró preguntas en este PDF.</p>
          )}
          <datalist id={LISTA_TEMAS}>
            {[...nombresDeTema].map((nombre) => (
              <option key={nombre} value={nombre} />
            ))}
          </datalist>
          {preguntas.data?.map((p) => (
            <TarjetaCuracion
              key={p.codigo}
              archivo={archivo}
              pregunta={p}
              borrador={borradorDe(p)}
              listaTemas={LISTA_TEMAS}
              explicacionSugerida={explicacionPorDefecto(archivo)}
              alCambiar={(cambios) => cambiar(p, cambios)}
            />
          ))}

          <div className="sticky bottom-0 rounded-xl border border-white/10 bg-surface p-4">
            <button
              type="button"
              disabled={publicar.isPending || marcadas.length === 0 || conProblemas.length > 0}
              onClick={enviar}
              className="w-full rounded-xl bg-solar px-5 py-3 font-semibold text-canvas disabled:cursor-not-allowed disabled:opacity-50"
            >
              {publicar.isPending ? 'Publicando…' : `Publicar ${marcadas.length} ${marcadas.length === 1 ? 'pregunta' : 'preguntas'}`}
            </button>
            <p className="mt-2 text-sm text-muted">
              {conImagen.length} de {marcadas.length} con imagen adjunta
            </p>
            {conProblemas.length > 0 && (
              <p className="mt-2 text-sm text-gold">
                Corrige antes de publicar: {conProblemas.map((p) => p.codigo).join(', ')}
              </p>
            )}
            <p role="status" className="mt-2 text-sm text-sky empty:mt-0">
              {publicar.isSuccess &&
                `Banco v${publicar.data.version} publicado: ${publicar.data.agregadas} nuevas, ${publicar.data.totalBanco} en total.`}
            </p>
            {publicar.isError && (
              <p role="alert" className="mt-2 text-sm text-gold">
                {mensajeDeError(publicar.error)}
              </p>
            )}
          </div>
        </section>
      </div>
    </>
  );
}
