export type TipoIlustracion = 'descarga' | 'calendario' | 'sin-conexion' | 'escudo';

const TRAZOS: Record<TipoIlustracion, string[]> = {
  // celular con una flecha hacia abajo
  descarga: [
    'M8 3h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z',
    'M12 8v6m0 0-2.5-2.5M12 14l2.5-2.5',
  ],
  calendario: ['M5 6h14a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1Z', 'M4 10h16M8 4v4M16 4v4'],
  // wifi tachado
  'sin-conexion': ['M3 3l18 18', 'M5 12.5a10 10 0 0 1 4-2.4M19 12.5a10 10 0 0 0-3.2-2.1M8.5 16a5 5 0 0 1 7 0', 'M12 19.5h.01'],
  escudo: ['M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6l7-3Z', 'M9 12l2 2 4-4'],
};

/** Dibujo sencillo y decorativo: el texto de al lado dice lo mismo, por eso se oculta a los lectores. */
export function Ilustracion({ tipo, color }: { tipo: TipoIlustracion; color: string }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      className="size-14 shrink-0 rounded-2xl bg-canvas p-3"
      fill="none"
      stroke={color}
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {TRAZOS[tipo].map((d) => (
        <path key={d} d={d} />
      ))}
    </svg>
  );
}
