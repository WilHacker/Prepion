import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'package:prepion/app/theme.dart';
import 'package:prepion/features/reportes/domain/reporte_enviado.dart';
import 'package:prepion/features/reportes/presentation/providers/mis_reportes_provider.dart';

/// Estado (Pendiente / Corregida / Descartada) de los reportes que envió el
/// estudiante, con la última lista guardada cuando no hay conexión.
class MisReportesPage extends ConsumerWidget {
  const MisReportesPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final reportes = ref.watch(misReportesProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Mis reportes')),
      body: SafeArea(
        top: false,
        child: reportes.when(
          loading: () => const Center(child: CircularProgressIndicator()),
          error: (error, _) => Center(
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    error is ReportesNoDisponiblesError
                        ? error.toString()
                        : 'No se pudieron cargar tus reportes.',
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton(
                    onPressed: () => ref.invalidate(misReportesProvider),
                    child: const Text('Reintentar'),
                  ),
                ],
              ),
            ),
          ),
          data: (datos) => _Lista(datos: datos),
        ),
      ),
    );
  }
}

class _Lista extends StatelessWidget {
  const _Lista({required this.datos});

  final MisReportes datos;

  @override
  Widget build(BuildContext context) {
    final tokens = context.tokens;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        if (datos.desdeCache)
          Card(
            key: const Key('aviso_sin_conexion'),
            color: tokens.superficie,
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Icon(Icons.cloud_off_rounded, color: tokens.dorado),
                  const SizedBox(width: 12),
                  const Expanded(
                    child: Text(
                      'Sin conexión. Mostrando la última lista guardada.',
                    ),
                  ),
                ],
              ),
            ),
          ),
        if (datos.reportes.isEmpty)
          const Padding(
            padding: EdgeInsets.all(24),
            child: Text(
              'Aún no has reportado ninguna pregunta. Si ves un error, '
              'usa "Reportar" en la pregunta y aquí verás qué pasó.',
              textAlign: TextAlign.center,
            ),
          )
        else
          for (final reporte in datos.reportes)
            _TarjetaReporte(reporte: reporte),
      ],
    );
  }
}

class _TarjetaReporte extends StatelessWidget {
  const _TarjetaReporte({required this.reporte});

  final ReporteEnviado reporte;

  Color _color(TokensPrepion tokens) => switch (reporte.estado) {
    EstadoReporte.pendiente => tokens.dorado,
    EstadoReporte.resuelto => tokens.azul,
    EstadoReporte.descartado => tokens.textoSecundario,
  };

  @override
  Widget build(BuildContext context) {
    final tokens = context.tokens;
    final tipografia = Theme.of(context).textTheme;
    final fecha = reporte.creadoEn.toLocal();
    String dos(int n) => n.toString().padLeft(2, '0');
    return Card(
      color: tokens.superficie,
      child: ListTile(
        title: Text(reporte.motivoLegible),
        subtitle: Text(
          '${dos(fecha.day)}/${dos(fecha.month)}/${fecha.year}'
          '${reporte.nota == null ? '' : '\nNota del equipo: ${reporte.nota}'}',
        ),
        isThreeLine: reporte.nota != null,
        trailing: Text(
          reporte.estado.etiqueta,
          style: tipografia.labelLarge?.copyWith(color: _color(tokens)),
        ),
      ),
    );
  }
}
