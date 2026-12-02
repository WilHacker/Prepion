import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:prepion/features/ranking/data/repositorio_ranking.dart';
import 'package:prepion/features/ranking/domain/ranking.dart';

typedef FiltroRanking = ({PeriodoRanking periodo, String? materia});

/// Sin reintentos automáticos: el repositorio ya cae al ranking guardado y,
/// si tampoco hay, la pantalla ofrece "Reintentar".
final rankingProvider = FutureProvider.autoDispose
    .family<RankingObtenido, FiltroRanking>((ref, filtro) async {
      final repositorio = await ref.watch(repositorioRankingProvider.future);
      return repositorio.obtener(filtro.periodo, materia: filtro.materia);
    }, retry: (_, _) => null);
