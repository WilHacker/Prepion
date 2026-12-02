import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'package:prepion/app/theme.dart';
import 'package:prepion/features/configuracion/presentation/providers/preferencias_provider.dart';
import 'package:prepion/features/inicio/domain/guia_uso.dart';

/// Guía de uso en cuatro tarjetas. Se muestra sola una vez tras el onboarding
/// ([primeraVez]) y se puede reabrir desde Inicio y Ajustes. Siempre se puede
/// saltar con un toque y nunca bloquea el acceso a la app.
class GuiaUsoPage extends ConsumerStatefulWidget {
  const GuiaUsoPage({this.primeraVez = false, super.key});

  final bool primeraVez;

  @override
  ConsumerState<GuiaUsoPage> createState() => _GuiaUsoPageState();
}

class _GuiaUsoPageState extends ConsumerState<GuiaUsoPage> {
  final _controlador = PageController();
  int _pagina = 0;

  @override
  void dispose() {
    _controlador.dispose();
    super.dispose();
  }

  Future<void> _terminar() async {
    final navegador = GoRouter.of(context);
    if (widget.primeraVez) {
      await ref.read(preferenciasEstudioProvider.notifier).marcarGuiaVista();
      navegador.go('/inicio');
    } else if (navegador.canPop()) {
      navegador.pop();
    } else {
      navegador.go('/inicio');
    }
  }

  Future<void> _siguiente() async {
    if (_pagina == pasosGuia.length - 1) {
      await _terminar();
      return;
    }
    await _controlador.nextPage(
      duration: const Duration(milliseconds: 250),
      curve: Curves.easeOut,
    );
  }

  @override
  Widget build(BuildContext context) {
    final ultima = _pagina == pasosGuia.length - 1;
    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: !widget.primeraVez,
        title: const Text('Cómo funciona Prepion'),
        actions: [
          TextButton(
            key: const Key('boton_omitir_guia'),
            onPressed: _terminar,
            child: Text(widget.primeraVez ? 'Omitir' : 'Cerrar'),
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: PageView.builder(
                controller: _controlador,
                itemCount: pasosGuia.length,
                onPageChanged: (i) => setState(() => _pagina = i),
                itemBuilder: (context, i) => _TarjetaPaso(
                  paso: pasosGuia[i],
                  numero: i + 1,
                  total: pasosGuia.length,
                ),
              ),
            ),
            _Indicador(actual: _pagina, total: pasosGuia.length),
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 16),
              child: FilledButton(
                key: const Key('boton_siguiente_guia'),
                onPressed: _siguiente,
                child: Text(
                  ultima
                      ? (widget.primeraVez
                            ? 'Empezar a practicar'
                            : 'Entendido')
                      : 'Siguiente',
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _TarjetaPaso extends StatelessWidget {
  const _TarjetaPaso({
    required this.paso,
    required this.numero,
    required this.total,
  });

  final PasoGuia paso;
  final int numero;
  final int total;

  @override
  Widget build(BuildContext context) {
    final tokens = context.tokens;
    final tipografia = Theme.of(context).textTheme;
    // Con la letra del sistema muy grande el texto debe poder desplazarse.
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Container(
        padding: const EdgeInsets.all(24),
        decoration: BoxDecoration(
          color: tokens.superficie,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: tokens.borde),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ExcludeSemantics(
              child: Container(
                width: 72,
                height: 72,
                decoration: BoxDecoration(
                  color: tokens.naranja.withValues(alpha: 0.15),
                  shape: BoxShape.circle,
                ),
                child: Icon(paso.icono, size: 36, color: tokens.naranja),
              ),
            ),
            const SizedBox(height: 20),
            Text(
              'PASO $numero DE $total · ${paso.etiqueta}',
              style: tipografia.labelMedium?.copyWith(color: tokens.azul),
            ),
            const SizedBox(height: 8),
            Text(
              paso.titulo,
              style: tipografia.headlineSmall?.copyWith(
                fontWeight: FontWeight.w800,
              ),
            ),
            const SizedBox(height: 12),
            Text(paso.descripcion, style: tipografia.bodyLarge),
          ],
        ),
      ),
    );
  }
}

class _Indicador extends StatelessWidget {
  const _Indicador({required this.actual, required this.total});

  final int actual;
  final int total;

  @override
  Widget build(BuildContext context) {
    final tokens = context.tokens;
    return Semantics(
      label: 'Paso ${actual + 1} de $total',
      excludeSemantics: true,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          for (var i = 0; i < total; i++)
            AnimatedContainer(
              duration: const Duration(milliseconds: 200),
              margin: const EdgeInsets.symmetric(horizontal: 4),
              width: i == actual ? 24 : 8,
              height: 8,
              decoration: BoxDecoration(
                color: i == actual ? tokens.naranja : tokens.borde,
                borderRadius: BorderRadius.circular(4),
              ),
            ),
        ],
      ),
    );
  }
}
