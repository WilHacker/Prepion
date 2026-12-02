import { useRef, useState } from 'react';
import { mensajeDeError } from '../../../shared/api/mensajeDeError';
import { subirImagen, urlImagenPregunta } from '../api/adminApi';
import { problemaDeImagen, TIPOS_IMAGEN } from '../logica/curacion';

interface Props {
  archivo: string;
  codigo: string;
  /** Imagen del borrador: nombre subido, `null` si se quitó, `undefined` si no se tocó. */
  imagen: string | null | undefined;
  alCambiar: (imagen: string | null) => void;
}

export function SelectorImagen({ archivo, codigo, imagen, alCambiar }: Props) {
  const entrada = useRef<HTMLInputElement>(null);
  const [subiendo, setSubiendo] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function elegir(archivoImagen: File | undefined) {
    if (!archivoImagen) return;
    const problema = problemaDeImagen(archivoImagen);
    if (problema) return setError(problema);
    setError(null);
    setSubiendo(true);
    try {
      alCambiar(await subirImagen(archivo, codigo, archivoImagen));
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setSubiendo(false);
      if (entrada.current) entrada.current.value = '';
    }
  }

  return (
    <div className="mt-3 rounded-lg border border-white/10 p-3 text-sm">
      <p className={imagen ? 'font-semibold text-sky' : 'text-muted'}>
        {imagen ? 'Imagen adjunta' : imagen === null ? 'Se quitará la imagen publicada' : 'Sin imagen nueva'}
      </p>
      {imagen && (
        <img
          src={urlImagenPregunta(imagen)}
          alt={`Vista previa de la imagen de ${codigo}`}
          className="mt-2 max-h-48 rounded-lg bg-white object-contain"
        />
      )}
      <input
        ref={entrada}
        type="file"
        accept={TIPOS_IMAGEN.join(',')}
        aria-label={`${codigo}: elegir imagen`}
        disabled={subiendo}
        onChange={(e) => void elegir(e.target.files?.[0])}
        className="mt-2 block w-full text-muted"
      />
      {subiendo && <p className="mt-1 text-muted">Subiendo…</p>}
      {error && (
        <p role="alert" className="mt-1 text-gold">
          {error}
        </p>
      )}
      {imagen && (
        <button type="button" onClick={() => alCambiar(null)} className="mt-2 text-muted underline">
          Quitar imagen
        </button>
      )}
    </div>
  );
}
