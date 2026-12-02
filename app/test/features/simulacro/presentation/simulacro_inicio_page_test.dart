import 'package:drift/native.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:prepion/app/theme.dart';
import 'package:prepion/features/simulacro/data/simulacro_repositorio.dart';
import 'package:prepion/features/simulacro/domain/simulacro.dart';
import 'package:prepion/features/simulacro/presentation/pages/simulacro_inicio_page.dart';
import 'package:prepion/shared/database/app_database.dart';

Future<String?> _montar(WidgetTester tester, AppDatabase db) async {
  String? destino;
  final router = GoRouter(
    routes: [
      GoRoute(path: '/', builder: (_, _) => const SimulacroInicioPage()),
      GoRoute(
        path: '/simulacro/examen/:modo',
        builder: (_, estado) {
          destino = estado.uri.path;
          return const Scaffold(body: Text('examen'));
        },
      ),
    ],
  );
  await tester.pumpWidget(
    ProviderScope(
      overrides: [appDatabaseProvider.overrideWithValue(db)],
      child: MaterialApp.router(
        theme: crearTemaPrepion(),
        routerConfig: router,
      ),
    ),
  );
  await tester.pumpAndSettle();
  return destino;
}

void main() {
  late AppDatabase db;

  setUp(() => db = AppDatabase(NativeDatabase.memory()));
  tearDown(() => db.close());

  Future<void> guardar(
    String id,
    int correctas,
    DateTime fin, {
    required bool sincronizado,
  }) async {
    final repo = SimulacroRepositorio(db);
    await repo.guardar(
      idSimulacro: id,
      modo: ModoSimulacro.completo,
      resultado: ResultadoSimulacro(
        correctas: correctas,
        total: 20,
        puntaje: correctas * 5,
        aprobado: correctas * 5 >= 51,
        porMateria: [
          ResultadoMateria(materia: 'Física', correctas: correctas, total: 20),
        ],
      ),
      tiempo: const Duration(minutes: 50),
      entregaAutomatica: false,
      finalizadoEn: fin,
    );
    if (sincronizado) await repo.marcarSincronizado(id);
  }

  testWidgets('ofrece los dos modos con sus preguntas y tiempo', (
    tester,
  ) async {
    await _montar(tester, db);

    expect(find.text('Simulacro completo'), findsOneWidget);
    expect(find.text('20 preguntas · 90 minutos'), findsOneWidget);
    expect(find.text('Modo rápido'), findsOneWidget);
    expect(find.text('10 preguntas · 45 minutos'), findsOneWidget);
    expect(find.textContaining('Se aprueba con 51 o más'), findsOneWidget);
    expect(find.text('Aún no has entregado ningún simulacro.'), findsOneWidget);
  });

  testWidgets('empezar lleva al examen del modo elegido', (tester) async {
    await _montar(tester, db);

    await tester.tap(find.byKey(const Key('empezar_rapido')));
    await tester.pumpAndSettle();

    expect(find.text('examen'), findsOneWidget);
  });

  testWidgets('el historial muestra nota, veredicto y si ya se envió', (
    tester,
  ) async {
    await tester.runAsync(() async {
      await guardar(
        'viejo',
        8,
        DateTime.utc(2026, 11, 28, 15),
        sincronizado: true,
      );
      await guardar(
        'nuevo',
        16,
        DateTime.utc(2026, 12, 1, 15),
        sincronizado: false,
      );
    });
    await _montar(tester, db);
    await tester.pumpAndSettle();

    expect(find.text('80'), findsOneWidget);
    expect(
      find.textContaining('Aprobado · Simulacro completo'),
      findsOneWidget,
    );
    expect(find.text('40'), findsOneWidget);
    expect(find.textContaining('Aún por reforzar'), findsOneWidget);
    expect(find.textContaining('Física 16/20'), findsOneWidget);
    expect(find.byIcon(Icons.cloud_done_outlined), findsOneWidget);
    expect(find.byIcon(Icons.cloud_off_outlined), findsOneWidget);
  });
}
