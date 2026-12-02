import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:prepion/features/practica/data/banco_local_service.dart';
import 'package:prepion/features/practica/data/imagenes_cache_service.dart';
import 'package:prepion/features/reportes/data/mis_reportes_repositorio.dart';
import 'package:prepion/features/reportes/data/reportes_service.dart';
import 'package:prepion/features/reportes/domain/reporte_enviado.dart';
import 'package:prepion/features/simulacro/data/simulacro_repositorio.dart';
import 'package:prepion/features/sincronizacion/data/sincronizacion_repositorio.dart';
import 'package:prepion/shared/network/api_client.dart';
import 'package:shared_preferences/shared_preferences.dart';

const claveVersionBancoLocal = 'version_banco_preguntas';
const clavePaqueteConocimiento = 'parametros_conocimiento';

class SincronizacionService {
  SincronizacionService({
    required this.clienteApi,
    required this.repositorio,
    required this.bancoLocalService,
    required this.almacenamiento,
    this.reportesService,
    this.imagenesCache,
    this.misReportes,
    this.simulacros,
  });

  final Dio clienteApi;
  final SincronizacionRepositorio repositorio;
  final BancoLocalService bancoLocalService;
  final SharedPreferences almacenamiento;
  final ReportesService? reportesService;
  final ImagenesCacheService? imagenesCache;
  final MisReportesRepositorio? misReportes;
  final SimulacroRepositorio? simulacros;

  /// Sincroniza respuestas locales pendientes hacia el servidor en lotes de máx 100.
  Future<int> sincronizarRespuestas() async {
    final pendientes = await repositorio.obtenerPendientes(limite: 100);
    if (pendientes.isEmpty) return 0;

    final ids = pendientes.map((p) => p.idEvento).toList();

    try {
      final payload = {
        'respuestas': [
          for (final p in pendientes)
            {
              'idEvento': p.idEvento,
              'preguntaId': p.preguntaId,
              'opcionElegida': p.opcionElegida,
              'esCorrecta': p.esCorrecta,
              'tiempoMs': p.tiempoMs,
              'respondidaEn': p.respondidaEn.toUtc().toIso8601String(),
            },
        ],
      };

      final respuesta = await clienteApi.post<Map<String, dynamic>>(
        '/sincronizacion/lote',
        data: payload,
      );

      if (respuesta.statusCode == 200) {
        await repositorio.marcarEnviados(ids);
        return pendientes.length;
      } else {
        await repositorio.marcarFallidos(ids);
        return 0;
      }
    } on DioException catch (e) {
      debugPrint(
        'Sin red o error HTTP al sincronizar respuestas: ${e.message}',
      );
      await repositorio.marcarFallidos(ids);
      return 0;
    }
  }

  /// Verifica si el servidor tiene un banco de preguntas más reciente y lo descarga.
  Future<bool> sincronizarBancoSiHayNuevaVersion() async {
    try {
      final respuesta = await clienteApi.get<Map<String, dynamic>>(
        '/preguntas/banco/actual',
      );
      if (respuesta.statusCode != 200 || respuesta.data == null) return false;

      final versionServidor =
          (respuesta.data!['version'] as num?)?.toInt() ?? 1;
      final versionLocal = almacenamiento.getInt(claveVersionBancoLocal) ?? 1;

      if (versionServidor <= versionLocal) return false;

      final descarga = await clienteApi.get<Map<String, dynamic>>(
        '/preguntas/banco/descargar/$versionServidor',
      );
      if (descarga.statusCode != 200 || descarga.data == null) return false;

      final exito = await bancoLocalService.importarBanco(descarga.data!);
      if (exito) {
        await almacenamiento.setInt(claveVersionBancoLocal, versionServidor);
        return true;
      }
    } on DioException catch (e) {
      debugPrint('Sin red o error HTTP al verificar banco: ${e.message}');
    }
    return false;
  }

  /// Baja las imágenes del banco que aún no están en el teléfono.
  ///
  /// Se revisa en cada sincronización (no solo al bajar un banco nuevo) para
  /// reintentar las que fallaron por falta de conexión.
  Future<ResultadoImagenes> sincronizarImagenes() async {
    final cache = imagenesCache;
    if (cache == null) return const ResultadoImagenes();
    return cache.descargarFaltantes(await bancoLocalService.rutasDeImagenes());
  }

  /// Baja el estado de los reportes propios y lo deja guardado para verlo sin red.
  Future<bool> sincronizarEstadoDeReportes() async {
    final repositorio = misReportes;
    if (repositorio == null) return false;
    try {
      return !(await repositorio.obtener()).desdeCache;
    } on ReportesNoDisponiblesError {
      return false; // sin red y sin lista guardada: se reintenta en la próxima
    }
  }

  /// Envía al servidor los simulacros guardados que aún no se han enviado.
  /// Devuelve cuántos se enviaron; se detiene al primer fallo de red.
  Future<int> sincronizarSimulacros() async {
    final repositorio = simulacros;
    if (repositorio == null) return 0;
    var enviados = 0;
    for (final simulacro in await repositorio.pendientesDeSincronizar()) {
      try {
        await clienteApi.post<Object?>(
          '/simulacros',
          data: cuerpoDeSimulacro(simulacro),
        );
        await repositorio.marcarSincronizado(simulacro.idSimulacro);
        enviados++;
      } on DioException catch (e) {
        final codigo = e.response?.statusCode;
        debugPrint(
          'No se pudo enviar el simulacro ${simulacro.idSimulacro}: ${e.message}',
        );
        // 409/422: el servidor lo rechazó para siempre; reintentar no sirve.
        if (codigo != 409 && codigo != 422) break;
        await repositorio.marcarSincronizado(simulacro.idSimulacro);
      }
    }
    return enviados;
  }

  /// Obtiene los parámetros de dificultad/FSRS más recientes del servidor.
  Future<bool> sincronizarPaqueteConocimiento() async {
    try {
      final respuesta = await clienteApi.get<Map<String, dynamic>>(
        '/paquetes-conocimiento/actual',
      );
      if (respuesta.statusCode == 200 && respuesta.data != null) {
        final datos = respuesta.data!;
        final cuerpo = datos['contenido'] is Map<String, dynamic>
            ? datos['contenido']
            : datos;
        await almacenamiento.setString(
          clavePaqueteConocimiento,
          jsonEncode(cuerpo),
        );
        return true;
      }
    } on DioException catch (e) {
      debugPrint('Sin red o error HTTP al bajar conocimiento: ${e.message}');
    }
    return false;
  }

  /// Ejecuta el ciclo completo de sincronización bidireccional en segundo plano.
  Future<void> sincronizarTodoSilenciosamente() async {
    await sincronizarRespuestas();
    if (reportesService != null) {
      await reportesService!.sincronizarPendientes();
    }
    await sincronizarBancoSiHayNuevaVersion();
    await sincronizarImagenes();
    await sincronizarEstadoDeReportes();
    await sincronizarSimulacros();
    await sincronizarPaqueteConocimiento();
  }
}

final sincronizacionServiceProvider = FutureProvider<SincronizacionService>((
  ref,
) async {
  final dio = ref.watch(clienteSincronizacionProvider);
  final repo = ref.watch(sincronizacionRepositorioProvider);
  final bancoService = ref.watch(bancoLocalServiceProvider);
  final reportesService = ref.watch(reportesServiceProvider);
  final prefs = await SharedPreferences.getInstance();
  return SincronizacionService(
    clienteApi: dio,
    repositorio: repo,
    bancoLocalService: bancoService,
    almacenamiento: prefs,
    reportesService: reportesService,
    imagenesCache: ref.watch(imagenesCacheServiceProvider),
    misReportes: await ref.watch(misReportesRepositorioProvider.future),
    simulacros: ref.watch(simulacroRepositorioProvider),
  );
});
