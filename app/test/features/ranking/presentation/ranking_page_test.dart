import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:prepion/app/theme.dart';
import 'package:prepion/features/practica/domain/catalogo.dart';
import 'package:prepion/features/practica/presentation/providers/catalogo_provider.dart';
import 'package:prepion/features/ranking/data/repositorio_ranking.dart';
import 'package:prepion/features/ranking/domain/ranking.dart';
import 'package:prepion/features/ranking/presentation/pages/ranking_page.dart';
import 'package:prepion/features/ranking/presentation/providers/ranking_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

FilaRanking _fila(int posicion, {bool esYo = false, String? alias}) =>
    FilaRanking(
      posicion: posicion,
      alias: alias ?? 'Postulante #000$posicion',
      puntaje: 50 - posicion,
      rachaDias: 3,
      precisionPorcentaje: 85,
      totalRespondidas: 30,
      esYo: esYo,
    );

RankingObtenido _obtenido({
  FilaRanking? propia,
  List<FilaRanking>? top,
  bool desdeCache = false,
}) => RankingObtenido(
  ranking: Ranking(
    periodo: PeriodoRanking.semanal,
    materia: null,
    top: top ?? [_fila(1), _fila(2)],
    miPosicion: propia,
    totalParticipantes: 7,
  ),
  actualizadoEn: DateTime(2026, 11, 30, 15, 20),
  desdeCache: desdeCache,
);

Future<List<FiltroRanking>> _montar(
  WidgetTester tester,
  Future<RankingObtenido> Function(FiltroRanking) cargar, {
  List<Override> extra = const [],
}) async {
  final filtros = <FiltroRanking>[];
  tester.view.physicalSize = const Size(800, 2400);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        rankingProvider.overrideWith((ref, filtro) {
          filtros.add(filtro);
          return cargar(filtro);
        }),
        catalogoMateriasProvider.overrideWith(
          (ref) => Stream.value(const [
            ResumenMateria(
              nombre: 'Física',
              cantidadPreguntas: 5,
              cantidadTemas: 2,
            ),
          ]),
        ),
        ...extra,
      ],
      child: MaterialApp(theme: crearTemaPrepion(), home: const RankingPage()),
    ),
  );
  await tester.pumpAndSettle();
  return filtros;
}

RepositorioRanking _repositorioQue(
  SharedPreferences prefs,
  Future<void> Function(RequestOptions, RequestInterceptorHandler) f,
) {
  final dio = Dio(BaseOptions(baseUrl: 'http://test.local/api'));
  dio.interceptors.add(InterceptorsWrapper(onRequest: f));
  return RepositorioRanking(dio, prefs);
}

void main() {
  testWidgets('muestra el top y destaca la posición propia', (tester) async {
    await _montar(
      tester,
      (_) async => _obtenido(propia: _fila(4, esYo: true, alias: 'Willi')),
    );

    expect(find.text('Mejores postulantes'), findsOneWidget);
    expect(find.text('Postulante #0001'), findsOneWidget);
    expect(find.byKey(const Key('tarjeta_mi_posicion')), findsOneWidget);
    expect(find.text('#4'), findsOneWidget);
    expect(find.text('Willi'), findsOneWidget);
    expect(find.byKey(const Key('aviso_sin_conexion')), findsNothing);
    expect(find.textContaining('7 participantes'), findsOneWidget);
  });

  testWidgets('invita a sumar puntos si aún no está en el ranking', (
    tester,
  ) async {
    await _montar(tester, (_) async => _obtenido());

    expect(find.textContaining('Aún no apareces'), findsOneWidget);
    expect(find.byKey(const Key('boton_editar_alias')), findsOneWidget);
  });

  testWidgets('marca con "(tú)" su fila dentro del top', (tester) async {
    await _montar(
      tester,
      (_) async =>
          _obtenido(propia: _fila(1, esYo: true), top: [_fila(1, esYo: true)]),
    );

    expect(find.text('Postulante #0001 (tú)'), findsOneWidget);
  });

  testWidgets('avisa con la fecha cuando muestra el ranking guardado', (
    tester,
  ) async {
    await _montar(tester, (_) async => _obtenido(desdeCache: true));

    expect(find.byKey(const Key('aviso_sin_conexion')), findsOneWidget);
    expect(find.textContaining('30/11 15:20'), findsWidgets);
  });

  testWidgets('sin conexión ni guardado explica qué hacer y deja reintentar', (
    tester,
  ) async {
    var intentos = 0;
    await _montar(tester, (_) async {
      intentos++;
      throw const RankingNoDisponibleError();
    });

    expect(find.textContaining('Conéctate a internet'), findsOneWidget);
    await tester.tap(find.text('Reintentar'));
    await tester.pumpAndSettle();
    expect(intentos, 2);
  });

  testWidgets('cualquier otro error muestra un mensaje general', (
    tester,
  ) async {
    await _montar(tester, (_) async => throw StateError('falla'));

    expect(find.text('No se pudo cargar el ranking.'), findsOneWidget);
  });

  testWidgets(
    'cambiar el periodo y la materia vuelve a consultar con ese filtro',
    (tester) async {
      final filtros = await _montar(tester, (_) async => _obtenido());

      await tester.tap(find.text('General'));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('selector_materia')));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Física').last);
      await tester.pumpAndSettle();

      expect(filtros.first, (periodo: PeriodoRanking.semanal, materia: null));
      expect(filtros.last, (
        periodo: PeriodoRanking.general,
        materia: 'Física',
      ));
    },
  );

  testWidgets('sin posiciones en el periodo lo dice', (tester) async {
    await _montar(tester, (_) async => _obtenido(top: const []));

    expect(
      find.text('Todavía nadie suma puntos en este periodo.'),
      findsOneWidget,
    );
  });

  testWidgets('guarda el alias nuevo y vuelve a cargar el ranking', (
    tester,
  ) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    final prefs = await SharedPreferences.getInstance();
    final enviados = <Object?>[];
    final repo = _repositorioQue(prefs, (opciones, handler) async {
      enviados.add(opciones.data);
      handler.resolve(
        Response<Map<String, Object?>>(
          requestOptions: opciones,
          statusCode: 200,
          data: {'alias': 'Willi Fuerte', 'etiquetaPublica': 'Willi Fuerte'},
        ),
      );
    });
    var cargas = 0;
    await _montar(tester, (_) async {
      cargas++;
      return _obtenido();
    }, extra: [repositorioRankingProvider.overrideWith((ref) async => repo)]);

    await tester.tap(find.byKey(const Key('boton_editar_alias')));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byKey(const Key('campo_alias')),
      ' Willi Fuerte ',
    );
    await tester.tap(find.byKey(const Key('guardar_alias')));
    await tester.pumpAndSettle();

    expect(enviados, [
      {'alias': 'Willi Fuerte'},
    ]);
    expect(find.text('Alias actualizado.'), findsOneWidget);
    expect(cargas, 2);
  });

  testWidgets('cancelar el diálogo no cambia nada', (tester) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    final prefs = await SharedPreferences.getInstance();
    var pedidos = 0;
    final repo = _repositorioQue(prefs, (opciones, handler) async {
      pedidos++;
      handler.next(opciones);
    });
    await _montar(
      tester,
      (_) async => _obtenido(),
      extra: [repositorioRankingProvider.overrideWith((ref) async => repo)],
    );

    await tester.tap(find.byKey(const Key('boton_editar_alias')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Cancelar'));
    await tester.pumpAndSettle();

    expect(pedidos, 0);
  });

  testWidgets('sin conexión avisa que cambiar el alias necesita internet', (
    tester,
  ) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    final prefs = await SharedPreferences.getInstance();
    final repo = _repositorioQue(prefs, (opciones, handler) async {
      handler.reject(
        DioException(
          requestOptions: opciones,
          type: DioExceptionType.connectionError,
        ),
      );
    });
    await _montar(
      tester,
      (_) async => _obtenido(),
      extra: [repositorioRankingProvider.overrideWith((ref) async => repo)],
    );

    await tester.tap(find.byKey(const Key('boton_editar_alias')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('campo_alias')), 'Willi');
    await tester.tap(find.byKey(const Key('guardar_alias')));
    await tester.pumpAndSettle();

    expect(
      find.text('Necesitas conexión para cambiar tu alias.'),
      findsOneWidget,
    );
  });

  testWidgets('muestra el motivo cuando el servidor rechaza el alias', (
    tester,
  ) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    final prefs = await SharedPreferences.getInstance();
    final repo = _repositorioQue(prefs, (opciones, handler) async {
      handler.reject(
        DioException(
          requestOptions: opciones,
          type: DioExceptionType.badResponse,
          response: Response<Map<String, Object?>>(
            requestOptions: opciones,
            statusCode: 422,
            data: {'detail': 'El alias debe tener de 3 a 24 caracteres.'},
          ),
        ),
      );
    });
    await _montar(
      tester,
      (_) async => _obtenido(),
      extra: [repositorioRankingProvider.overrideWith((ref) async => repo)],
    );

    await tester.tap(find.byKey(const Key('boton_editar_alias')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('campo_alias')), 'ab');
    await tester.tap(find.byKey(const Key('guardar_alias')));
    await tester.pumpAndSettle();

    expect(find.textContaining('de 3 a 24 caracteres'), findsOneWidget);
  });
}
