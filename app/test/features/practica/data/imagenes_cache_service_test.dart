import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:prepion/features/practica/data/imagenes_cache_service.dart';

const _nombre = '2026-1-1op_A1_ab12cd34.png';
final _png = <int>[0x89, 0x50, 0x4E, 0x47, 1, 2, 3];

void main() {
  late Directory carpeta;
  late List<String> pedidos;

  Dio dioQue(void Function(RequestOptions, RequestInterceptorHandler) manejar) {
    final dio = Dio(BaseOptions(baseUrl: 'http://test.local/api'));
    dio.interceptors.add(InterceptorsWrapper(onRequest: manejar));
    return dio;
  }

  ImagenesCacheService servicio(Dio dio) =>
      ImagenesCacheService(cliente: dio, carpeta: () async => carpeta);

  Dio dioConImagen() => dioQue((opciones, handler) {
    pedidos.add(opciones.path);
    handler.resolve(
      Response<List<int>>(
        requestOptions: opciones,
        statusCode: 200,
        data: _png,
      ),
    );
  });

  setUp(() async {
    pedidos = [];
    carpeta = await Directory.systemTemp.createTemp('imagenes_prepion');
  });

  tearDown(() => carpeta.delete(recursive: true));

  test('baja las imágenes que faltan y las deja disponibles sin red', () async {
    final cache = servicio(dioConImagen());

    final resultado = await cache.descargarFaltantes([_nombre]);

    expect(resultado.descargadas, 1);
    expect(resultado.fallidas, 0);
    expect(pedidos, ['/preguntas/imagenes/$_nombre']);
    expect(await (await cache.archivo(_nombre))!.readAsBytes(), _png);
    expect(File(p.join(carpeta.path, '$_nombre.part')).existsSync(), isFalse);
  });

  test('no vuelve a bajar lo que ya está guardado', () async {
    final cache = servicio(dioConImagen());
    await cache.descargarFaltantes([_nombre]);
    pedidos.clear();

    final resultado = await cache.descargarFaltantes([_nombre, _nombre]);

    expect(resultado.descargadas, 0);
    expect(pedidos, isEmpty);
  });

  test('ignora los assets del APK y los nombres que no son seguros', () async {
    final cache = servicio(dioConImagen());

    await cache.descargarFaltantes([
      'assets/imagenes/2026-2-2op_S1-A1.png',
      '../secreto.png',
      'script.exe',
    ]);

    expect(pedidos, isEmpty);
    expect(await cache.archivo('../secreto.png'), isNull);
    expect(ImagenesCacheService.esRemota('assets/imagenes/x.png'), isFalse);
  });

  test('si se cae la conexión se detiene y cuenta lo que falta', () async {
    final cache = servicio(
      dioQue((opciones, handler) {
        pedidos.add(opciones.path);
        handler.reject(
          DioException(
            requestOptions: opciones,
            type: DioExceptionType.connectionError,
          ),
        );
      }),
    );

    final resultado = await cache.descargarFaltantes([
      _nombre,
      'otra_B2_11111111.png',
    ]);

    expect(pedidos, hasLength(1));
    expect(resultado.descargadas, 0);
    expect(resultado.fallidas, 2);
    expect(await cache.archivo(_nombre), isNull);
  });

  test('un error del servidor en una imagen no frena las demás', () async {
    final cache = servicio(
      dioQue((opciones, handler) {
        if (opciones.path.contains('mala')) {
          return handler.reject(
            DioException(
              requestOptions: opciones,
              type: DioExceptionType.badResponse,
              response: Response<void>(
                requestOptions: opciones,
                statusCode: 404,
              ),
            ),
          );
        }
        handler.resolve(
          Response<List<int>>(
            requestOptions: opciones,
            statusCode: 200,
            data: _png,
          ),
        );
      }),
    );

    final resultado = await cache.descargarFaltantes([
      'mala_A1_11111111.png',
      _nombre,
    ]);

    expect(resultado.descargadas, 1);
    expect(resultado.fallidas, 1);
  });

  test('una respuesta vacía no deja un archivo roto', () async {
    final cache = servicio(
      dioQue(
        (opciones, handler) => handler.resolve(
          Response<List<int>>(
            requestOptions: opciones,
            statusCode: 200,
            data: <int>[],
          ),
        ),
      ),
    );

    final resultado = await cache.descargarFaltantes([_nombre]);

    expect(resultado.fallidas, 1);
    expect(await cache.archivo(_nombre), isNull);
  });

  group('resolverImagenPregunta', () {
    Future<bool> sinAssets(String _) async => false;

    test('usa el asset del APK para las rutas antiguas', () async {
      final imagen = await resolverImagenPregunta(
        'assets/imagenes/2026-2-2op_S1-A1.png',
        servicio(dioConImagen()),
      );

      expect(imagen, isA<AssetImage>());
    });

    test('prefiere la caché local a lo empaquetado', () async {
      final cache = servicio(dioConImagen());
      await cache.descargarFaltantes([_nombre]);

      final imagen = await resolverImagenPregunta(
        _nombre,
        cache,
        existeAsset: (_) async => true,
      );

      expect(imagen, isA<FileImage>());
    });

    test('cae al asset empaquetado si no está en caché', () async {
      final imagen = await resolverImagenPregunta(
        _nombre,
        servicio(dioConImagen()),
        existeAsset: (asset) async => asset == 'assets/imagenes/$_nombre',
      );

      expect(imagen, isA<AssetImage>());
    });

    test('devuelve null si no hay caché ni asset (placeholder)', () async {
      final imagen = await resolverImagenPregunta(
        _nombre,
        servicio(dioConImagen()),
        existeAsset: sinAssets,
      );

      expect(imagen, isNull);
    });

    test('rechaza nombres inseguros sin tocar el disco', () async {
      final imagen = await resolverImagenPregunta(
        '../x.png',
        servicio(dioConImagen()),
        existeAsset: (_) async => true,
      );

      expect(imagen, isNull);
    });
  });
}
