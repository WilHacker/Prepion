import 'dart:convert';

import 'package:drift/drift.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:prepion/features/practica/domain/catalogo.dart';
import 'package:prepion/features/simulacro/domain/simulacro.dart';
import 'package:prepion/shared/database/app_database.dart';

/// Preguntas para armar el examen y historial de simulacros, todo local.
class SimulacroRepositorio {
  const SimulacroRepositorio(this._baseDeDatos);

  final AppDatabase _baseDeDatos;

  /// Todas las preguntas del banco que tienen clave, con su materia oficial.
  Future<List<PreguntaSimulacro>> bancoCompleto() async {
    final temas = await _baseDeDatos.select(_baseDeDatos.temas).get();
    final materiaPorTema = {
      for (final t in temas) t.id: normalizarMateria(t.materia),
    };
    final preguntas = await _baseDeDatos.select(_baseDeDatos.preguntas).get();
    return [
      for (final p in preguntas)
        if (materiaPorTema[p.temaId] != null &&
            materiasOficiales.contains(materiaPorTema[p.temaId]))
          PreguntaSimulacro(pregunta: p, materia: materiaPorTema[p.temaId]!),
    ];
  }

  Future<void> guardar({
    required String idSimulacro,
    required ModoSimulacro modo,
    required ResultadoSimulacro resultado,
    required Duration tiempo,
    required bool entregaAutomatica,
    required DateTime finalizadoEn,
  }) => _baseDeDatos
      .into(_baseDeDatos.simulacrosLocales)
      .insertOnConflictUpdate(
        SimulacrosLocalesCompanion.insert(
          idSimulacro: idSimulacro,
          modo: modo.valor,
          totalPreguntas: resultado.total,
          correctas: resultado.correctas,
          puntaje: resultado.puntaje,
          aprobado: resultado.aprobado,
          tiempoMs: tiempo.inMilliseconds,
          limiteMs: modo.duracion.inMilliseconds,
          entregaAutomatica: entregaAutomatica,
          finalizadoEn: finalizadoEn,
          porMateria: jsonEncode([
            for (final m in resultado.porMateria)
              {
                'materia': m.materia,
                'correctas': m.correctas,
                'total': m.total,
              },
          ]),
        ),
      );

  /// Del más nuevo al más viejo.
  Future<List<SimulacroLocal>> historial({int limite = 20}) =>
      (_baseDeDatos.select(_baseDeDatos.simulacrosLocales)
            ..orderBy([(s) => OrderingTerm.desc(s.finalizadoEn)])
            ..limit(limite))
          .get();

  Future<List<SimulacroLocal>> pendientesDeSincronizar() =>
      (_baseDeDatos.select(_baseDeDatos.simulacrosLocales)
            ..where((s) => s.sincronizado.equals(false))
            ..orderBy([(s) => OrderingTerm.asc(s.finalizadoEn)]))
          .get();

  Future<void> marcarSincronizado(String idSimulacro) =>
      (_baseDeDatos.update(_baseDeDatos.simulacrosLocales)
            ..where((s) => s.idSimulacro.equals(idSimulacro)))
          .write(const SimulacrosLocalesCompanion(sincronizado: Value(true)));
}

/// Cuerpo que espera `POST /api/simulacros`. La nota la vuelve a calcular el servidor.
Map<String, Object?> cuerpoDeSimulacro(SimulacroLocal s) => {
  'idSimulacro': s.idSimulacro,
  'modo': s.modo,
  'totalPreguntas': s.totalPreguntas,
  'correctas': s.correctas,
  'tiempoMs': s.tiempoMs,
  'limiteMs': s.limiteMs,
  'entregaAutomatica': s.entregaAutomatica,
  'finalizadoEn': s.finalizadoEn.toUtc().toIso8601String(),
  'porMateria': jsonDecode(s.porMateria),
};

final simulacroRepositorioProvider = Provider<SimulacroRepositorio>(
  (ref) => SimulacroRepositorio(ref.watch(appDatabaseProvider)),
);
