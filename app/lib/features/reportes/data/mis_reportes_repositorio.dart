import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:prepion/features/reportes/domain/reporte_enviado.dart';
import 'package:prepion/shared/network/api_client.dart';
import 'package:shared_preferences/shared_preferences.dart';

const claveCacheMisReportes = 'mis_reportes_cache';

/// Estado de los reportes que envió este dispositivo, con la última lista
/// guardada para verla sin conexión.
class MisReportesRepositorio {
  MisReportesRepositorio(
    this._cliente,
    this._prefs, {
    DateTime Function()? ahora,
  }) : _ahora = ahora ?? DateTime.now;

  final Dio _cliente;
  final SharedPreferences _prefs;
  final DateTime Function() _ahora;

  Future<MisReportes> obtener() async {
    try {
      final respuesta = await _cliente.get<List<Object?>>('/reportes/mios');
      final datos = respuesta.data;
      if (datos == null) throw const ReportesNoDisponiblesError();
      final reportes = _interpretar(datos);
      final ahora = _ahora();
      await _prefs.setString(
        claveCacheMisReportes,
        jsonEncode({'guardadoEn': ahora.toIso8601String(), 'reportes': datos}),
      );
      return MisReportes(
        reportes: reportes,
        actualizadoEn: ahora,
        desdeCache: false,
      );
    } on DioException {
      return _guardado() ?? (throw const ReportesNoDisponiblesError());
    }
  }

  MisReportes? _guardado() {
    final texto = _prefs.getString(claveCacheMisReportes);
    if (texto == null) return null;
    try {
      final mapa = jsonDecode(texto) as Map<String, Object?>;
      return MisReportes(
        reportes: _interpretar(mapa['reportes']! as List<Object?>),
        actualizadoEn: DateTime.parse(mapa['guardadoEn']! as String),
        desdeCache: true,
      );
    } on Object {
      return null; // un guardado dañado equivale a no tener guardado
    }
  }

  List<ReporteEnviado> _interpretar(List<Object?> datos) => [
    for (final fila in datos)
      ReporteEnviado.desdeJson(fila! as Map<String, Object?>),
  ];
}

final misReportesRepositorioProvider = FutureProvider<MisReportesRepositorio>((
  ref,
) async {
  final prefs = await SharedPreferences.getInstance();
  return MisReportesRepositorio(
    ref.watch(clienteSincronizacionProvider),
    prefs,
  );
});
