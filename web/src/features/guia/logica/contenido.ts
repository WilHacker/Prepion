export interface Paso {
  titulo: string;
  texto: string;
}

export interface Pregunta {
  pregunta: string;
  respuesta: string;
}

export const PASOS_INSTALACION: readonly Paso[] = [
  {
    titulo: 'Descarga el APK',
    texto:
      'Desde tu celular Android, toca el botón "Descargar APK" de esta página. El archivo pesa poco y se guarda en Descargas.',
  },
  {
    titulo: 'Permite la instalación',
    texto:
      'Ábrelo. Android te pedirá permiso para instalar apps desde el navegador o el administrador de archivos: acéptalo solo para este archivo.',
  },
  {
    titulo: 'Elige tu meta',
    texto:
      'Al abrir Prepion indica cuántas preguntas quieres practicar al día y la fecha de tu examen. No hace falta correo ni carnet.',
  },
  {
    titulo: 'Empieza a practicar',
    texto:
      'Toca "Practicar hoy". Una guía de cuatro tarjetas te explica lo básico y la puedes saltar cuando quieras.',
  },
];

export const RUTINA_DIARIA: readonly Paso[] = [
  {
    titulo: '10 minutos: la práctica de hoy',
    texto:
      'Responde las preguntas que Prepion te prepara. Las que fallas vuelven pronto y las que ya dominas vuelven más tarde.',
  },
  {
    titulo: '5 minutos: lee las explicaciones',
    texto:
      'Después de cada respuesta lee por qué era esa opción. Es donde más se aprende; no te saltes las que fallaste.',
  },
  {
    titulo: 'Una vez por semana: simulacro',
    texto:
      'Haz el simulacro rápido (10 preguntas, 45 minutos) o el completo (20 preguntas, 90 minutos) y revisa tu nota sobre 100. Se aprueba con 51 o más.',
  },
  {
    titulo: 'Cuando quieras: refuerza un tema',
    texto:
      'En "Mi progreso" mira qué temas dominas menos y entra a la práctica libre de esa materia para reforzarlos.',
  },
];

export const SIN_INTERNET: readonly string[] = [
  'La práctica diaria, la práctica libre, el progreso y el simulacro funcionan sin conexión.',
  'Tus respuestas se guardan en tu celular en el momento.',
  'Cuando vuelves a tener internet, Prepion envía tu avance y baja las preguntas nuevas solo, sin que hagas nada.',
  'Solo el ranking y el estado de tus reportes necesitan conexión; si no hay, ves lo último que se guardó.',
];

export const PREGUNTAS_FRECUENTES: readonly Pregunta[] = [
  {
    pregunta: '¿Cuesta algo?',
    respuesta:
      'No. Prepion es gratuita, no tiene anuncios y no pide tarjeta ni pagos.',
  },
  {
    pregunta: '¿Necesito crear una cuenta?',
    respuesta:
      'No. Puedes usar toda la app sin registrarte. Una cuenta es opcional, por si quieres respaldar tu avance.',
  },
  {
    pregunta: '¿Funciona en iPhone?',
    respuesta:
      'Por ahora solo hay instalador para Android (APK). La app está hecha con Flutter, así que más adelante puede compilarse también para iPhone.',
  },
  {
    pregunta: '¿Qué significan FSRS y BKT?',
    respuesta:
      'FSRS decide cuándo volver a mostrarte una pregunta para que no la olvides (repaso espaciado). BKT estima cuánto dominas cada tema para decirte qué reforzar. No tienes que configurar nada: trabajan solos.',
  },
  {
    pregunta: '¿Cómo sé si una pregunta es confiable?',
    respuesta:
      'Las preguntas salen de exámenes reales de la FCyT. Las que tienen la insignia "Verificada" fueron aprobadas por dos revisores distintos.',
  },
  {
    pregunta: '¿Qué hago si encuentro un error en una pregunta?',
    respuesta:
      'Usa el botón de reportar en la pregunta. En Ajustes, "Mis reportes de preguntas" te muestra si quedó pendiente, corregida o descartada.',
  },
  {
    pregunta: '¿Qué pasa con mis datos?',
    respuesta:
      'Tus preferencias y respuestas se guardan en tu celular. Al sincronizar se envía tu avance con un identificador anónimo, sin tu nombre ni correo. En el ranking solo se ve un alias.',
  },
];
