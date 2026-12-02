import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'package:prepion/app/theme.dart';
import 'package:prepion/features/practica/presentation/widgets/tarjeta_pregunta.dart';
import 'package:prepion/features/simulacro/domain/simulacro.dart';
import 'package:prepion/features/simulacro/presentation/pages/resultado_simulacro_page.dart';
import 'package:prepion/features/simulacro/presentation/providers/simulacro_provider.dart';

const _avisoDeTiempo = Duration(minutes: 5);

/// El tema pide botones de ancho completo; dentro de una fila eso no cabe.
final _estiloEnFila = FilledButton.styleFrom(minimumSize: const Size(140, 48));

/// El examen: cronómetro regresivo, navegación libre entre preguntas,
/// marcar para revisar y entrega (manual o al agotarse el tiempo).
class SimulacroPage extends ConsumerStatefulWidget {
  const SimulacroPage({required this.modo, super.key});

  final ModoSimulacro modo;

  @override
  ConsumerState<SimulacroPage> createState() => _SimulacroPageState();
}

class _SimulacroPageState extends ConsumerState<SimulacroPage> {
  @override
  void initState() {
    super.initState();
    // Se arma al abrir; no puede ir en build porque cambia el estado.
    Future.microtask(
      () => ref.read(simulacroProvider.notifier).iniciar(widget.modo),
    );
  }

  @override
  Widget build(BuildContext context) {
    final estado = ref.watch(simulacroProvider);
    return switch (estado.fase) {
      FaseSimulacro.sinIniciar || FaseSimulacro.cargando => const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      ),
      FaseSimulacro.vacio => _sinPreguntas(context),
      FaseSimulacro.entregado => ResultadoSimulacroPage(estado: estado),
      FaseSimulacro.enCurso => _examen(context, estado),
    };
  }

  Widget _sinPreguntas(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(widget.modo.titulo)),
    body: Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'Todavía no hay preguntas en tu banco para armar el simulacro.',
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: () => Navigator.of(context).pop(),
              child: const Text('Volver'),
            ),
          ],
        ),
      ),
    ),
  );

  Widget _examen(BuildContext context, EstadoSimulacro estado) {
    final simulacro = ref.read(simulacroProvider.notifier);
    final total = estado.preguntas.length;
    final ultima = estado.indice == total - 1;
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (salio, _) {
        if (!salio) unawaited(_confirmarSalida(context));
      },
      child: Scaffold(
        appBar: AppBar(
          leading: IconButton(
            icon: const Icon(Icons.close),
            tooltip: 'Salir del simulacro',
            onPressed: () => _confirmarSalida(context),
          ),
          title: Text('Pregunta ${estado.indice + 1} de $total'),
          actions: [
            _Cronometro(restante: estado.restante),
            IconButton(
              key: const Key('boton_navegador'),
              icon: const Icon(Icons.grid_view_rounded),
              tooltip: 'Ver todas las preguntas',
              onPressed: () => _abrirNavegador(context),
            ),
          ],
        ),
        body: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: TarjetaPregunta(
            key: ValueKey(estado.indice),
            pregunta: estado.actual.pregunta,
            modoExamen: true,
            letraElegida: estado.respuestas[estado.indice],
            onElegir: simulacro.elegir,
            onNoSe: simulacro.dejarEnBlanco,
          ),
        ),
        bottomNavigationBar: SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
            child: Row(
              children: [
                IconButton.outlined(
                  key: const Key('boton_anterior'),
                  tooltip: 'Pregunta anterior',
                  onPressed: estado.indice == 0 ? null : simulacro.anterior,
                  icon: const Icon(Icons.chevron_left_rounded),
                ),
                const SizedBox(width: 8),
                IconButton.outlined(
                  key: const Key('boton_marcar'),
                  tooltip: estado.marcadas.contains(estado.indice)
                      ? 'Quitar la marca de revisión'
                      : 'Marcar para revisar',
                  onPressed: simulacro.alternarMarca,
                  isSelected: estado.marcadas.contains(estado.indice),
                  icon: const Icon(Icons.outlined_flag_rounded),
                  selectedIcon: Icon(
                    Icons.flag_rounded,
                    color: context.tokens.dorado,
                  ),
                ),
                const Spacer(),
                if (ultima)
                  FilledButton(
                    key: const Key('boton_entregar'),
                    style: _estiloEnFila,
                    onPressed: () => _confirmarEntrega(context, estado),
                    child: const Text('Entregar'),
                  )
                else
                  FilledButton(
                    key: const Key('boton_siguiente'),
                    style: _estiloEnFila,
                    onPressed: simulacro.siguiente,
                    child: const Text('Siguiente'),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Future<void> _confirmarEntrega(
    BuildContext context,
    EstadoSimulacro estado,
  ) async {
    final marcadas = estado.marcadas.length;
    final entregar = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('¿Entregar el simulacro?'),
        content: Text(
          'Sin responder: ${estado.sinResponder}. '
          'Marcadas para revisar: $marcadas.\n'
          'Después de entregar ya no podrás cambiar tus respuestas.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Seguir revisando'),
          ),
          FilledButton(
            key: const Key('confirmar_entrega'),
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Entregar'),
          ),
        ],
      ),
    );
    if (entregar ?? false) {
      await ref.read(simulacroProvider.notifier).entregar();
    }
  }

  Future<void> _confirmarSalida(BuildContext context) async {
    final navegador = Navigator.of(context);
    final salir = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('¿Salir del simulacro?'),
        content: const Text(
          'Perderás tus respuestas y este intento no se guardará.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Seguir'),
          ),
          FilledButton(
            key: const Key('confirmar_salida'),
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Salir'),
          ),
        ],
      ),
    );
    if (salir ?? false) navegador.pop();
  }

  Future<void> _abrirNavegador(BuildContext context) async {
    final simulacro = ref.read(simulacroProvider.notifier);
    final seleccionada = await showModalBottomSheet<int>(
      context: context,
      showDragHandle: true,
      builder: (_) => const _NavegadorDePreguntas(),
    );
    if (seleccionada != null) simulacro.irA(seleccionada);
  }
}

class _Cronometro extends StatelessWidget {
  const _Cronometro({required this.restante});

  final Duration restante;

  @override
  Widget build(BuildContext context) {
    final urgente = restante <= _avisoDeTiempo;
    final tokens = context.tokens;
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 4),
      child: Semantics(
        label: 'Tiempo restante ${formatearTiempo(restante)}',
        excludeSemantics: true,
        child: Chip(
          key: const Key('cronometro'),
          avatar: Icon(
            Icons.timer_rounded,
            size: 18,
            color: urgente ? tokens.naranja : tokens.azul,
          ),
          label: Text(
            formatearTiempo(restante),
            style: TextStyle(
              fontWeight: FontWeight.w700,
              color: urgente ? tokens.naranja : tokens.textoPrincipal,
            ),
          ),
          side: BorderSide(color: urgente ? tokens.naranja : tokens.borde),
        ),
      ),
    );
  }
}

/// `mm:ss`, o `h:mm:ss` si pasa de una hora.
String formatearTiempo(Duration duracion) {
  final total = duracion.isNegative ? 0 : duracion.inSeconds;
  String dos(int n) => n.toString().padLeft(2, '0');
  final horas = total ~/ 3600;
  final minutos = (total % 3600) ~/ 60;
  final segundos = total % 60;
  return horas > 0
      ? '$horas:${dos(minutos)}:${dos(segundos)}'
      : '${dos(minutos)}:${dos(segundos)}';
}

/// Cuadrícula con todas las preguntas: respondidas, marcadas y en blanco.
class _NavegadorDePreguntas extends ConsumerWidget {
  const _NavegadorDePreguntas();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final estado = ref.watch(simulacroProvider);
    final tokens = context.tokens;
    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Respondidas ${estado.respuestas.length} de '
              '${estado.preguntas.length} · marcadas ${estado.marcadas.length}',
              style: Theme.of(context).textTheme.titleSmall,
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (var i = 0; i < estado.preguntas.length; i++)
                  _Casilla(
                    numero: i + 1,
                    respondida: estado.respuestas.containsKey(i),
                    marcada: estado.marcadas.contains(i),
                    actual: i == estado.indice,
                    tokens: tokens,
                    onTap: () => Navigator.of(context).pop(i),
                  ),
              ],
            ),
            const SizedBox(height: 12),
            Text(
              'Azul: respondida · bandera: marcada para revisar · vacía: en blanco',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ),
      ),
    );
  }
}

class _Casilla extends StatelessWidget {
  const _Casilla({
    required this.numero,
    required this.respondida,
    required this.marcada,
    required this.actual,
    required this.tokens,
    required this.onTap,
  });

  final int numero;
  final bool respondida;
  final bool marcada;
  final bool actual;
  final TokensPrepion tokens;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label:
          'Pregunta $numero, ${respondida ? 'respondida' : 'en blanco'}'
          '${marcada ? ', marcada para revisar' : ''}',
      button: true,
      child: InkWell(
        key: Key('casilla_$numero'),
        borderRadius: BorderRadius.circular(10),
        onTap: onTap,
        child: Container(
          width: 48,
          height: 48,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: respondida ? ColoresPrepion.tinteCorrecto : null,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(
              color: actual
                  ? tokens.naranja
                  : marcada
                  ? tokens.dorado
                  : respondida
                  ? tokens.azul
                  : tokens.borde,
              width: actual || marcada ? 2 : 1,
            ),
          ),
          child: Stack(
            alignment: Alignment.center,
            children: [
              Text('$numero'),
              if (marcada)
                Positioned(
                  top: 2,
                  right: 2,
                  child: Icon(
                    Icons.flag_rounded,
                    size: 12,
                    color: tokens.dorado,
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
