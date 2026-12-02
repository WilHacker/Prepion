import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:prepion/features/reportes/data/mis_reportes_repositorio.dart';
import 'package:prepion/features/reportes/domain/reporte_enviado.dart';
import 'package:shared_preferences/shared_preferences.dart';

Map<String, Object?> _reporte(String id, String estado, {String? nota}) => {
  'id': id,
  'preguntaId': 'p-$id',
  'motivo': 'respuesta_incorrecta',
  'estado': estado,
  'nota': nota,
  'creadoEn': '2026-11-30T15:00:00Z',
};

void main() {
  late SharedPreferences prefs;
  late DateTime ahora;
  var llamadas = 0;

  Dio dioQue(void Function(RequestOptions, RequestInterceptorHandler) f) {
    final dio = Dio(BaseOptions(baseUrl: 'http://test.local/api'));
    dio.interceptors.add(InterceptorsWrapper(onRequest: f));
    return dio;
  }

  Dio dioCon(Object? datos) => dioQue((opciones, handler) {
    llamadas++;
    expect(opciones.path, '/reportes/mios');
    handler.resolve(
      Response<Object?>(requestOptions: opciones, statusCode: 200, data: datos),
    );
  });

  Dio dioSinRed() => dioQue((opciones, handler) {
    llamadas++;
    handler.reject(
      DioException(
        requestOptions: opciones,
        type: DioExceptionType.connectionError,
      ),
    );
  });

  MisReportesRepositorio repo(Dio dio) =>
      MisReportesRepositorio(dio, prefs, ahora: () => ahora);

  setUp(() async {
    llamadas = 0;
    ahora = DateTime.utc(2026, 11, 30, 15, 20);
    SharedPreferences.setMockInitialValues(<String, Object>{});
    prefs = await SharedPreferences.getInstance();
  });

  test('interpreta el estado de cada reporte', () async {
    final datos = [
      _reporte('1', 'pendiente'),
      _reporte('2', 'resuelto', nota: 'Ya se corrigió'),
      _reporte('3', 'descartado'),
      _reporte('4', 'algo-raro'),
    ];

    final obtenido = await repo(dioCon(datos)).obtener();

    expect(obtenido.desdeCache, isFalse);
    expect(obtenido.reportes.map((r) => r.estado.etiqueta), [
      'Pendiente',
      'Corregida',
      'Descartada',
      'Pendiente', // un estado desconocido se trata como pendiente
    ]);
    expect(obtenido.reportes[1].nota, 'Ya se corrigió');
    expect(obtenido.reportes.first.motivoLegible, 'Respuesta incorrecta');
  });

  test('sin conexión muestra la última lista guardada', () async {
    await repo(dioCon([_reporte('1', 'resuelto')])).obtener();
    ahora = DateTime.utc(2026, 12, 1);

    final obtenido = await repo(dioSinRed()).obtener();

    expect(obtenido.desdeCache, isTrue);
    expect(obtenido.actualizadoEn, DateTime.utc(2026, 11, 30, 15, 20));
    expect(obtenido.reportes.single.estado, EstadoReporte.resuelto);
  });

  test(
    'sin conexión y sin nada guardado avisa que hace falta internet',
    () async {
      expect(
        () => repo(dioSinRed()).obtener(),
        throwsA(isA<ReportesNoDisponiblesError>()),
      );
    },
  );

  test('una lista guardada dañada se trata como si no hubiera', () async {
    await prefs.setString(claveCacheMisReportes, '{roto');

    expect(
      () => repo(dioSinRed()).obtener(),
      throwsA(isA<ReportesNoDisponiblesError>()),
    );
  });

  test('una respuesta vacía no se muestra ni se guarda', () async {
    await expectLater(
      repo(dioCon(null)).obtener(),
      throwsA(isA<ReportesNoDisponiblesError>()),
    );
    expect(prefs.getString(claveCacheMisReportes), isNull);
    expect(llamadas, 1);
  });

  test('un motivo desconocido se muestra tal cual', () {
    final reporte = ReporteEnviado.desdeJson({
      ..._reporte('1', 'pendiente'),
      'motivo': 'otra_cosa',
    });

    expect(reporte.motivoLegible, 'otra_cosa');
    expect(
      const ReportesNoDisponiblesError().toString(),
      contains('Conéctate'),
    );
  });
}
