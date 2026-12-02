import 'package:drift/drift.dart';

/// Historial de simulacros entregados; se envían al servidor cuando hay internet.
@DataClassName('SimulacroLocal')
class SimulacrosLocales extends Table {
  // UUID generado en el celular: el servidor lo usa para no duplicar.
  TextColumn get idSimulacro => text()();
  TextColumn get modo => text()(); // completo o rapido
  IntColumn get totalPreguntas => integer()();
  IntColumn get correctas => integer()();
  IntColumn get puntaje => integer()(); // sobre 100
  BoolColumn get aprobado => boolean()();
  IntColumn get tiempoMs => integer()();
  IntColumn get limiteMs => integer()();
  BoolColumn get entregaAutomatica => boolean()();
  DateTimeColumn get finalizadoEn => dateTime()();
  // Desglose por materia como JSON: [{"materia": "Física", "correctas": 3, "total": 5}]
  TextColumn get porMateria => text()();
  BoolColumn get sincronizado => boolean().withDefault(const Constant(false))();

  @override
  Set<Column<Object>> get primaryKey => {idSimulacro};
}
