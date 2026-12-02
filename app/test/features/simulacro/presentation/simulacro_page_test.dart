import 'dart:math';

import 'package:dio/dio.dart';
import 'package:drift/drift.dart';
import 'package:drift/native.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:prepion/app/theme.dart';
import 'package:prepion/features/practica/data/banco_local_service.dart';
import 'package:prepion/features/practica/presentation/providers/sesion_practica.dart';
import 'package:prepion/features/simulacro/data/simulacro_repositorio.dart';
import 'package:prepion/features/simulacro/domain/simulacro.dart';
import 'package:prepion/features/simulacro/presentation/pages/simulacro_page.dart';
import 'package:prepion/features/simulacro/presentation/providers/simulacro_provider.dart';
import 'package:prepion/features/sincronizacion/data/sincronizacion_repositorio.dart';
import 'package:prepion/features/sincronizacion/data/sincronizacion_service.dart';
import 'package:prepion/shared/database/app_database.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Reloj que el test mueve a mano: el examen mide el tiempo contra él.
class _Reloj {
  DateTime ahora = DateTime.utc(2026, 12, 1, 12);
  void avanzar(Duration d) => ahora = ahora.add(d);
}

late AppDatabase _db;
late _Reloj _reloj;
late List<String> _envios;

Future<void> _sembrar(AppDatabase db, {int porMateria = 2}) async {
  await db
      .into(db.examenes)
      .insert(
        ExamenesCompanion.insert(
          id: 'e1',
          gestion: '2-2026',
          tipo: '1op',
          archivo: 'x',
        ),
      );
  var n = 0;
  for (final (id, materia) in [
    ('t1', 'Aritmética-Álgebra'),
    ('t2', 'Física'),
    ('t3', 'Química'),
    ('t4', 'Biología'),
  ]) {
    await db
        .into(db.temas)
        .insert(
          TemasCompanion.insert(id: id, materia: materia, nombre: 'Tema $id'),
        );
    for (var i = 0; i < porMateria; i++) {
      n++;
      await db
          .into(db.preguntas)
          .insert(
            PreguntasCompanion.insert(
              id: 'p$n',
              examenId: 'e1',
              codigo: 'Q$n',
              temaId: Value(id),
              enunciado: 'Enunciado $materia $i',
              opciones: const ['uno', 'dos', 'tres'],
              respuesta: 'A',
              explicacion: 'Porque $n',
              fuente: 'Fuente',
            ),
          );
    }
  }
}

Future<SincronizacionService> _servicioSinRed(Ref ref) async {
  SharedPreferences.setMockInitialValues(<String, Object>{});
  final dio = Dio(BaseOptions(baseUrl: 'http://test.local/api'));
  dio.interceptors.add(
    InterceptorsWrapper(
      onRequest: (opciones, handler) {
        _envios.add(opciones.path);
        handler.reject(
          DioException(
            requestOptions: opciones,
            type: DioExceptionType.connectionError,
          ),
        );
      },
    ),
  );
  return SincronizacionService(
    clienteApi: dio,
    repositorio: SincronizacionRepositorio(_db),
    bancoLocalService: BancoLocalService(_db, () async => '{}'),
    almacenamiento: await SharedPreferences.getInstance(),
    simulacros: SimulacroRepositorio(_db),
  );
}

Future<void> _montar(
  WidgetTester tester, {
  ModoSimulacro modo = ModoSimulacro.rapido,
}) async {
  tester.view.physicalSize = const Size(800, 2400);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        appDatabaseProvider.overrideWithValue(_db),
        relojProvider.overrideWithValue(() => _reloj.ahora),
        azarSimulacroProvider.overrideWithValue(Random(3)),
        generadorDeIdProvider.overrideWithValue(() => 'simulacro-1'),
        sincronizacionServiceProvider.overrideWith(_servicioSinRed),
      ],
      child: MaterialApp(
        theme: crearTemaPrepion(),
        home: SimulacroPage(modo: modo),
      ),
    ),
  );
  await tester.pumpAndSettle();
}

/// Cierra el árbol: el cronómetro se cancela al destruirse el contenedor.
Future<void> _cerrar(WidgetTester tester) =>
    tester.pumpWidget(const SizedBox.shrink());

Future<void> _tocar(WidgetTester tester, Finder f) async {
  await tester.ensureVisible(f);
  await tester.tap(f);
  await tester.pumpAndSettle();
}

void main() {
  setUp(() {
    _db = AppDatabase(NativeDatabase.memory());
    _reloj = _Reloj();
    _envios = [];
  });

  tearDown(() => _db.close());

  testWidgets('arma el examen con cronómetro y sin revelar la respuesta', (
    tester,
  ) async {
    await tester.runAsync(() => _sembrar(_db));
    await _montar(tester);

    expect(find.text('Pregunta 1 de 8'), findsOneWidget);
    expect(find.text('45:00'), findsOneWidget);

    await _tocar(tester, find.text('A) uno'));

    expect(find.byIcon(Icons.radio_button_checked_rounded), findsOneWidget);
    expect(
      find.byIcon(Icons.check_circle_rounded),
      findsNothing,
    ); // nada revela la correcta
    expect(find.text('Dejar en blanco'), findsOneWidget);
    await _cerrar(tester);
  });

  testWidgets(
    'el cronómetro baja con el reloj y avisa cuando quedan 5 minutos',
    (tester) async {
      await tester.runAsync(() => _sembrar(_db));
      await _montar(tester);

      _reloj.avanzar(const Duration(minutes: 10, seconds: 30));
      await tester.pump(const Duration(seconds: 1));
      expect(find.text('34:30'), findsOneWidget);

      _reloj.avanzar(const Duration(minutes: 30));
      await tester.pump(const Duration(seconds: 1));
      expect(find.text('04:30'), findsOneWidget);
      await _cerrar(tester);
    },
  );

  testWidgets(
    'se puede cambiar de respuesta, dejarla en blanco y volver atrás',
    (tester) async {
      await tester.runAsync(() => _sembrar(_db));
      await _montar(tester);

      await _tocar(tester, find.text('A) uno'));
      await _tocar(tester, find.text('B) dos'));
      expect(find.byIcon(Icons.radio_button_checked_rounded), findsOneWidget);

      await _tocar(tester, find.byKey(const Key('boton_siguiente')));
      expect(find.text('Pregunta 2 de 8'), findsOneWidget);
      expect(find.byIcon(Icons.radio_button_checked_rounded), findsNothing);

      await _tocar(tester, find.byKey(const Key('boton_anterior')));
      expect(find.text('Pregunta 1 de 8'), findsOneWidget);
      expect(
        find.byIcon(Icons.radio_button_checked_rounded),
        findsOneWidget,
      ); // conserva lo marcado

      await _tocar(tester, find.text('Dejar en blanco'));
      expect(find.byIcon(Icons.radio_button_checked_rounded), findsNothing);
      await _cerrar(tester);
    },
  );

  testWidgets(
    'el navegador muestra respondidas y marcadas y salta a la pregunta',
    (tester) async {
      await tester.runAsync(() => _sembrar(_db));
      await _montar(tester);
      await _tocar(tester, find.text('A) uno'));
      await _tocar(tester, find.byKey(const Key('boton_marcar')));
      expect(find.byIcon(Icons.flag_rounded), findsOneWidget);

      await _tocar(tester, find.byKey(const Key('boton_navegador')));
      expect(find.text('Respondidas 1 de 8 · marcadas 1'), findsOneWidget);
      await _tocar(tester, find.byKey(const Key('casilla_5')));

      expect(find.text('Pregunta 5 de 8'), findsOneWidget);
      await _tocar(tester, find.byKey(const Key('boton_marcar')));
      await _tocar(
        tester,
        find.byKey(const Key('boton_marcar')),
      ); // quitar la marca
      await _cerrar(tester);
    },
  );

  testWidgets('entregar pide confirmación con lo que falta y muestra la nota', (
    tester,
  ) async {
    await tester.runAsync(() => _sembrar(_db));
    await _montar(tester);
    await _tocar(tester, find.text('A) uno')); // 1 correcta de 8 → 13

    for (var i = 0; i < 7; i++) {
      await _tocar(tester, find.byKey(const Key('boton_siguiente')));
    }
    await _tocar(tester, find.byKey(const Key('boton_entregar')));
    expect(find.textContaining('Sin responder: 7'), findsOneWidget);

    await _tocar(tester, find.text('Seguir revisando'));
    expect(find.text('Pregunta 8 de 8'), findsOneWidget); // no entregó

    _reloj.avanzar(const Duration(minutes: 20));
    await _tocar(tester, find.byKey(const Key('boton_entregar')));
    await _tocar(tester, find.byKey(const Key('confirmar_entrega')));

    expect(find.text('13 / 100'), findsOneWidget);
    expect(find.text('Aún por reforzar'), findsOneWidget);
    expect(find.text('1 de 8 correctas · tiempo 20:00'), findsOneWidget);
    expect(find.byKey(const Key('aviso_entrega_automatica')), findsNothing);
    await _cerrar(tester);
  });

  testWidgets(
    'aprobar muestra el veredicto, el desglose y la revisión con explicaciones',
    (tester) async {
      await tester.runAsync(() => _sembrar(_db, porMateria: 1));
      await _montar(tester); // 4 preguntas
      for (var i = 0; i < 3; i++) {
        await _tocar(tester, find.text('A) uno'));
        await _tocar(tester, find.byKey(const Key('boton_siguiente')));
      }
      await _tocar(tester, find.text('B) dos')); // la última, mal
      await _tocar(tester, find.byKey(const Key('boton_entregar')));
      await _tocar(tester, find.byKey(const Key('confirmar_entrega')));

      expect(find.text('75 / 100'), findsOneWidget);
      expect(find.text('Aprobado (mínimo 51)'), findsOneWidget);
      expect(find.text('Matemáticas'), findsOneWidget);
      expect(find.text('3 de 4 correctas · tiempo 00:00'), findsOneWidget);

      await _tocar(tester, find.byKey(const Key('revision_4')));
      expect(find.text('Porque 4'), findsOneWidget);
      expect(find.text('Incorrecta'), findsOneWidget);
      await _cerrar(tester);
    },
  );

  testWidgets(
    'al agotarse el tiempo entrega sola sin perder lo marcado y lo guarda',
    (tester) async {
      await tester.runAsync(() => _sembrar(_db, porMateria: 1));
      await _montar(tester);
      await _tocar(tester, find.text('A) uno'));
      await _tocar(tester, find.byKey(const Key('boton_siguiente')));
      await _tocar(tester, find.text('A) uno'));

      _reloj.avanzar(const Duration(minutes: 46));
      await tester.pump(const Duration(seconds: 1));
      await tester.pumpAndSettle();

      expect(find.byKey(const Key('aviso_entrega_automatica')), findsOneWidget);
      expect(
        find.text('50 / 100'),
        findsOneWidget,
      ); // 2 de 4: no se perdió nada
      expect(
        find.text('2 de 4 correctas · tiempo 45:00'),
        findsOneWidget,
      ); // tope del límite

      final guardado = await tester.runAsync(
        () => SimulacroRepositorio(_db).historial(),
      );
      expect(guardado, hasLength(1));
      expect(guardado!.single.idSimulacro, 'simulacro-1');
      expect(guardado.single.entregaAutomatica, isTrue);
      expect(guardado.single.puntaje, 50);
      expect(guardado.single.tiempoMs, 45 * 60 * 1000);
      await tester.pump(
        const Duration(seconds: 5),
      ); // un tic más no cambia nada
      expect(find.text('50 / 100'), findsOneWidget);
      await _cerrar(tester);
    },
  );

  testWidgets(
    'con el simulacro entregado se intenta enviar y, sin red, queda pendiente',
    (tester) async {
      await tester.runAsync(() => _sembrar(_db, porMateria: 1));
      await _montar(tester);
      await _tocar(tester, find.byKey(const Key('boton_navegador')));
      await _tocar(tester, find.byKey(const Key('casilla_4')));
      await _tocar(tester, find.byKey(const Key('boton_entregar')));
      await _tocar(tester, find.byKey(const Key('confirmar_entrega')));
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 50)),
      );

      expect(_envios, ['/simulacros']);
      final pendientes = await tester.runAsync(
        () => SimulacroRepositorio(_db).pendientesDeSincronizar(),
      );
      expect(pendientes, hasLength(1));
      await _cerrar(tester);
    },
  );

  testWidgets('salir pide confirmación y no guarda el intento', (tester) async {
    await tester.runAsync(() => _sembrar(_db));
    await _montar(tester);

    await _tocar(tester, find.byTooltip('Salir del simulacro'));
    expect(find.text('¿Salir del simulacro?'), findsOneWidget);
    await _tocar(tester, find.text('Seguir'));
    expect(find.text('Pregunta 1 de 8'), findsOneWidget);

    await _tocar(tester, find.byTooltip('Salir del simulacro'));
    await _tocar(tester, find.byKey(const Key('confirmar_salida')));
    final historial = await tester.runAsync(
      () => SimulacroRepositorio(_db).historial(),
    );
    expect(historial, isEmpty);
    await _cerrar(tester);
  });

  testWidgets('sin preguntas en el banco lo explica', (tester) async {
    await _montar(tester);

    expect(find.textContaining('Todavía no hay preguntas'), findsOneWidget);
    await _cerrar(tester);
  });

  testWidgets('el modo completo da 90 minutos', (tester) async {
    await tester.runAsync(() => _sembrar(_db, porMateria: 5));
    await _montar(tester, modo: ModoSimulacro.completo);

    expect(find.text('Pregunta 1 de 20'), findsOneWidget);
    expect(find.text('1:30:00'), findsOneWidget);
    await _cerrar(tester);
  });
}
