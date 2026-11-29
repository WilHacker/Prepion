import { Link } from 'react-router-dom';
import type { ExamenCatalogo } from '../api/adminApi';

const ETIQUETAS: Record<string, string> = {
  curable: 'Curable',
  revisar: 'Revisar',
  no_curable: 'No curable',
};

interface Props {
  examen: ExamenCatalogo;
  marcado: boolean;
  deshabilitado: boolean;
  alMarcar: () => void;
}

export function FilaExamen({ examen, marcado, deshabilitado, alMarcar }: Props) {
  const descargado = examen.estado === 'descargado';
  const detalle = descargado
    ? `${examen.preguntas} preguntas · ${examen.paginas} págs. · ${examen.motivo}`
    : examen.estado === 'con_error'
      ? `Error: ${examen.motivo}`
      : 'Pendiente de descarga';

  return (
    <li className="flex items-start gap-3 rounded-xl border border-white/10 bg-surface p-4">
      <input
        type="checkbox"
        aria-label={`Seleccionar ${examen.archivo}`}
        checked={!descargado && marcado}
        disabled={descargado || deshabilitado}
        onChange={alMarcar}
        className="mt-1 size-4 accent-[#F86624] disabled:opacity-30"
      />
      <div className="min-w-0 grow">
        <p className="font-semibold break-words">{examen.titulo}</p>
        <p className="text-xs break-all text-muted">{examen.archivo}</p>
        <p className={`mt-1 text-sm ${examen.estado === 'con_error' ? 'text-gold' : 'text-muted'}`}>
          {detalle}
        </p>
      </div>
      {descargado && (
        <div className="flex shrink-0 flex-col items-end gap-2">
          <span className="text-xs font-semibold text-gold">{ETIQUETAS[examen.veredicto]}</span>
          <Link
            to={`/admin/examenes/${encodeURIComponent(examen.archivo)}`}
            className="text-sm font-semibold text-sky hover:text-glow"
          >
            Curar
          </Link>
        </div>
      )}
    </li>
  );
}
