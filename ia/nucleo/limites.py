"""Límite de uso en memoria: preguntas por minuto por sesión y tope diario global.

Cuida los créditos de Bedrock si el link se comparte o alguien abusa.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from datetime import date


class Limitador:
    def __init__(self, por_minuto: int, tope_diario: int) -> None:
        self.por_minuto = por_minuto
        self.tope_diario = tope_diario
        self._lock = threading.Lock()
        self._sesiones: dict[str, deque[float]] = defaultdict(deque)
        self._dia = date.today()
        self._usadas_hoy = 0

    def permitir(self, sesion: str) -> tuple[bool, str]:
        ahora = time.monotonic()
        with self._lock:
            if date.today() != self._dia:
                self._dia, self._usadas_hoy = date.today(), 0
            if self._usadas_hoy >= self.tope_diario:
                return False, "Se alcanzó el tope diario de preguntas del asistente. Probá mañana."
            cola = self._sesiones[sesion]
            while cola and ahora - cola[0] > 60:
                cola.popleft()
            if len(cola) >= self.por_minuto:
                return False, f"Máximo {self.por_minuto} preguntas por minuto. Esperá unos segundos."
            cola.append(ahora)
            self._usadas_hoy += 1
            return True, ""
