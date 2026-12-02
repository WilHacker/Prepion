import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:prepion/app/theme.dart';
import 'package:prepion/features/reportes/domain/reporte_enviado.dart';
import 'package:prepion/features/reportes/presentation/pages/mis_reportes_page.dart';
import 'package:prepion/features/reportes/presentation/providers/mis_reportes_provider.dart';

ReporteEnviado _r(String id, EstadoReporte estado, {String? nota}) =>
    ReporteEnviado(
      id: id,
      preguntaId: 'p-$id',
      motivo: 'imagen_borrosa',
      estado: estado,
      nota: nota,
      creadoEn: DateTime(2026, 11, 30),
    );

Future<void> _montar(
  WidgetTester tester,
  Future<MisReportes> Function() cargar,
) async {
  await tester.pumpWidget(
    ProviderScope(
      overrides: [misReportesProvider.overrideWith((ref) => cargar())],
      child: MaterialApp(
        theme: crearTemaPrepion(),
        home: const MisReportesPage(),
      ),
    ),
  );
  await tester.pumpAndSettle();
}

MisReportes _datos(List<ReporteEnviado> r, {bool desdeCache = false}) =>
    MisReportes(
      reportes: r,
      actualizadoEn: DateTime(2026, 11, 30),
      desdeCache: desdeCache,
    );

void main() {
  testWidgets(
    'muestra Pendiente, Corregida y Descartada con la nota del equipo',
    (tester) async {
      await _montar(
        tester,
        () async => _datos([
          _r('1', EstadoReporte.pendiente),
          _r('2', EstadoReporte.resuelto, nota: 'Ya se corrigió'),
          _r('3', EstadoReporte.descartado),
        ]),
      );

      expect(find.text('Pendiente'), findsOneWidget);
      expect(find.text('Corregida'), findsOneWidget);
      expect(find.text('Descartada'), findsOneWidget);
      expect(
        find.textContaining('Nota del equipo: Ya se corrigió'),
        findsOneWidget,
      );
      expect(find.byKey(const Key('aviso_sin_conexion')), findsNothing);
    },
  );

  testWidgets('avisa cuando muestra la lista guardada sin conexión', (
    tester,
  ) async {
    await _montar(
      tester,
      () async => _datos([_r('1', EstadoReporte.resuelto)], desdeCache: true),
    );

    expect(find.byKey(const Key('aviso_sin_conexion')), findsOneWidget);
  });

  testWidgets('explica qué hacer cuando todavía no hay reportes', (
    tester,
  ) async {
    await _montar(tester, () async => _datos(const []));

    expect(find.textContaining('Aún no has reportado'), findsOneWidget);
  });

  testWidgets('sin red ni lista guardada pide conectarse y deja reintentar', (
    tester,
  ) async {
    var intentos = 0;
    await _montar(tester, () async {
      intentos++;
      throw const ReportesNoDisponiblesError();
    });

    expect(find.textContaining('Conéctate a internet'), findsOneWidget);
    await tester.tap(find.text('Reintentar'));
    await tester.pumpAndSettle();
    expect(intentos, 2);
  });

  testWidgets('otro error muestra un mensaje general', (tester) async {
    await _montar(tester, () async => throw StateError('falla'));

    expect(find.text('No se pudieron cargar tus reportes.'), findsOneWidget);
  });
}
