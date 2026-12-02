import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:prepion/features/ranking/data/repositorio_ranking.dart';
import 'package:prepion/features/ranking/domain/ranking.dart';
import 'package:shared_preferences/shared_preferences.dart';

Map<String, Object?> _fila(int posicion, {bool esYo = false}) => {
  'posicion': posicion,
  'alias': 'Postulante #000$posicion',
  'puntaje': 40 - posicion,
  'rachaDias': 2,
  'precisionPorcentaje': 80,
  'totalRespondidas': 25,
  'esYo': esYo,
};

Map<String, Object?> _respuesta({String periodo = 'semanal'}) => {
  'periodo': periodo,
  'materia': null,
  'top': [_fila(1), _fila(2)],
  'miPosicion': _fila(4, esYo: true),
  'totalParticipantes': 4,
  'generadoEn': '2026-11-30T15:00:00Z',
};

void main() {
  late List<RequestOptions> pedidos;
  late DateTime ahora;
  late SharedPreferences prefs;

  Dio dioQue(
    Future<void> Function(RequestOptions, RequestInterceptorHandler) f,
  ) {
    final dio = Dio(BaseOptions(baseUrl: 'http://test.local/api'));
    dio.interceptors.add(InterceptorsWrapper(onRequest: f));
    return dio;
  }

  Dio dioConRespuesta(Object? datos, {String metodo = 'GET'}) => dioQue((
    opciones,
    handler,
  ) async {
    pedidos.add(opciones);
    handler.resolve(
      Response<Object?>(requestOptions: opciones, statusCode: 200, data: datos),
    );
  });

  Dio dioSinRed() => dioQue((opciones, handler) async {
    pedidos.add(opciones);
    handler.reject(
      DioException(
        requestOptions: opciones,
        type: DioExceptionType.connectionError,
      ),
    );
  });

  RepositorioRanking repositorio(Dio dio) =>
      RepositorioRanking(dio, prefs, ahora: () => ahora);

  setUp(() async {
    pedidos = [];
    ahora = DateTime.utc(2026, 11, 30, 15, 20);
    SharedPreferences.setMockInitialValues(<String, Object>{});
    prefs = await SharedPreferences.getInstance();
  });

  test('pide el ranking con periodo y materia y lo interpreta', () async {
    final repo = repositorio(dioConRespuesta(_respuesta()));

    final obtenido = await repo.obtener(
      PeriodoRanking.semanal,
      materia: 'Física',
    );

    expect(pedidos.single.path, '/ranking');
    expect(pedidos.single.queryParameters, {
      'periodo': 'semanal',
      'materia': 'Física',
    });
    expect(obtenido.desdeCache, isFalse);
    expect(obtenido.actualizadoEn, ahora);
    expect(obtenido.ranking.top.map((f) => f.posicion), [1, 2]);
    expect(obtenido.ranking.miPosicion!.posicion, 4);
    expect(obtenido.ranking.miPosicion!.esYo, isTrue);
    expect(obtenido.ranking.totalParticipantes, 4);
  });

  test('sin materia no manda el filtro', () async {
    await repositorio(dioConRespuesta(_respuesta()))
        .obtener(PeriodoRanking.general);

    expect(pedidos.single.queryParameters, {'periodo': 'general'});
  });

  test(
    'sin conexión muestra el último ranking guardado con su fecha',
    () async {
      await repositorio(dioConRespuesta(_respuesta()))
          .obtener(PeriodoRanking.semanal);
      ahora = DateTime.utc(2026, 12, 1);

      final obtenido = await repositorio(dioSinRed())
          .obtener(PeriodoRanking.semanal);

      expect(obtenido.desdeCache, isTrue);
      expect(obtenido.actualizadoEn, DateTime.utc(2026, 11, 30, 15, 20));
      expect(obtenido.ranking.miPosicion!.posicion, 4);
    },
  );

  test('cada periodo y materia guarda su propio ranking', () async {
    await repositorio(dioConRespuesta(_respuesta()))
        .obtener(PeriodoRanking.semanal);

    expect(
      () => repositorio(dioSinRed()).obtener(PeriodoRanking.general),
      throwsA(isA<RankingNoDisponibleError>()),
    );
    expect(
      () =>
          repositorio(dioSinRed())
              .obtener(PeriodoRanking.semanal, materia: 'Física'),
      throwsA(isA<RankingNoDisponibleError>()),
    );
  });

  test(
    'sin conexión y sin nada guardado avisa que hace falta internet',
    () async {
      expect(
        () => repositorio(dioSinRed()).obtener(PeriodoRanking.semanal),
        throwsA(
          isA<RankingNoDisponibleError>().having(
            (e) => e.toString(),
            'mensaje',
            contains('Conéctate a internet'),
          ),
        ),
      );
    },
  );

  test('un guardado dañado se trata como si no hubiera', () async {
    await prefs.setString(
      RepositorioRanking.claveCache(PeriodoRanking.semanal, null),
      '{no es json',
    );

    expect(
      () => repositorio(dioSinRed()).obtener(PeriodoRanking.semanal),
      throwsA(isA<RankingNoDisponibleError>()),
    );
  });

  test('un error del servidor también cae al guardado', () async {
    await repositorio(dioConRespuesta(_respuesta()))
        .obtener(PeriodoRanking.semanal);
    final dio = dioQue((opciones, handler) async {
      handler.reject(
        DioException(
          requestOptions: opciones,
          type: DioExceptionType.badResponse,
          response: Response<void>(requestOptions: opciones, statusCode: 500),
        ),
      );
    });

    expect(
      (await repositorio(dio).obtener(PeriodoRanking.semanal)).desdeCache,
      isTrue,
    );
  });

  test('una respuesta vacía no se guarda ni se muestra', () async {
    expect(
      () => repositorio(dioConRespuesta(null)).obtener(PeriodoRanking.semanal),
      throwsA(isA<RankingNoDisponibleError>()),
    );
  });

  test('sin posición propia el campo queda en null', () async {
    final datos = {..._respuesta(), 'miPosicion': null};

    final obtenido = await repositorio(dioConRespuesta(datos))
        .obtener(PeriodoRanking.general);

    expect(obtenido.ranking.miPosicion, isNull);
  });

  test('lee y cambia el alias', () async {
    final dio = dioConRespuesta({'alias': 'Willi', 'etiquetaPublica': 'Willi'});
    final repo = repositorio(dio);

    final actual = await repo.obtenerAlias();
    final nuevo = await repo.cambiarAlias('Willi');

    expect(actual.alias, 'Willi');
    expect(nuevo.etiquetaPublica, 'Willi');
    expect(pedidos.map((p) => '${p.method} ${p.path}'), [
      'GET /cuentas/alias',
      'PATCH /cuentas/alias',
    ]);
    expect(pedidos.last.data, {'alias': 'Willi'});
  });
}
