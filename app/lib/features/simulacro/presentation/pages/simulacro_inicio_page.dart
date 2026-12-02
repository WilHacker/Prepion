import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'package:prepion/app/theme.dart';
import 'package:prepion/features/simulacro/domain/simulacro.dart';
import 'package:prepion/features/simulacro/presentation/providers/simulacro_provider.dart';
import 'package:prepion/shared/database/app_database.dart';

/// Elegir el tipo de simulacro FCyT y ver el historial de los ya entregados.
class SimulacroInicioPage extends ConsumerWidget {
  const SimulacroInicioPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final historial = ref.watch(historialSimulacrosProvider);
    final tipografia = Theme.of(context).textTheme;
    return Scaffold(
      appBar: AppBar(title: const Text('Simulacro FCyT')),
      body: SafeArea(
        top: false,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(
              'Practica como en el examen real: con tiempo límite, sin ver '
              'las respuestas hasta entregar y con nota sobre 100. '
              'Se aprueba con $notaMinimaAprobacion o más. Funciona sin internet.',
              style: tipografia.bodyMedium,
            ),
            const SizedBox(height: 16),
            for (final modo in ModoSimulacro.values) ...[
              _TarjetaModo(modo: modo),
              const SizedBox(height: 12),
            ],
            const SizedBox(height: 8),
            Text('Tus simulacros', style: tipografia.titleMedium),
            const SizedBox(height: 8),
            historial.when(
              loading: () => const Center(child: CircularProgressIndicator()),
              error: (_, _) => const Text('No se pudo leer tu historial.'),
              data: (lista) => lista.isEmpty
                  ? const Text('Aún no has entregado ningún simulacro.')
                  : Column(
                      children: [
                        for (final s in lista) _FilaHistorial(simulacro: s),
                      ],
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

class _TarjetaModo extends StatelessWidget {
  const _TarjetaModo({required this.modo});

  final ModoSimulacro modo;

  @override
  Widget build(BuildContext context) {
    final tokens = context.tokens;
    final tipografia = Theme.of(context).textTheme;
    return Card(
      color: tokens.superficie,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(modo.titulo, style: tipografia.titleMedium),
            const SizedBox(height: 4),
            Text(
              '${modo.preguntas} preguntas · ${modo.duracion.inMinutes} minutos',
              style: tipografia.bodySmall,
            ),
            const SizedBox(height: 12),
            FilledButton.icon(
              key: Key('empezar_${modo.valor}'),
              onPressed: () => context.push('/simulacro/examen/${modo.valor}'),
              icon: const Icon(Icons.timer_rounded),
              label: const Text('Empezar'),
            ),
          ],
        ),
      ),
    );
  }
}

class _FilaHistorial extends StatelessWidget {
  const _FilaHistorial({required this.simulacro});

  final SimulacroLocal simulacro;

  @override
  Widget build(BuildContext context) {
    final tokens = context.tokens;
    final fecha = simulacro.finalizadoEn.toLocal();
    String dos(int n) => n.toString().padLeft(2, '0');
    final modo = ModoSimulacro.desde(simulacro.modo)?.titulo ?? simulacro.modo;
    final materias = [
      for (final m in jsonDecode(simulacro.porMateria) as List<dynamic>)
        '${(m as Map<String, dynamic>)['materia']} ${m['correctas']}/${m['total']}',
    ].join(' · ');
    return Card(
      color: tokens.superficie,
      child: ListTile(
        leading: Text(
          '${simulacro.puntaje}',
          style: Theme.of(context).textTheme.headlineSmall?.copyWith(
            color: simulacro.aprobado ? tokens.azul : tokens.naranja,
            fontWeight: FontWeight.w800,
          ),
        ),
        title: Text(
          '${simulacro.aprobado ? 'Aprobado' : 'Aún por reforzar'} · $modo',
        ),
        subtitle: Text(
          '${dos(fecha.day)}/${dos(fecha.month)}/${fecha.year} · $materias',
        ),
        trailing: Icon(
          simulacro.sincronizado
              ? Icons.cloud_done_outlined
              : Icons.cloud_off_outlined,
          semanticLabel: simulacro.sincronizado
              ? 'Enviado al servidor'
              : 'Pendiente de enviar',
          color: tokens.textoSecundario,
        ),
      ),
    );
  }
}
