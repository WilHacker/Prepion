import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'package:prepion/features/configuracion/presentation/pages/configuracion_page.dart';
import 'package:prepion/features/configuracion/presentation/providers/preferencias_provider.dart';
import 'package:prepion/features/cuentas/presentation/pages/acceso_page.dart';
import 'package:prepion/features/cuentas/presentation/pages/admin_page.dart';
import 'package:prepion/features/inicio/presentation/pages/guia_uso_page.dart';
import 'package:prepion/features/inicio/presentation/pages/inicio_page.dart';
import 'package:prepion/features/inicio/presentation/pages/onboarding_page.dart';
import 'package:prepion/features/practica/presentation/pages/catalogo_materias_page.dart';
import 'package:prepion/features/practica/presentation/pages/practica_libre_page.dart';
import 'package:prepion/features/practica/presentation/pages/practica_page.dart';
import 'package:prepion/features/practica/presentation/pages/temas_por_materia_page.dart';
import 'package:prepion/features/practica/presentation/pages/vista_previa_banco_page.dart';
import 'package:prepion/features/progreso/presentation/pages/progreso_page.dart';
import 'package:prepion/features/ranking/presentation/pages/ranking_page.dart';
import 'package:prepion/features/reportes/presentation/pages/mis_reportes_page.dart';
import 'package:prepion/features/simulacro/domain/simulacro.dart';
import 'package:prepion/features/simulacro/presentation/pages/simulacro_inicio_page.dart';
import 'package:prepion/features/simulacro/presentation/pages/simulacro_page.dart';

class PuertaEntradaPage extends ConsumerWidget {
  const PuertaEntradaPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final preferenciasAsync = ref.watch(preferenciasEstudioProvider);
    return preferenciasAsync.when(
      loading: () =>
          const Scaffold(body: Center(child: CircularProgressIndicator())),
      error: (_, _) => const OnboardingPage(),
      data: (preferencias) {
        if (preferencias != null && preferencias.onboardingCompletado) {
          // La guía se muestra sola una vez; después, solo si la piden.
          return preferencias.guiaVista
              ? const InicioPage()
              : const GuiaUsoPage(primeraVez: true);
        }
        return const OnboardingPage();
      },
    );
  }
}

GoRouter crearRouter({String initialLocation = '/'}) {
  return GoRouter(
    initialLocation: initialLocation,
    routes: <RouteBase>[
      GoRoute(
        path: '/',
        builder: (context, state) => const PuertaEntradaPage(),
      ),
      GoRoute(
        path: '/onboarding',
        builder: (context, state) => const OnboardingPage(),
      ),
      GoRoute(path: '/inicio', builder: (context, state) => const InicioPage()),
      GoRoute(path: '/guia', builder: (context, state) => const GuiaUsoPage()),
      GoRoute(
        path: '/ajustes',
        builder: (context, state) => const ConfiguracionPage(),
      ),
      GoRoute(
        path: '/ajustes/reportes',
        builder: (context, state) => const MisReportesPage(),
      ),
      GoRoute(
        path: '/iniciar-sesion',
        builder: (context, state) => const AccesoPage(),
      ),
      GoRoute(
        path: '/registro',
        builder: (context, state) => const AccesoPage(esRegistro: true),
      ),
      GoRoute(path: '/admin', builder: (context, state) => const AdminPage()),
      GoRoute(
        path: '/practica',
        builder: (context, state) => const PracticaPage(),
      ),
      GoRoute(
        path: '/banco',
        builder: (context, state) => const VistaPreviaBancoPage(),
      ),
      GoRoute(
        path: '/progreso',
        builder: (context, state) => const ProgresoPage(),
      ),
      GoRoute(
        path: '/simulacro',
        builder: (context, state) => const SimulacroInicioPage(),
      ),
      GoRoute(
        path: '/simulacro/examen/:modo',
        builder: (context, state) => SimulacroPage(
          modo:
              ModoSimulacro.desde(state.pathParameters['modo']) ??
              ModoSimulacro.completo,
        ),
      ),
      GoRoute(
        path: '/ranking',
        builder: (context, state) => const RankingPage(),
      ),
      GoRoute(
        path: '/materias',
        builder: (context, state) => const CatalogoMateriasPage(),
      ),
      GoRoute(
        path: '/materias/:materia',
        builder: (context, state) =>
            TemasPorMateriaPage(materia: state.pathParameters['materia'] ?? ''),
      ),
      GoRoute(
        path: '/practica-libre/:temaId',
        builder: (context, state) =>
            PracticaLibrePage(temaId: state.pathParameters['temaId'] ?? ''),
      ),
    ],
  );
}

final GoRouter router = crearRouter();
