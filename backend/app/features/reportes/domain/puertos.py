import uuid
from abc import ABC, abstractmethod

from app.features.reportes.domain.reporte import Reporte


class RepositorioReportesInterface(ABC):
    @abstractmethod
    def guardar(self, reporte: Reporte) -> Reporte:
        """Persiste un nuevo reporte."""
        ...

    @abstractmethod
    def listar_pendientes(self, limite: int = 100) -> list[Reporte]:
        """Obtiene los reportes en estado pendiente ordenados por fecha de creación."""
        ...

    @abstractmethod
    def listar(self, estado: str | None, limite: int = 200) -> list[Reporte]:
        """Reportes (más nuevos primero), opcionalmente solo los de un estado."""
        ...

    @abstractmethod
    def obtener(self, reporte_id: uuid.UUID) -> Reporte | None: ...

    @abstractmethod
    def cerrar(self, reporte_id: uuid.UUID, estado: str, nota: str | None) -> Reporte | None:
        """Pasa el reporte a resuelto o descartado; `None` si no existe."""
        ...

    @abstractmethod
    def listar_de_usuario(self, usuario_id: uuid.UUID, limite: int = 100) -> list[Reporte]: ...
