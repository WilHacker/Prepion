import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:prepion/features/practica/domain/catalogo.dart';
import 'package:prepion/shared/database/app_database.dart';

const notaMinimaAprobacion = 51;

/// Tamaño y tiempo de cada tipo de simulacro.
enum ModoSimulacro {
  completo('completo', 'Simulacro completo', 20, Duration(minutes: 90)),
  rapido('rapido', 'Modo rápido', 10, Duration(minutes: 45));

  const ModoSimulacro(this.valor, this.titulo, this.preguntas, this.duracion);

  /// Texto que se guarda y se manda al servidor.
  final String valor;
  final String titulo;
  final int preguntas;
  final Duration duracion;

  static ModoSimulacro? desde(String? valor) {
    for (final modo in values) {
      if (modo.valor == valor) return modo;
    }
    return null;
  }
}

/// Una pregunta del examen junto con su materia oficial.
@immutable
class PreguntaSimulacro {
  const PreguntaSimulacro({required this.pregunta, required this.materia});

  final Pregunta pregunta;
  final String materia;
}

/// Arma un examen balanceado: reparte las preguntas entre las materias
/// oficiales y, si una materia tiene pocas, completa con las de las demás.
/// El resultado queda en orden de materia, como el examen real.
List<PreguntaSimulacro> armarSimulacro(
  List<PreguntaSimulacro> banco,
  ModoSimulacro modo,
  Random azar,
) {
  final porMateria = <String, List<PreguntaSimulacro>>{
    for (final m in materiasOficiales) m: [],
  };
  for (final p in banco) {
    porMateria[p.materia]?.add(p);
  }
  for (final lista in porMateria.values) {
    lista.shuffle(azar);
  }

  final elegidas = <PreguntaSimulacro>[];
  var hayMas = true;
  // Una vuelta por materia a la vez: reparte parejo y respeta las que se agotan.
  while (elegidas.length < modo.preguntas && hayMas) {
    hayMas = false;
    for (final materia in materiasOficiales) {
      final lista = porMateria[materia]!;
      if (lista.isNotEmpty && elegidas.length < modo.preguntas) {
        elegidas.add(lista.removeLast());
        hayMas = true;
      }
    }
  }
  elegidas.sort(
    (a, b) => materiasOficiales
        .indexOf(a.materia)
        .compareTo(materiasOficiales.indexOf(b.materia)),
  );
  return elegidas;
}

@immutable
class ResultadoMateria {
  const ResultadoMateria({
    required this.materia,
    required this.correctas,
    required this.total,
  });

  final String materia;
  final int correctas;
  final int total;
}

@immutable
class ResultadoSimulacro {
  const ResultadoSimulacro({
    required this.correctas,
    required this.total,
    required this.puntaje,
    required this.aprobado,
    required this.porMateria,
  });

  final int correctas;
  final int total;

  /// Sobre 100. Las preguntas en blanco y las erradas valen lo mismo: 0.
  final int puntaje;
  final bool aprobado;
  final List<ResultadoMateria> porMateria;
}

/// Califica las respuestas (posición de la pregunta → letra elegida).
ResultadoSimulacro calificarSimulacro(
  List<PreguntaSimulacro> preguntas,
  Map<int, String> respuestas,
) {
  final correctasPorMateria = <String, int>{};
  final totalPorMateria = <String, int>{};
  var correctas = 0;
  for (var i = 0; i < preguntas.length; i++) {
    final p = preguntas[i];
    totalPorMateria.update(p.materia, (n) => n + 1, ifAbsent: () => 1);
    correctasPorMateria.putIfAbsent(p.materia, () => 0);
    if (respuestas[i] == p.pregunta.respuesta) {
      correctas++;
      correctasPorMateria.update(p.materia, (n) => n + 1);
    }
  }
  final total = preguntas.length;
  final puntaje = total == 0 ? 0 : (100 * correctas / total).round();
  return ResultadoSimulacro(
    correctas: correctas,
    total: total,
    puntaje: puntaje,
    aprobado: puntaje >= notaMinimaAprobacion,
    porMateria: [
      for (final materia in materiasOficiales)
        if (totalPorMateria.containsKey(materia))
          ResultadoMateria(
            materia: materia,
            correctas: correctasPorMateria[materia]!,
            total: totalPorMateria[materia]!,
          ),
    ],
  );
}
