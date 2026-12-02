import 'dart:async';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:prepion/features/practica/presentation/providers/sesion_practica.dart';
import 'package:prepion/features/simulacro/data/simulacro_repositorio.dart';
import 'package:prepion/features/simulacro/domain/simulacro.dart';
import 'package:prepion/features/sincronizacion/data/sincronizacion_service.dart';

enum FaseSimulacro { sinIniciar, cargando, vacio, enCurso, entregado }

@immutable
class EstadoSimulacro {
  const EstadoSimulacro({
    this.fase = FaseSimulacro.sinIniciar,
    this.modo = ModoSimulacro.completo,
    this.preguntas = const [],
    this.respuestas = const {},
    this.marcadas = const {},
    this.indice = 0,
    this.restante = Duration.zero,
    this.tiempoEmpleado = Duration.zero,
    this.entregaAutomatica = false,
    this.resultado,
  });

  final FaseSimulacro fase;
  final ModoSimulacro modo;
  final List<PreguntaSimulacro> preguntas;

  /// Posición de la pregunta → letra elegida (sin entrada = en blanco).
  final Map<int, String> respuestas;

  /// Posiciones marcadas para revisar antes de entregar.
  final Set<int> marcadas;
  final int indice;
  final Duration restante;
  final Duration tiempoEmpleado;
  final bool entregaAutomatica;
  final ResultadoSimulacro? resultado;

  PreguntaSimulacro get actual => preguntas[indice];
  int get sinResponder => preguntas.length - respuestas.length;

  EstadoSimulacro copiar({
    FaseSimulacro? fase,
    Map<int, String>? respuestas,
    Set<int>? marcadas,
    int? indice,
    Duration? restante,
    Duration? tiempoEmpleado,
    bool? entregaAutomatica,
    ResultadoSimulacro? resultado,
  }) => EstadoSimulacro(
    fase: fase ?? this.fase,
    modo: modo,
    preguntas: preguntas,
    respuestas: respuestas ?? this.respuestas,
    marcadas: marcadas ?? this.marcadas,
    indice: indice ?? this.indice,
    restante: restante ?? this.restante,
    tiempoEmpleado: tiempoEmpleado ?? this.tiempoEmpleado,
    entregaAutomatica: entregaAutomatica ?? this.entregaAutomatica,
    resultado: resultado ?? this.resultado,
  );
}

/// Azar de cada examen; se fija en las pruebas.
final azarSimulacroProvider = Provider<Random>((ref) => Random());

/// Lleva el simulacro: cronómetro regresivo, navegación libre, entrega y nota.
///
/// El tiempo se mide contra una hora límite fija (no contando segundos), así
/// que sigue siendo correcto aunque la app pase un rato en segundo plano.
class SimulacroNotifier extends Notifier<EstadoSimulacro> {
  Timer? _cronometro;
  late DateTime _inicio;

  @override
  EstadoSimulacro build() {
    ref.onDispose(() => _cronometro?.cancel());
    return const EstadoSimulacro();
  }

  DateTime get _ahora => ref.read(relojProvider)();

  Future<void> iniciar(ModoSimulacro modo) async {
    _cronometro?.cancel();
    state = EstadoSimulacro(fase: FaseSimulacro.cargando, modo: modo);
    final banco = await ref.read(simulacroRepositorioProvider).bancoCompleto();
    final preguntas = armarSimulacro(
      banco,
      modo,
      ref.read(azarSimulacroProvider),
    );
    if (preguntas.isEmpty) {
      state = EstadoSimulacro(fase: FaseSimulacro.vacio, modo: modo);
      return;
    }
    _inicio = _ahora;
    state = EstadoSimulacro(
      fase: FaseSimulacro.enCurso,
      modo: modo,
      preguntas: preguntas,
      restante: modo.duracion,
    );
    _cronometro = Timer.periodic(const Duration(seconds: 1), (_) => _latido());
  }

  void _latido() {
    if (state.fase != FaseSimulacro.enCurso) return;
    final restante = state.modo.duracion - _ahora.difference(_inicio);
    if (restante <= Duration.zero) {
      unawaited(entregar(automatica: true));
    } else if (restante.inSeconds != state.restante.inSeconds) {
      // Solo se repinta cuando cambia el segundo que se ve en pantalla.
      state = state.copiar(restante: restante);
    }
  }

  void elegir(String letra) {
    if (state.fase != FaseSimulacro.enCurso) return;
    state = state.copiar(
      respuestas: {...state.respuestas, state.indice: letra},
    );
  }

  void dejarEnBlanco() {
    if (state.fase != FaseSimulacro.enCurso) return;
    state = state.copiar(
      respuestas: {...state.respuestas}..remove(state.indice),
    );
  }

  void alternarMarca() {
    if (state.fase != FaseSimulacro.enCurso) return;
    final marcadas = {...state.marcadas};
    if (!marcadas.remove(state.indice)) marcadas.add(state.indice);
    state = state.copiar(marcadas: marcadas);
  }

  void irA(int indice) {
    if (state.fase != FaseSimulacro.enCurso) return;
    state = state.copiar(indice: indice.clamp(0, state.preguntas.length - 1));
  }

  void siguiente() => irA(state.indice + 1);

  void anterior() => irA(state.indice - 1);

  /// Cierra el examen con lo que haya marcado hasta ese momento.
  Future<void> entregar({bool automatica = false}) async {
    if (state.fase != FaseSimulacro.enCurso) return;
    _cronometro?.cancel();
    final limite = state.modo.duracion;
    final transcurrido = _ahora.difference(_inicio);
    final empleado = transcurrido > limite ? limite : transcurrido;
    final resultado = calificarSimulacro(state.preguntas, state.respuestas);
    // Primero se cambia el estado: nada puede volver a tocar las respuestas.
    state = state.copiar(
      fase: FaseSimulacro.entregado,
      restante: limite - empleado,
      tiempoEmpleado: empleado,
      entregaAutomatica: automatica,
      resultado: resultado,
    );
    await ref
        .read(simulacroRepositorioProvider)
        .guardar(
          idSimulacro: ref.read(generadorDeIdProvider)(),
          modo: state.modo,
          resultado: resultado,
          tiempo: empleado,
          entregaAutomatica: automatica,
          finalizadoEn: _ahora,
        );
    unawaited(_enviarSiHayRed());
  }

  Future<void> _enviarSiHayRed() async {
    try {
      final servicio = await ref.read(sincronizacionServiceProvider.future);
      await servicio.sincronizarSimulacros();
    } on Object catch (error) {
      debugPrint('El simulacro quedó guardado; se enviará más tarde: $error');
    }
  }
}

final simulacroProvider = NotifierProvider<SimulacroNotifier, EstadoSimulacro>(
  SimulacroNotifier.new,
);

/// Historial local de simulacros, del más nuevo al más viejo.
final historialSimulacrosProvider = FutureProvider.autoDispose(
  (ref) => ref.watch(simulacroRepositorioProvider).historial(),
);
