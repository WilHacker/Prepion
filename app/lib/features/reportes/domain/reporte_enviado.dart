import 'package:flutter/foundation.dart';

/// En qué va un reporte que el estudiante envió.
enum EstadoReporte {
  pendiente('pendiente', 'Pendiente'),
  resuelto('resuelto', 'Corregida'),
  descartado('descartado', 'Descartada');

  const EstadoReporte(this.valor, this.etiqueta);

  final String valor;

  /// Texto que ve el estudiante.
  final String etiqueta;

  static EstadoReporte desde(String? valor) => EstadoReporte.values.firstWhere(
    (e) => e.valor == valor,
    orElse: () => EstadoReporte.pendiente,
  );
}

const _motivos = {
  'respuesta_incorrecta': 'Respuesta incorrecta',
  'imagen_borrosa': 'Imagen o fórmula borrosa',
  'error_tipografico': 'Error tipográfico',
  'otro': 'Otro motivo',
};

@immutable
class ReporteEnviado {
  const ReporteEnviado({
    required this.id,
    required this.preguntaId,
    required this.motivo,
    required this.estado,
    required this.nota,
    required this.creadoEn,
  });

  factory ReporteEnviado.desdeJson(Map<String, Object?> json) => ReporteEnviado(
    id: json['id']! as String,
    preguntaId: json['preguntaId']! as String,
    motivo: json['motivo']! as String,
    estado: EstadoReporte.desde(json['estado'] as String?),
    nota: json['nota'] as String?,
    creadoEn: DateTime.parse(json['creadoEn']! as String),
  );

  final String id;
  final String preguntaId;
  final String motivo;
  final EstadoReporte estado;

  /// Lo que anotó el equipo al cerrar el reporte.
  final String? nota;
  final DateTime creadoEn;

  String get motivoLegible => _motivos[motivo] ?? motivo;
}

/// Los reportes y de cuándo son: si no hubo red, son los últimos guardados.
@immutable
class MisReportes {
  const MisReportes({
    required this.reportes,
    required this.actualizadoEn,
    required this.desdeCache,
  });

  final List<ReporteEnviado> reportes;
  final DateTime actualizadoEn;
  final bool desdeCache;
}

/// No hay red y tampoco una lista guardada de antes.
class ReportesNoDisponiblesError implements Exception {
  const ReportesNoDisponiblesError();

  @override
  String toString() =>
      'Conéctate a internet para ver el estado de tus reportes.';
}
