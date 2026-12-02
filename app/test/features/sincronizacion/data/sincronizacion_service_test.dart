import 'dart:io';

import 'package:dio/dio.dart';
import 'package:drift/drift.dart' show Value;
import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:prepion/features/practica/data/banco_local_service.dart';
import 'package:prepion/features/practica/data/imagenes_cache_service.dart';
import 'package:prepion/features/reportes/data/mis_reportes_repositorio.dart';
import 'package:prepion/features/simulacro/data/simulacro_repositorio.dart';
import 'package:prepion/features/simulacro/domain/simulacro.dart';
import 'package:prepion/features/sincronizacion/data/sincronizacion_repositorio.dart';
import 'package:prepion/features/sincronizacion/data/sincronizacion_service.dart';
import 'package:prepion/shared/database/app_database.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late AppDatabase db;
  late SincronizacionRepositorio repo;
  late BancoLocalService bancoService;
  late Dio dio;

  setUp(() async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    db = AppDatabase(NativeDatabase.memory());
    repo = SincronizacionRepositorio(db);
    bancoService = BancoLocalService(db, () async => '{}');
    dio = Dio(BaseOptions(baseUrl: 'http://test.local/api'));

    // Insertar examen y pregunta para cumplir integridad referencial
    await db
        .into(db.examenes)
        .insert(
          ExamenesCompanion.insert(
            id: 'ex1',
            gestion: '2-2026',
            tipo: '1op',
            archivo: 'x',
          ),
        );
    await db
        .into(db.preguntas)
        .insert(
          PreguntasCompanion.insert(
            id: 'p1',
            examenId: 'ex1',
            codigo: 'MAT-01',
            enunciado: '¿2+2?',
            opciones: ['3', '4'],
            respuesta: 'B',
            explicacion: '4',
            fuente: 'oficial',
          ),
        );
  });

  tearDown(() => db.close());

  test(
    'sincroniza respuestas satisfactoriamente cuando el servidor responde 200',
    () async {
      final prefs = await SharedPreferences.getInstance();
      final ahora = DateTime.now();
      await db
          .into(db.colaSincronizacion)
          .insert(
            ColaSincronizacionCompanion.insert(
              idEvento: 'ev1',
              preguntaId: 'p1',
              esCorrecta: true,
              tiempoMs: 1500,
              respondidaEn: ahora,
              creadoEn: ahora,
              actualizadoEn: ahora,
            ),
          );

      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) {
            if (options.path == '/sincronizacion/lote') {
              return handler.resolve(
                Response(
                  requestOptions: options,
                  statusCode: 200,
                  data: {'recibidos': 1, 'insertados': 1, 'duplicados': 0},
                ),
              );
            }
            handler.next(options);
          },
        ),
      );

      final service = SincronizacionService(
        clienteApi: dio,
        repositorio: repo,
        bancoLocalService: bancoService,
        almacenamiento: prefs,
      );

      final enviados = await service.sincronizarRespuestas();
      expect(enviados, 1);

      final pendientes = await repo.obtenerPendientes();
      expect(pendientes, isEmpty);
    },
  );

  test(
    'silencia errores de red y marca intentos fallidos sin lanzar excepciones',
    () async {
      final prefs = await SharedPreferences.getInstance();
      final ahora = DateTime.now();
      await db
          .into(db.colaSincronizacion)
          .insert(
            ColaSincronizacionCompanion.insert(
              idEvento: 'ev1',
              preguntaId: 'p1',
              esCorrecta: true,
              tiempoMs: 1500,
              respondidaEn: ahora,
              creadoEn: ahora,
              actualizadoEn: ahora,
            ),
          );

      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) {
            return handler.reject(
              DioException(
                requestOptions: options,
                type: DioExceptionType.connectionTimeout,
              ),
            );
          },
        ),
      );

      final service = SincronizacionService(
        clienteApi: dio,
        repositorio: repo,
        bancoLocalService: bancoService,
        almacenamiento: prefs,
      );

      final enviados = await service.sincronizarRespuestas();
      expect(enviados, 0);

      final fila = await (db.select(
        db.colaSincronizacion,
      )..where((t) => t.idEvento.equals('ev1'))).getSingle();

      expect(fila.estado, 'fallido');
      expect(fila.intentos, 1);
    },
  );

  test('descarga nuevo banco cuando la versión remota es mayor', () async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setInt(claveVersionBancoLocal, 1);

    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) {
          if (options.path == '/preguntas/banco/actual') {
            return handler.resolve(
              Response(
                requestOptions: options,
                statusCode: 200,
                data: {
                  'version': 2,
                  'cantidad': 1,
                  'publicadaEn': '2026-11-22T00:00:00Z',
                },
              ),
            );
          }
          if (options.path == '/preguntas/banco/descargar/2') {
            return handler.resolve(
              Response(
                requestOptions: options,
                statusCode: 200,
                data: {
                  'version': 2,
                  'examenes': [
                    {
                      'id': 'ex2',
                      'gestion': '1-2026',
                      'tipo': '1op',
                      'archivo': 'f',
                    },
                  ],
                  'temas': [
                    {'id': 't1', 'materia': 'Matemáticas', 'nombre': 'Álgebra'},
                  ],
                  'preguntas': [
                    {
                      'id': 'p2',
                      'examenId': 'ex2',
                      'codigo': 'MAT-02',
                      'temaId': 't1',
                      'enunciado': '¿3+3?',
                      'opciones': ['5', '6'],
                      'respuesta': 'B',
                      'explicacion': '6',
                      'fuente': 'oficial',
                    },
                  ],
                },
              ),
            );
          }
          handler.next(options);
        },
      ),
    );

    final service = SincronizacionService(
      clienteApi: dio,
      repositorio: repo,
      bancoLocalService: bancoService,
      almacenamiento: prefs,
    );

    final actualizado = await service.sincronizarBancoSiHayNuevaVersion();
    expect(actualizado, isTrue);

    final versionFinal = prefs.getInt(claveVersionBancoLocal);
    expect(versionFinal, 2);
  });

  test(
    'baja las imágenes del banco que faltan, también sin banco nuevo',
    () async {
      final prefs = await SharedPreferences.getInstance();
      await (db.update(db.preguntas)..where((p) => p.id.equals('p1'))).write(
        const PreguntasCompanion(rutaImagen: Value('ex_A1_ab12cd34.png')),
      );
      final pedidos = <String>[];
      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) {
            pedidos.add(options.path);
            handler.resolve(
              Response<List<int>>(
                requestOptions: options,
                statusCode: 200,
                data: <int>[1, 2, 3],
              ),
            );
          },
        ),
      );
      final carpeta = await Directory.systemTemp.createTemp('sync_imagenes');
      addTearDown(() => carpeta.delete(recursive: true));
      final servicio = SincronizacionService(
        clienteApi: dio,
        repositorio: repo,
        bancoLocalService: bancoService,
        almacenamiento: prefs,
        imagenesCache: ImagenesCacheService(
          cliente: dio,
          carpeta: () async => carpeta,
        ),
      );

      final resultado = await servicio.sincronizarImagenes();

      expect(resultado.descargadas, 1);
      expect(pedidos, ['/preguntas/imagenes/ex_A1_ab12cd34.png']);
    },
  );

  test('sin servicio de imágenes no descarga nada', () async {
    final prefs = await SharedPreferences.getInstance();
    final servicio = SincronizacionService(
      clienteApi: dio,
      repositorio: repo,
      bancoLocalService: bancoService,
      almacenamiento: prefs,
    );

    expect((await servicio.sincronizarImagenes()).descargadas, 0);
  });

  test('guarda el estado de los reportes propios al sincronizar', () async {
    final prefs = await SharedPreferences.getInstance();
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) => handler.resolve(
          Response<List<Object?>>(
            requestOptions: options,
            statusCode: 200,
            data: [
              {
                'id': 'r1',
                'preguntaId': 'p1',
                'motivo': 'otro',
                'estado': 'resuelto',
                'nota': 'Corregida',
                'creadoEn': '2026-11-30T15:00:00Z',
              },
            ],
          ),
        ),
      ),
    );
    final servicio = SincronizacionService(
      clienteApi: dio,
      repositorio: repo,
      bancoLocalService: bancoService,
      almacenamiento: prefs,
      misReportes: MisReportesRepositorio(dio, prefs),
    );

    expect(await servicio.sincronizarEstadoDeReportes(), isTrue);
    expect(prefs.getString(claveCacheMisReportes), contains('Corregida'));
  });

  test(
    'sin red ni lista guardada la sincronización de reportes no falla',
    () async {
      final prefs = await SharedPreferences.getInstance();
      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) => handler.reject(
            DioException(
              requestOptions: options,
              type: DioExceptionType.connectionError,
            ),
          ),
        ),
      );
      final servicio = SincronizacionService(
        clienteApi: dio,
        repositorio: repo,
        bancoLocalService: bancoService,
        almacenamiento: prefs,
        misReportes: MisReportesRepositorio(dio, prefs),
      );

      expect(await servicio.sincronizarEstadoDeReportes(), isFalse);
    },
  );

  test('sin repositorio de reportes no sincroniza su estado', () async {
    final prefs = await SharedPreferences.getInstance();
    final servicio = SincronizacionService(
      clienteApi: dio,
      repositorio: repo,
      bancoLocalService: bancoService,
      almacenamiento: prefs,
    );

    expect(await servicio.sincronizarEstadoDeReportes(), isFalse);
  });

  group('simulacros', () {
    late SimulacroRepositorio simulacros;

    Future<void> guardar(String id, DateTime fin) => simulacros.guardar(
      idSimulacro: id,
      modo: ModoSimulacro.rapido,
      resultado: const ResultadoSimulacro(
        correctas: 6,
        total: 10,
        puntaje: 60,
        aprobado: true,
        porMateria: [
          ResultadoMateria(materia: 'Física', correctas: 6, total: 10),
        ],
      ),
      tiempo: const Duration(minutes: 30),
      entregaAutomatica: false,
      finalizadoEn: fin,
    );

    SincronizacionService servicio(SharedPreferences prefs) =>
        SincronizacionService(
          clienteApi: dio,
          repositorio: repo,
          bancoLocalService: bancoService,
          almacenamiento: prefs,
          simulacros: simulacros,
        );

    setUp(() => simulacros = SimulacroRepositorio(db));

    test('envía los pendientes en orden y los marca como enviados', () async {
      await guardar('b', DateTime.utc(2026, 12, 1));
      await guardar('a', DateTime.utc(2026, 11, 30));
      final cuerpos = <Object?>[];
      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) {
            expect(options.path, '/simulacros');
            cuerpos.add(options.data);
            handler.resolve(
              Response<Object?>(requestOptions: options, statusCode: 201),
            );
          },
        ),
      );

      final enviados = await servicio(await SharedPreferences.getInstance())
          .sincronizarSimulacros();

      expect(enviados, 2);
      expect(
        [for (final c in cuerpos) (c! as Map<String, Object?>)['idSimulacro']],
        ['a', 'b'],
      );
      expect(await simulacros.pendientesDeSincronizar(), isEmpty);
    });

    test('sin red se detiene y deja todo pendiente para la próxima', () async {
      await guardar('a', DateTime.utc(2026, 11, 30));
      await guardar('b', DateTime.utc(2026, 12, 1));
      var intentos = 0;
      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) {
            intentos++;
            handler.reject(
              DioException(
                requestOptions: options,
                type: DioExceptionType.connectionError,
              ),
            );
          },
        ),
      );

      final enviados = await servicio(await SharedPreferences.getInstance())
          .sincronizarSimulacros();

      expect(enviados, 0);
      expect(intentos, 1); // no insiste con el segundo
      expect(await simulacros.pendientesDeSincronizar(), hasLength(2));
    });

    test('si el servidor lo rechaza para siempre (422) no lo reintenta y sigue con el resto', () async {
      await guardar('malo', DateTime.utc(2026, 11, 30));
      await guardar('bueno', DateTime.utc(2026, 12, 1));
      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) {
            final id = (options.data as Map<String, Object?>)['idSimulacro'];
            if (id == 'malo') {
              return handler.reject(
                DioException(
                  requestOptions: options,
                  type: DioExceptionType.badResponse,
                  response: Response<void>(
                    requestOptions: options,
                    statusCode: 422,
                  ),
                ),
              );
            }
            handler.resolve(
              Response<Object?>(requestOptions: options, statusCode: 201),
            );
          },
        ),
      );

      final enviados = await servicio(await SharedPreferences.getInstance())
          .sincronizarSimulacros();

      expect(enviados, 1);
      expect(await simulacros.pendientesDeSincronizar(), isEmpty);
    });

    test('un error 500 se reintenta más tarde', () async {
      await guardar('a', DateTime.utc(2026, 11, 30));
      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) => handler.reject(
            DioException(
              requestOptions: options,
              type: DioExceptionType.badResponse,
              response: Response<void>(
                requestOptions: options,
                statusCode: 500,
              ),
            ),
          ),
        ),
      );

      await servicio(await SharedPreferences.getInstance())
          .sincronizarSimulacros();

      expect(await simulacros.pendientesDeSincronizar(), hasLength(1));
    });

    test('sin repositorio de simulacros no hace nada', () async {
      final prefs = await SharedPreferences.getInstance();
      final sin = SincronizacionService(
        clienteApi: dio,
        repositorio: repo,
        bancoLocalService: bancoService,
        almacenamiento: prefs,
      );

      expect(await sin.sincronizarSimulacros(), 0);
    });
  });
}
