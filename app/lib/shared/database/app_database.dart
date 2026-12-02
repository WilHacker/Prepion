import 'package:drift/drift.dart';
import 'package:drift_flutter/drift_flutter.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:prepion/shared/database/banco_tablas.dart';
import 'package:prepion/shared/database/opciones_converter.dart';
import 'package:prepion/shared/database/practica_tablas.dart';
import 'package:prepion/shared/database/reportes_tablas.dart';
import 'package:prepion/shared/database/simulacro_tablas.dart';
import 'package:prepion/shared/database/sincronizacion_tablas.dart';

part 'app_database.g.dart';

/// Base de datos local de la app. Cada feature agrega aquí sus tablas.
@DriftDatabase(
  tables: [
    Examenes,
    Temas,
    Preguntas,
    TarjetasFsrs,
    RespuestasLocales,
    ColaSincronizacion,
    ColaReportes,
    SimulacrosLocales,
  ],
)
class AppDatabase extends _$AppDatabase {
  AppDatabase([QueryExecutor? executor])
    : super(executor ?? driftDatabase(name: 'prepion'));

  @override
  int get schemaVersion => 7;

  @override
  MigrationStrategy get migration => MigrationStrategy(
    onCreate: (migrador) => migrador.createAll(),
    onUpgrade: (migrador, desde, hasta) async {
      if (desde < 2) {
        await migrador.createTable(examenes);
        await migrador.createTable(temas);
        await migrador.createTable(preguntas);
      }
      if (desde < 3) {
        await migrador.createTable(tarjetasFsrs);
        await migrador.createTable(respuestasLocales);
      } else if (desde < 4) {
        await migrador.addColumn(respuestasLocales, respuestasLocales.modo);
      }
      // La cola de sincronización offline-first llega en la 4 (HU-08).
      if (desde < 4) {
        await migrador.createTable(colaSincronizacion);
      }
      // La cola de reportes de preguntas llega en la 5 (HU-09).
      // Asegura también cola_sincronizacion para bases v4 previas a HU-08.
      if (desde < 5) {
        await _crearTablaSiFalta(
          migrador,
          'cola_sincronizacion',
          colaSincronizacion,
        );
        await migrador.createTable(colaReportes);
      }
      // La insignia "Verificada" llega en la 6.
      if (desde < 6) {
        await _agregarColumnaSiFalta(
          migrador,
          'preguntas',
          'verificada',
          preguntas,
          preguntas.verificada,
        );
      }
      // El historial de simulacros llega en la 7.
      if (desde < 7) {
        await _crearTablaSiFalta(
          migrador,
          'simulacros_locales',
          simulacrosLocales,
        );
      }
    },
    beforeOpen: (detalles) async {
      await customStatement('PRAGMA foreign_keys = ON');
    },
  );

  /// Agrega la columna solo si la tabla existe y aún no la tiene (una tabla
  /// creada en esta misma migración ya nace con ella).
  Future<void> _agregarColumnaSiFalta(
    Migrator migrador,
    String nombreTabla,
    String nombreColumna,
    TableInfo<Table, Object?> tabla,
    GeneratedColumn<Object> columna,
  ) async {
    final columnas = await customSelect("PRAGMA table_info('$nombreTabla')")
        .get();
    final existe = columnas.any(
      (fila) => fila.read<String>('name') == nombreColumna,
    );
    if (columnas.isNotEmpty && !existe) {
      await migrador.addColumn(tabla, columna);
    }
  }

  Future<void> _crearTablaSiFalta(
    Migrator migrador,
    String nombreTabla,
    TableInfo<Table, Object?> tabla,
  ) async {
    final existente = await customSelect(
      "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
      variables: [Variable.withString(nombreTabla)],
    ).getSingleOrNull();
    if (existente == null) {
      await migrador.createTable(tabla);
    }
  }
}

final appDatabaseProvider = Provider<AppDatabase>((ref) {
  final baseDeDatos = AppDatabase();
  ref.onDispose(baseDeDatos.close);
  return baseDeDatos;
});
