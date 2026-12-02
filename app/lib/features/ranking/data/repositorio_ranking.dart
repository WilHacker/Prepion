import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:prepion/features/ranking/domain/ranking.dart';
import 'package:prepion/shared/network/api_client.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _prefijoCache = 'ranking_cache';

/// Ranking y alias contra el servidor, con el último ranking guardado para
/// poder verlo sin conexión.
class RepositorioRanking {
  RepositorioRanking(this._cliente, this._prefs, {DateTime Function()? ahora})
    : _ahora = ahora ?? DateTime.now;

  final Dio _cliente;
  final SharedPreferences _prefs;
  final DateTime Function() _ahora;

  static String claveCache(PeriodoRanking periodo, String? materia) =>
      '${_prefijoCache}_${periodo.valor}_${materia ?? 'todas'}';

  Future<RankingObtenido> obtener(
    PeriodoRanking periodo, {
    String? materia,
  }) async {
    final clave = claveCache(periodo, materia);
    try {
      final respuesta = await _cliente.get<Map<String, Object?>>(
        '/ranking',
        queryParameters: {'periodo': periodo.valor, 'materia': ?materia},
      );
      final datos = respuesta.data;
      if (datos == null) throw const RankingNoDisponibleError();
      final ranking = Ranking.desdeJson(datos);
      final ahora = _ahora();
      await _prefs.setString(
        clave,
        jsonEncode({'guardadoEn': ahora.toIso8601String(), 'ranking': datos}),
      );
      return RankingObtenido(
        ranking: ranking,
        actualizadoEn: ahora,
        desdeCache: false,
      );
    } on DioException {
      return _guardado(clave) ?? (throw const RankingNoDisponibleError());
    }
  }

  RankingObtenido? _guardado(String clave) {
    final texto = _prefs.getString(clave);
    if (texto == null) return null;
    try {
      final mapa = jsonDecode(texto) as Map<String, Object?>;
      return RankingObtenido(
        ranking: Ranking.desdeJson(mapa['ranking']! as Map<String, Object?>),
        actualizadoEn: DateTime.parse(mapa['guardadoEn']! as String),
        desdeCache: true,
      );
    } on Object {
      return null; // un guardado dañado equivale a no tener guardado
    }
  }

  Future<AliasUsuario> obtenerAlias() async {
    final r = await _cliente.get<Map<String, Object?>>('/cuentas/alias');
    return AliasUsuario.desdeJson(r.data!);
  }

  /// `null` o vacío vuelve a la etiqueta automática "Postulante #XXXX".
  Future<AliasUsuario> cambiarAlias(String? alias) async {
    final r = await _cliente.patch<Map<String, Object?>>(
      '/cuentas/alias',
      data: {'alias': alias},
    );
    return AliasUsuario.desdeJson(r.data!);
  }
}

final repositorioRankingProvider = FutureProvider<RepositorioRanking>((
  ref,
) async {
  final prefs = await SharedPreferences.getInstance();
  return RepositorioRanking(ref.watch(clienteSincronizacionProvider), prefs);
});
