import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:prepion/features/reportes/data/mis_reportes_repositorio.dart';
import 'package:prepion/features/reportes/domain/reporte_enviado.dart';

/// Sin reintentos automáticos: el repositorio ya cae a la lista guardada y,
/// si tampoco hay, la pantalla ofrece "Reintentar".
final misReportesProvider = FutureProvider.autoDispose<MisReportes>((
  ref,
) async {
  final repositorio = await ref.watch(misReportesRepositorioProvider.future);
  return repositorio.obtener();
}, retry: (_, _) => null);
