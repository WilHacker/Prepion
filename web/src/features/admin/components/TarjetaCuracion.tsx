import { SelectorImagen } from './SelectorImagen';
import { LETRAS, problemaDe, type Borrador, type PreguntaExtraida } from '../logica/curacion';

const CAMPO =
  'w-full rounded-lg border border-white/10 bg-canvas px-3 py-2 text-sm text-ink focus:border-sky';

interface Props {
  archivo: string;
  pregunta: PreguntaExtraida;
  borrador: Borrador;
  listaTemas: string;
  explicacionSugerida: string;
  alCambiar: (cambios: Partial<Borrador>) => void;
}

export function TarjetaCuracion(props: Props) {
  const { archivo, pregunta, borrador, listaTemas, explicacionSugerida, alCambiar } = props;
  const { codigo } = pregunta;
  const problema = borrador.respuesta ? problemaDe(borrador) : null;

  return (
    <fieldset className="rounded-xl border border-white/10 bg-surface p-4">
      <legend className="px-2 text-sm font-bold">
        {codigo} · {pregunta.materia}
      </legend>
      {pregunta.requiereImagen && (
        <p className="mb-3 text-sm text-gold">
          Usa fórmula o figura: revisa el PDF y sube el recorte de la pregunta.
        </p>
      )}
      <SelectorImagen
        archivo={archivo}
        codigo={codigo}
        imagen={borrador.imagen}
        alCambiar={(imagen) => alCambiar({ imagen })}
      />
      <label className="mt-3 block text-sm text-muted">
        Enunciado
        <textarea
          value={borrador.enunciado}
          onChange={(e) => alCambiar({ enunciado: e.target.value })}
          rows={3}
          maxLength={4000}
          className={`${CAMPO} mt-1`}
        />
      </label>

      <p className="mt-3 text-sm text-muted">Opciones (marca la correcta)</p>
      {LETRAS.map((letra, i) => (
        <div key={letra} className="mt-2 flex items-center gap-2">
          <label className="flex items-center gap-1.5 text-sm font-semibold">
            <input
              type="radio"
              name={`respuesta-${codigo}`}
              aria-label={`${codigo}: la respuesta es ${letra}`}
              checked={borrador.respuesta === letra}
              onChange={() => alCambiar({ respuesta: letra })}
              className="size-4 accent-[#F86624]"
            />
            {letra}
          </label>
          <input
            aria-label={`${codigo}: texto de la opción ${letra}`}
            value={borrador.opciones[i]}
            onChange={(e) =>
              alCambiar({
                opciones: borrador.opciones.map((o, j) => (j === i ? e.target.value : o)),
              })
            }
            maxLength={500}
            className={CAMPO}
          />
        </div>
      ))}

      <label className="mt-3 block text-sm text-muted">
        Tema
        <input
          value={borrador.tema}
          onChange={(e) => alCambiar({ tema: e.target.value })}
          list={listaTemas}
          placeholder={pregunta.materia}
          maxLength={120}
          className={`${CAMPO} mt-1`}
        />
      </label>
      <label className="mt-3 block text-sm text-muted">
        Explicación
        <textarea
          value={borrador.explicacion}
          onChange={(e) => alCambiar({ explicacion: e.target.value })}
          placeholder={explicacionSugerida}
          rows={2}
          maxLength={500}
          className={`${CAMPO} mt-1`}
        />
      </label>

      {borrador.respuesta && (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-sm">
          <span className={problema ? 'text-gold' : 'text-sky'}>
            {problema ?? 'Lista para publicar'}
          </span>
          <button
            type="button"
            onClick={() => alCambiar({ respuesta: '' })}
            className="text-muted underline"
          >
            Quitar de la publicación
          </button>
        </div>
      )}
    </fieldset>
  );
}
