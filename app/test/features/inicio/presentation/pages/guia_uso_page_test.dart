import 'package:drift/native.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:prepion/app/router.dart';
import 'package:prepion/app/theme.dart';
import 'package:prepion/features/configuracion/data/repositorio_preferencias_local.dart';
import 'package:prepion/features/inicio/domain/guia_uso.dart';
import 'package:prepion/shared/database/app_database.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Un postulante que ya hizo el onboarding.
Map<String, Object> _conOnboarding({bool guiaVista = false}) => {
  ClavesPreferencias.idUsuarioLocal: 'usuario-1',
  ClavesPreferencias.onboardingCompletado: true,
  ClavesPreferencias.guiaVista: guiaVista,
};

Future<AppDatabase> _montar(
  WidgetTester tester,
  Map<String, Object> prefs, {
  String ruta = '/',
}) async {
  SharedPreferences.setMockInitialValues(prefs);
  final db = AppDatabase(NativeDatabase.memory());
  addTearDown(() async {
    await tester.pumpWidget(const SizedBox.shrink());
    await tester.pump(const Duration(milliseconds: 10));
    await tester.runAsync(db.close);
  });
  tester.view.physicalSize = const Size(800, 1600);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [appDatabaseProvider.overrideWithValue(db)],
      child: MaterialApp.router(
        theme: crearTemaPrepion(),
        routerConfig: crearRouter(initialLocation: ruta),
      ),
    ),
  );
  await tester.pumpAndSettle();
  return db;
}

Future<bool?> _guiaVista(WidgetTester tester) async {
  final prefs = await tester.runAsync(SharedPreferences.getInstance);
  return prefs!.getBool(ClavesPreferencias.guiaVista);
}

void main() {
  testWidgets('tras el onboarding se muestra la guía antes del inicio', (
    tester,
  ) async {
    await _montar(tester, _conOnboarding());

    expect(find.text('Cómo funciona Prepion'), findsOneWidget);
    expect(find.textContaining('PASO 1 DE 4'), findsOneWidget);
    expect(find.text(pasosGuia.first.titulo), findsOneWidget);
    expect(find.text('Practicar hoy'), findsNothing);
  });

  testWidgets(
    'recorre las cuatro tarjetas y al terminar va al inicio y no vuelve a salir sola',
    (tester) async {
      await _montar(tester, _conOnboarding());

      for (var i = 1; i < pasosGuia.length; i++) {
        await tester.tap(find.byKey(const Key('boton_siguiente_guia')));
        await tester.pumpAndSettle();
        expect(find.textContaining('PASO ${i + 1} DE 4'), findsOneWidget);
        expect(find.text(pasosGuia[i].titulo), findsOneWidget);
      }
      expect(find.text('Empezar a practicar'), findsOneWidget);

      await tester.tap(find.byKey(const Key('boton_siguiente_guia')));
      await tester.pumpAndSettle();

      expect(find.text('Practicar hoy'), findsOneWidget);
      expect(await _guiaVista(tester), isTrue);
    },
  );

  testWidgets('se puede omitir con un solo toque y queda recordado', (
    tester,
  ) async {
    await _montar(tester, _conOnboarding());

    await tester.tap(find.byKey(const Key('boton_omitir_guia')));
    await tester.pumpAndSettle();

    expect(find.text('Practicar hoy'), findsOneWidget);
    expect(await _guiaVista(tester), isTrue);
  });

  testWidgets('si ya la vio, la app abre directo en el inicio', (tester) async {
    await _montar(tester, _conOnboarding(guiaVista: true));

    expect(find.text('Practicar hoy'), findsOneWidget);
    expect(find.text('Cómo funciona Prepion'), findsNothing);
  });

  testWidgets(
    'el botón ? del inicio reabre la guía y cerrarla vuelve al inicio sin tocar la marca',
    (tester) async {
      await _montar(tester, _conOnboarding(guiaVista: true), ruta: '/inicio');

      await tester.tap(find.byKey(const Key('boton_ayuda')));
      await tester.pumpAndSettle();
      expect(find.text('Cómo funciona Prepion'), findsOneWidget);
      expect(find.text('Cerrar'), findsOneWidget); // reabrirla no es "omitir"

      await tester.tap(find.byKey(const Key('boton_omitir_guia')));
      await tester.pumpAndSettle();

      expect(find.text('Practicar hoy'), findsOneWidget);
      expect(await _guiaVista(tester), isTrue);
    },
  );

  testWidgets(
    'desde Ajustes también se puede abrir y en la última tarjeta dice Entendido',
    (tester) async {
      await _montar(tester, _conOnboarding(guiaVista: true), ruta: '/ajustes');

      await tester.ensureVisible(find.byKey(const Key('boton_guia_uso')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('boton_guia_uso')));
      await tester.pumpAndSettle();
      expect(find.text(pasosGuia.first.titulo), findsOneWidget);

      for (var i = 1; i < pasosGuia.length; i++) {
        await tester.tap(find.byKey(const Key('boton_siguiente_guia')));
        await tester.pumpAndSettle();
      }
      expect(find.text('Entendido'), findsOneWidget);
      await tester.tap(find.text('Entendido'));
      await tester.pumpAndSettle();

      expect(find.text('Ajustes de estudio'), findsOneWidget);
    },
  );

  testWidgets(
    'con la letra al 200 % el texto de cada tarjeta se desplaza sin desbordarse',
    (tester) async {
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      await _montar(tester, _conOnboarding());

      for (var i = 0; i < pasosGuia.length; i++) {
        expect(tester.takeException(), isNull);
        if (i < pasosGuia.length - 1) {
          await tester.tap(find.byKey(const Key('boton_siguiente_guia')));
          await tester.pumpAndSettle();
        }
      }
    },
  );
}
