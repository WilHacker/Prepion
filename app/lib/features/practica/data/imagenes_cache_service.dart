import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:prepion/shared/network/api_client.dart';

/// Carpeta donde se guardan las imágenes descargadas; se inyecta para probar.
typedef CarpetaDeImagenes = Future<Directory> Function();

/// Cuántas imágenes se bajaron y cuántas no se pudieron bajar.
@immutable
class ResultadoImagenes {
  const ResultadoImagenes({this.descargadas = 0, this.fallidas = 0});

  final int descargadas;
  final int fallidas;
}

/// Guarda en el teléfono las imágenes que el admin sube después de publicar la
/// app, para que sigan viéndose sin conexión.
class ImagenesCacheService {
  ImagenesCacheService({
    required this.cliente,
    required this.carpeta,
    this.esperaDescarga = const Duration(seconds: 30),
  });

  final Dio cliente;
  final CarpetaDeImagenes carpeta;
  final Duration esperaDescarga;

  /// Mismo patrón que valida la API; evita escribir fuera de la carpeta.
  static final _nombreSeguro = RegExp(
    r'^[A-Za-z0-9_-]{1,120}\.(png|jpg|webp)$',
  );

  /// Las rutas `assets/...` viajan dentro del APK; el resto son imágenes de la API.
  static bool esRemota(String ruta) => _nombreSeguro.hasMatch(ruta);

  Future<File?> archivo(String nombre) async {
    if (!esRemota(nombre)) return null;
    final archivo = File(p.join((await carpeta()).path, nombre));
    return await archivo.exists() ? archivo : null;
  }

  /// Baja las imágenes que aún no están guardadas. Si se cae la conexión se
  /// detiene: lo que falte se reintenta en la siguiente sincronización.
  Future<ResultadoImagenes> descargarFaltantes(Iterable<String> rutas) async {
    final destino = await carpeta();
    await destino.create(recursive: true);
    final pendientes = <String>{};
    for (final ruta in rutas.where(esRemota)) {
      if (!await File(p.join(destino.path, ruta)).exists()) {
        pendientes.add(ruta);
      }
    }

    var descargadas = 0;
    for (final nombre in pendientes) {
      try {
        await _bajar(nombre, destino);
        descargadas++;
      } on DioException catch (error) {
        debugPrint('No se pudo bajar la imagen $nombre: ${error.message}');
        if (error.type != DioExceptionType.badResponse) {
          return ResultadoImagenes(
            descargadas: descargadas,
            fallidas: pendientes.length - descargadas,
          );
        }
      }
    }
    return ResultadoImagenes(
      descargadas: descargadas,
      fallidas: pendientes.length - descargadas,
    );
  }

  Future<void> _bajar(String nombre, Directory destino) async {
    final respuesta = await cliente.get<List<int>>(
      '/preguntas/imagenes/$nombre',
      options: Options(
        responseType: ResponseType.bytes,
        receiveTimeout: esperaDescarga,
      ),
    );
    final bytes = respuesta.data;
    if (bytes == null || bytes.isEmpty) {
      throw DioException(
        requestOptions: respuesta.requestOptions,
        type: DioExceptionType.badResponse,
        message: 'Respuesta vacía',
      );
    }
    // Se escribe aparte y se renombra: una descarga cortada no deja un archivo roto.
    final parcial = File(p.join(destino.path, '$nombre.part'));
    await parcial.writeAsBytes(bytes, flush: true);
    await parcial.rename(p.join(destino.path, nombre));
  }
}

/// Elige qué mostrar para una pregunta: caché local → asset del APK → nada.
Future<ImageProvider<Object>?> resolverImagenPregunta(
  String ruta,
  ImagenesCacheService cache, {
  Future<bool> Function(String asset)? existeAsset,
}) async {
  if (ruta.startsWith('assets/')) return AssetImage(ruta);
  final guardada = await cache.archivo(ruta);
  if (guardada != null) return FileImage(guardada);
  if (!ImagenesCacheService.esRemota(ruta)) return null;
  final asset = 'assets/imagenes/$ruta';
  final hayAsset = await (existeAsset ?? _existeAsset)(asset);
  return hayAsset ? AssetImage(asset) : null;
}

Future<bool> _existeAsset(String asset) async {
  try {
    await rootBundle.load(asset);
    return true;
  } on FlutterError {
    return false;
  }
}

final imagenesCacheServiceProvider = Provider<ImagenesCacheService>(
  (ref) => ImagenesCacheService(
    cliente: ref.watch(clienteSincronizacionProvider),
    carpeta: () async => Directory(
      p.join(
        (await getApplicationSupportDirectory()).path,
        'imagenes_preguntas',
      ),
    ),
  ),
);

/// `null` = la imagen aún no está en el teléfono (por ejemplo, sin conexión).
final imagenDePreguntaProvider = FutureProvider.autoDispose
    .family<ImageProvider<Object>?, String>(
      (ref, ruta) =>
          resolverImagenPregunta(ruta, ref.watch(imagenesCacheServiceProvider)),
    );
