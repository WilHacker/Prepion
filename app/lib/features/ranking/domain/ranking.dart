import 'package:flutter/foundation.dart';

/// Ventana de tiempo del ranking.
enum PeriodoRanking {
  semanal('semanal', 'Semanal'),
  general('general', 'General');

  const PeriodoRanking(this.valor, this.etiqueta);

  /// Texto que entiende la API.
  final String valor;
  final String etiqueta;
}

/// Una persona en el ranking: solo alias y cifras, nunca correo ni identificador.
@immutable
class FilaRanking {
  const FilaRanking({
    required this.posicion,
    required this.alias,
    required this.puntaje,
    required this.rachaDias,
    required this.precisionPorcentaje,
    required this.totalRespondidas,
    required this.esYo,
  });

  factory FilaRanking.desdeJson(Map<String, Object?> json) => FilaRanking(
    posicion: (json['posicion']! as num).toInt(),
    alias: json['alias']! as String,
    puntaje: (json['puntaje']! as num).toInt(),
    rachaDias: (json['rachaDias']! as num).toInt(),
    precisionPorcentaje: (json['precisionPorcentaje']! as num).toInt(),
    totalRespondidas: (json['totalRespondidas']! as num).toInt(),
    esYo: json['esYo']! as bool,
  );

  final int posicion;
  final String alias;
  final int puntaje;
  final int rachaDias;
  final int precisionPorcentaje;
  final int totalRespondidas;
  final bool esYo;
}

@immutable
class Ranking {
  const Ranking({
    required this.periodo,
    required this.materia,
    required this.top,
    required this.miPosicion,
    required this.totalParticipantes,
  });

  factory Ranking.desdeJson(Map<String, Object?> json) {
    List<FilaRanking> filas(Object? lista) => [
      for (final fila in lista! as List<Object?>)
        FilaRanking.desdeJson((fila! as Map<String, Object?>)),
    ];
    final propia = json['miPosicion'];
    return Ranking(
      periodo: PeriodoRanking.values.firstWhere(
        (p) => p.valor == json['periodo'],
        orElse: () => PeriodoRanking.semanal,
      ),
      materia: json['materia'] as String?,
      top: filas(json['top']),
      miPosicion: propia == null
          ? null
          : FilaRanking.desdeJson(propia as Map<String, Object?>),
      totalParticipantes: (json['totalParticipantes']! as num).toInt(),
    );
  }

  final PeriodoRanking periodo;
  final String? materia;
  final List<FilaRanking> top;

  /// Quien pregunta, aunque esté fuera del top; `null` si aún no suma puntos.
  final FilaRanking? miPosicion;
  final int totalParticipantes;
}

/// Un ranking y de cuándo es: si no hubo red, es el último guardado.
@immutable
class RankingObtenido {
  const RankingObtenido({
    required this.ranking,
    required this.actualizadoEn,
    required this.desdeCache,
  });

  final Ranking ranking;
  final DateTime actualizadoEn;
  final bool desdeCache;
}

/// Alias público de quien usa la app.
@immutable
class AliasUsuario {
  const AliasUsuario({required this.alias, required this.etiquetaPublica});

  factory AliasUsuario.desdeJson(Map<String, Object?> json) => AliasUsuario(
    alias: json['alias'] as String?,
    etiquetaPublica: json['etiquetaPublica']! as String,
  );

  /// `null` si no eligió uno: se muestra la [etiquetaPublica] automática.
  final String? alias;
  final String etiquetaPublica;
}

/// No hay red y tampoco un ranking guardado de antes.
class RankingNoDisponibleError implements Exception {
  const RankingNoDisponibleError();

  @override
  String toString() =>
      'Conéctate a internet para ver el ranking por primera vez.';
}
