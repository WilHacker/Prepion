import 'package:material_ui/material_ui.dart';

/// Un paso de la guía de uso, escrito para quien nunca oyó hablar de FSRS ni BKT.
class PasoGuia {
  const PasoGuia({
    required this.etiqueta,
    required this.titulo,
    required this.descripcion,
    required this.icono,
  });

  final String etiqueta;
  final String titulo;
  final String descripcion;
  final IconData icono;
}

/// Los cuatro pasos que explican cómo sacarle provecho a Prepion.
const List<PasoGuia> pasosGuia = <PasoGuia>[
  PasoGuia(
    etiqueta: 'PRÁCTICA DIARIA · FSRS',
    titulo: 'Unas pocas preguntas cada día',
    descripcion:
        'Cada día te toca un grupo corto de preguntas. Las que fallas vuelven '
        'pronto y las que ya dominas vuelven más tarde: se llama repaso '
        'espaciado (FSRS) y te ayuda a recordar hasta el examen.',
    icono: Icons.event_repeat_rounded,
  ),
  PasoGuia(
    etiqueta: 'PRÁCTICA LIBRE',
    titulo: 'Elige la materia y el tema',
    descripcion:
        'Si quieres reforzar algo en concreto, entra a "Práctica libre por '
        'materia" y escoge Matemáticas, Física, Química o Biología, y dentro '
        'de ella el tema que más te cuesta.',
    icono: Icons.category_rounded,
  ),
  PasoGuia(
    etiqueta: 'MI PROGRESO · BKT',
    titulo: 'Mira cómo vas de verdad',
    descripcion:
        'El panel de progreso estima cuánto dominas cada tema (modelo BKT) y '
        'te dice tu nivel de preparación y los temas que debes reforzar. '
        'Mientras más practiques, más acertado se vuelve.',
    icono: Icons.insights_rounded,
  ),
  PasoGuia(
    etiqueta: '100 % OFFLINE',
    titulo: 'Funciona sin internet',
    descripcion:
        'Todo lo que practicas se guarda en tu celular, sin necesidad de '
        'cuenta. Cuando tengas conexión, Prepion envía tu avance y baja las '
        'preguntas nuevas solo, sin que hagas nada.',
    icono: Icons.offline_bolt_rounded,
  ),
];
