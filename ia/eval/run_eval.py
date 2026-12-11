"""Examen automático del asistente: ejecuta preguntas con resultado conocido y mide el acierto.

Uso (dentro del contenedor):  python -m eval.run_eval  [--solo v01,f01]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from nucleo.agente import responder
from nucleo.config import cargar
from nucleo.db import ejecutar_select
from nucleo.llm import ClienteLLM


def _numeros(filas) -> list[float]:
    return [float(v) for f in filas for v in f if isinstance(v, (int, float)) and not isinstance(v, bool)]


def _cubre(referencia: list[float], obtenido: list[float]) -> bool:
    """Cada número de la referencia debe aparecer en el resultado (redondeo y escala % tolerados)."""
    for r in referencia:
        tol = max(0.011, abs(r) * 0.0005)
        if not any(abs(r - o) <= tol or abs(r - o * 100) <= tol or abs(r * 100 - o) <= tol for o in obtenido):
            return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solo", default="")
    args = parser.parse_args()

    cfg = cargar()
    llm = ClienteLLM(cfg.model_id, cfg.region)
    datos = yaml.safe_load(Path(__file__).with_name("preguntas.yaml").read_text(encoding="utf-8"))
    preguntas = datos["preguntas"]
    if args.solo:
        ids = set(args.solo.split(","))
        preguntas = [p for p in preguntas if p["id"] in ids]

    aprobadas, detalle = 0, []
    tokens_in = tokens_out = 0
    for p in preguntas:
        res = responder(p["pregunta"], [], cfg, llm)
        tokens_in += res.tokens_in
        tokens_out += res.tokens_out
        ok = res.tipo == p["tipo"]
        motivo = "" if ok else f"tipo={res.tipo}"
        if ok and p["tipo"] == "consulta":
            _, ref, _ = ejecutar_select(cfg.dsn_dw, p["sql_referencia"], timeout_s=30, max_filas=500)
            ok = _cubre(_numeros(ref), _numeros(res.filas))
            motivo = "" if ok else "valores distintos a la referencia"
        aprobadas += ok
        detalle.append({"id": p["id"], "ok": ok, "motivo": motivo, "intentos": res.intentos,
                        "segundos": res.segundos, "sql": res.sql, "respuesta": res.respuesta[:300]})
        print(f"{'OK ' if ok else 'MAL'} {p['id']:4} {res.tipo:16} {res.segundos:5.1f}s intentos={res.intentos} {motivo}", flush=True)

    total = len(preguntas)
    print(f"\nAcierto: {aprobadas}/{total} = {100 * aprobadas / max(total, 1):.0f}% · tokens in/out: {tokens_in}/{tokens_out}")
    Path(cfg.log_dir).mkdir(parents=True, exist_ok=True)
    (Path(cfg.log_dir) / "eval_ultimo.json").write_text(json.dumps(detalle, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if aprobadas == total else 1


if __name__ == "__main__":
    sys.exit(main())
