import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'package:prepion/app/theme.dart';
import 'package:prepion/features/practica/presentation/providers/catalogo_provider.dart';
import 'package:prepion/features/ranking/data/repositorio_ranking.dart';
import 'package:prepion/features/ranking/domain/ranking.dart';
import 'package:prepion/features/ranking/presentation/providers/ranking_provider.dart';

const _todasLasMaterias = 'Todas las materias';

/// Posición en el ranking de postulantes (registrados y anónimos), con filtro
/// por periodo y materia, alias editable y el último ranking guardado sin red.
class RankingPage extends ConsumerStatefulWidget {
  const RankingPage({super.key});

  @override
  ConsumerState<RankingPage> createState() => _RankingPageState();
}

class _RankingPageState extends ConsumerState<RankingPage> {
  PeriodoRanking _periodo = PeriodoRanking.semanal;
  String? _materia;

  FiltroRanking get _filtro => (periodo: _periodo, materia: _materia);

  Future<void> _editarAlias(String? actual) async {
    final mensaje = ScaffoldMessenger.of(context);
    final nuevo = await showDialog<String>(
      context: context,
      builder: (_) => _DialogoAlias(actual: actual),
    );
    if (nuevo == null) return;
    try {
      final repositorio = await ref.read(repositorioRankingProvider.future);
      await repositorio.cambiarAlias(nuevo);
      ref.invalidate(rankingProvider);
      mensaje.showSnackBar(const SnackBar(content: Text('Alias actualizado.')));
    } on DioException catch (error) {
      mensaje.showSnackBar(SnackBar(content: Text(_mensajeDeAlias(error))));
    }
  }

  @override
  Widget build(BuildContext context) {
    final ranking = ref.watch(rankingProvider(_filtro));
    final materias =
        ref.watch(catalogoMateriasProvider).asData?.value ?? const [];
    return Scaffold(
      appBar: AppBar(title: const Text('Ranking')),
      body: SafeArea(
        top: false,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
          children: [
            SegmentedButton<PeriodoRanking>(
              key: const Key('selector_periodo'),
              segments: [
                for (final p in PeriodoRanking.values)
                  ButtonSegment(value: p, label: Text(p.etiqueta)),
              ],
              selected: {_periodo},
              onSelectionChanged: (s) => setState(() => _periodo = s.first),
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String?>(
              key: const Key('selector_materia'),
              initialValue: _materia,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Materia'),
              items: [
                const DropdownMenuItem<String?>(child: Text(_todasLasMaterias)),
                for (final m in materias)
                  DropdownMenuItem<String?>(
                    value: m.nombre,
                    child: Text(m.nombre),
                  ),
              ],
              onChanged: (m) => setState(() => _materia = m),
            ),
            const SizedBox(height: 16),
            ranking.when(
              loading: () => const Padding(
                padding: EdgeInsets.all(32),
                child: Center(child: CircularProgressIndicator()),
              ),
              error: (error, _) => _SinRanking(
                mensaje: error is RankingNoDisponibleError
                    ? error.toString()
                    : 'No se pudo cargar el ranking.',
                onReintentar: () => ref.invalidate(rankingProvider),
              ),
              data: (obtenido) => _Contenido(
                obtenido: obtenido,
                onEditarAlias: () =>
                    _editarAlias(obtenido.ranking.miPosicion?.alias),
              ),
            ),
          ],
        ),
      ),
    );
  }

  static String _mensajeDeAlias(DioException error) {
    final detalle = error.response?.data;
    if (error.response?.statusCode == 422 &&
        detalle is Map<String, Object?> &&
        detalle['detail'] is String) {
      return detalle['detail']! as String;
    }
    return 'Necesitas conexión para cambiar tu alias.';
  }
}

class _Contenido extends StatelessWidget {
  const _Contenido({required this.obtenido, required this.onEditarAlias});

  final RankingObtenido obtenido;
  final VoidCallback onEditarAlias;

  @override
  Widget build(BuildContext context) {
    final ranking = obtenido.ranking;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (obtenido.desdeCache)
          _AvisoSinConexion(actualizadoEn: obtenido.actualizadoEn),
        _TarjetaPropia(fila: ranking.miPosicion, onEditarAlias: onEditarAlias),
        const SizedBox(height: 16),
        Text(
          'Mejores postulantes',
          style: Theme.of(context).textTheme.titleMedium,
        ),
        const SizedBox(height: 8),
        if (ranking.top.isEmpty)
          const Text('Todavía nadie suma puntos en este periodo.')
        else
          for (final fila in ranking.top) _FilaTop(fila: fila),
        const SizedBox(height: 12),
        Text(
          '${ranking.totalParticipantes} participantes · actualizado '
          '${formatearFecha(obtenido.actualizadoEn)}',
          textAlign: TextAlign.center,
          style: Theme.of(context).textTheme.bodySmall,
        ),
      ],
    );
  }
}

class _AvisoSinConexion extends StatelessWidget {
  const _AvisoSinConexion({required this.actualizadoEn});

  final DateTime actualizadoEn;

  @override
  Widget build(BuildContext context) {
    final tokens = context.tokens;
    return Card(
      key: const Key('aviso_sin_conexion'),
      color: tokens.superficie,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: tokens.dorado),
      ),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Row(
          children: [
            Icon(Icons.cloud_off_rounded, color: tokens.dorado),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                'Sin conexión. Mostrando el ranking guardado el '
                '${formatearFecha(actualizadoEn)}.',
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _TarjetaPropia extends StatelessWidget {
  const _TarjetaPropia({required this.fila, required this.onEditarAlias});

  final FilaRanking? fila;
  final VoidCallback onEditarAlias;

  @override
  Widget build(BuildContext context) {
    final tokens = context.tokens;
    final tipografia = Theme.of(context).textTheme;
    final propia = fila;
    return Card(
      key: const Key('tarjeta_mi_posicion'),
      color: tokens.superficie,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: tokens.naranja, width: 1.5),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Tu posición', style: tipografia.labelLarge),
            const SizedBox(height: 8),
            if (propia == null)
              const Text(
                'Aún no apareces en este ranking. Responde preguntas con calma '
                '(las respuestas de menos de 1 segundo no cuentan) para sumar puntos.',
              )
            else ...[
              Row(
                children: [
                  Text(
                    '#${propia.posicion}',
                    style: tipografia.displaySmall?.copyWith(
                      color: tokens.naranja,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(propia.alias, style: tipografia.titleMedium),
                        Text(
                          '${propia.puntaje} puntos · ${propia.precisionPorcentaje} % '
                          'de precisión · ${propia.totalRespondidas} respondidas'
                          '${propia.rachaDias > 0 ? ' · racha de ${propia.rachaDias} d' : ''}',
                          style: tipografia.bodySmall,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ],
            const SizedBox(height: 8),
            TextButton.icon(
              key: const Key('boton_editar_alias'),
              onPressed: onEditarAlias,
              icon: const Icon(Icons.edit_rounded),
              label: const Text('Elegir o cambiar mi alias'),
            ),
          ],
        ),
      ),
    );
  }
}

class _FilaTop extends StatelessWidget {
  const _FilaTop({required this.fila});

  final FilaRanking fila;

  @override
  Widget build(BuildContext context) {
    final tokens = context.tokens;
    final tipografia = Theme.of(context).textTheme;
    return Card(
      color: fila.esYo ? tokens.superficieHover : tokens.superficie,
      child: ListTile(
        leading: Text(
          '${fila.posicion}',
          style: tipografia.titleLarge?.copyWith(
            color: fila.posicion == 1 ? tokens.dorado : tokens.textoSecundario,
            fontWeight: FontWeight.w800,
          ),
        ),
        title: Text(fila.esYo ? '${fila.alias} (tú)' : fila.alias),
        subtitle: Text(
          '${fila.precisionPorcentaje} % de precisión · '
          '${fila.totalRespondidas} respondidas',
        ),
        trailing: Text(
          '${fila.puntaje}',
          style: tipografia.titleLarge?.copyWith(color: tokens.azul),
        ),
      ),
    );
  }
}

class _SinRanking extends StatelessWidget {
  const _SinRanking({required this.mensaje, required this.onReintentar});

  final String mensaje;
  final VoidCallback onReintentar;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const SizedBox(height: 24),
        Text(mensaje, textAlign: TextAlign.center),
        const SizedBox(height: 12),
        OutlinedButton(
          onPressed: onReintentar,
          child: const Text('Reintentar'),
        ),
      ],
    );
  }
}

class _DialogoAlias extends StatefulWidget {
  const _DialogoAlias({required this.actual});

  final String? actual;

  @override
  State<_DialogoAlias> createState() => _DialogoAliasState();
}

class _DialogoAliasState extends State<_DialogoAlias> {
  late final TextEditingController _controlador = TextEditingController(
    text: widget.actual,
  );

  @override
  void dispose() {
    _controlador.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Tu alias público'),
      content: TextField(
        key: const Key('campo_alias'),
        controller: _controlador,
        maxLength: 24,
        decoration: const InputDecoration(
          helperText: 'Déjalo vacío para usar "Postulante #XXXX".',
          helperMaxLines: 2,
        ),
        autofocus: true,
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Cancelar'),
        ),
        FilledButton(
          key: const Key('guardar_alias'),
          onPressed: () => Navigator.of(context).pop(_controlador.text.trim()),
          child: const Text('Guardar'),
        ),
      ],
    );
  }
}

/// `30/11 15:20`: suficiente para saber qué tan viejo es lo que se ve.
String formatearFecha(DateTime fecha) {
  final local = fecha.toLocal();
  String dos(int n) => n.toString().padLeft(2, '0');
  return '${dos(local.day)}/${dos(local.month)} ${dos(local.hour)}:${dos(local.minute)}';
}
