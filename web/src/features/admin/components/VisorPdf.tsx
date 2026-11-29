import { useQuery } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { Estado } from '../../../shared/components/Estado';
import { obtenerPdf } from '../api/adminApi';

export function VisorPdf({ archivo }: { archivo: string }) {
  const pdf = useQuery({
    queryKey: ['pdf', archivo],
    queryFn: () => obtenerPdf(archivo),
    staleTime: Infinity,
    gcTime: 0,
  });
  const [url, setUrl] = useState<string>();

  useEffect(() => {
    if (!pdf.data) return;
    const nueva = URL.createObjectURL(pdf.data);
    setUrl(nueva);
    return () => URL.revokeObjectURL(nueva);
  }, [pdf.data]);

  return (
    <section
      aria-label="PDF original"
      className="flex h-[70vh] flex-col lg:sticky lg:top-4 lg:h-[calc(100vh-2rem)]"
    >
      <Estado consulta={pdf} cargando="Cargando el PDF…" />
      {url && (
        <>
          <a href={url} target="_blank" rel="noreferrer" className="mb-2 text-sm font-semibold text-sky">
            Abrir el PDF en otra pestaña
          </a>
          <iframe
            src={url}
            title={`PDF original ${archivo}`}
            className="w-full grow rounded-xl border border-white/10"
          />
        </>
      )}
    </section>
  );
}
