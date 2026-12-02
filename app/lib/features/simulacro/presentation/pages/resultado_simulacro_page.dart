import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'package:prepion/app/theme.dart';
import 'package:prepion/features/practica/presentation/widgets/tarjeta_pregunta.dart';
import 'package:prepion/features/simulacro/domain/simulacro.dart';
import 'package:prepion/features/simulacro/presentation/pages/simulacro_page.dart';
import 'package:prepion/features/simulacro/presentation/providers/simulacro_provider.dart';

/// Nota sobre 100, aprobado o por reforzar, desglose por materia y revisión
/// de todas las respuestas con su explicación.
class ResultadoSimulacroPage extends StatelessWidget {
  const ResultadoSimulacroPage({required this.estado, super.key});

  final EstadoSimulacro estado;

  @override
  Widget build(BuildContext context) {
    final resultado = estado.resultado!;
    final tokens = context.tokens;
    final tipografia = Theme.of(context).textTheme;
    final color = resultado.aprobado ? tokens.azul : tokens.naranja;
    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        title: const Text('Resultado del simulacro'),
      ),
      body: SafeArea(
        top: false,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Card(
              color: tokens.superficie,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(16),
                side: BorderSide(color: color, width: 1.5),
              ),
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  children: [
                    Text(
                      '${resultado.puntaje} / 100',
                      key: const Key('nota'),
                      style: tipografia.displayMedium?.copyWith(
                        color: color,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      resultado.aprobado
                          ? 'Aprobado (mínimo $notaMinimaAprobacion)'
                          : 'Aún por reforzar',
                      key: const Key('veredicto'),
                      style: tipografia.titleMedium?.copyWith(color: color),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      '${resultado.correctas} de ${resultado.total} correctas · '
                      'tiempo ${formatearTiempo(estado.tiempoEmpleado)}',
                      style: tipografia.bodySmall,
                    ),
                    if (estado.entregaAutomatica) ...[
                      const SizedBox(height: 8),
                      Text(
                        'Se acabó el tiempo: tus respuestas se entregaron solas.',
                        key: const Key('aviso_entrega_automatica'),
                        textAlign: TextAlign.center,
                        style: tipografia.bodySmall?.copyWith(
                          color: tokens.dorado,
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),
            Text('Por materia', style: tipografia.titleMedium),
            const SizedBox(height: 8),
            for (final m in resultado.porMateria) _FilaMateria(resultado: m),
            const SizedBox(height: 16),
            Text('Revisa tus respuestas', style: tipografia.titleMedium),
            const SizedBox(height: 8),
            for (var i = 0; i < estado.preguntas.length; i++)
              _Revision(
                numero: i + 1,
                pregunta: estado.preguntas[i],
                elegida: estado.respuestas[i],
              ),
            const SizedBox(height: 16),
            FilledButton(
              key: const Key('boton_otro_simulacro'),
              onPressed: () => context.go('/simulacro'),
              child: const Text('Hacer otro simulacro'),
            ),
            const SizedBox(height: 8),
            OutlinedButton(
              key: const Key('boton_ir_inicio'),
              onPressed: () => context.go('/inicio'),
              child: const Text('Volver al inicio'),
            ),
          ],
        ),
      ),
    );
  }
}

class _FilaMateria extends StatelessWidget {
  const _FilaMateria({required this.resultado});

  final ResultadoMateria resultado;

  @override
  Widget build(BuildContext context) {
    final fraccion = resultado.total == 0
        ? 0.0
        : resultado.correctas / resultado.total;
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(child: Text(resultado.materia)),
              Text('${resultado.correctas}/${resultado.total}'),
            ],
          ),
          const SizedBox(height: 4),
          LinearProgressIndicator(value: fraccion),
        ],
      ),
    );
  }
}

class _Revision extends StatelessWidget {
  const _Revision({
    required this.numero,
    required this.pregunta,
    required this.elegida,
  });

  final int numero;
  final PreguntaSimulacro pregunta;
  final String? elegida;

  @override
  Widget build(BuildContext context) {
    final tokens = context.tokens;
    final acierto = elegida == pregunta.pregunta.respuesta;
    final estado = acierto
        ? 'Correcta'
        : elegida == null
        ? 'Sin responder'
        : 'Incorrecta';
    return Card(
      color: tokens.superficie,
      child: ExpansionTile(
        key: Key('revision_$numero'),
        leading: Icon(
          acierto
              ? Icons.check_circle_rounded
              : elegida == null
              ? Icons.remove_circle_outline_rounded
              : Icons.cancel_rounded,
          color: acierto ? tokens.azul : tokens.naranja,
          semanticLabel: estado,
        ),
        title: Text('Pregunta $numero · ${pregunta.materia}'),
        subtitle: Text(estado),
        childrenPadding: const EdgeInsets.all(12),
        children: [
          TarjetaPregunta(
            pregunta: pregunta.pregunta,
            muestraClave: true,
            letraElegida: elegida,
            onElegir: (_) {},
            onNoSe: () {},
          ),
          const SizedBox(height: 12),
          Text(
            pregunta.pregunta.explicacion,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        ],
      ),
    );
  }
}
