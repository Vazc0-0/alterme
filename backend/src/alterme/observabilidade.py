"""Observabilidade simples, sem serviço externo: logs com tempo e um painel de métricas.

- Cada requisição ganha um `X-Request-ID` e uma linha de log com rota, status e duração.
- Cada chamada ao LLM registra modelo, sucesso/erro e latência (inclui as trocas de modelo).
- Cada agente registra quantas vezes rodou e quanto tempo levou.
Tudo fica em memória e aparece em GET /v1/metricas. LOG_FORMATO=json deixa os logs em JSON.
"""

import json
import logging
import threading
import time
from collections import defaultdict
from contextlib import contextmanager
from datetime import UTC, datetime


class _Contador:
    __slots__ = ("total", "erros", "ms_total", "ms_max")

    def __init__(self) -> None:
        self.total = 0
        self.erros = 0
        self.ms_total = 0.0
        self.ms_max = 0.0

    def registrar(self, ms: float, erro: bool) -> None:
        self.total += 1
        self.erros += int(erro)
        self.ms_total += ms
        self.ms_max = max(self.ms_max, ms)

    def resumo(self) -> dict:
        media = self.ms_total / self.total if self.total else 0
        return {
            "total": self.total,
            "erros": self.erros,
            "ms_medio": round(media, 1),
            "ms_max": round(self.ms_max, 1),
        }


class Metricas:
    def __init__(self) -> None:
        self._trava = threading.Lock()
        self.reiniciar()

    def reiniciar(self) -> None:
        self.desde = datetime.now(UTC)
        self._grupos: dict[str, dict[str, _Contador]] = defaultdict(lambda: defaultdict(_Contador))

    def registrar(self, grupo: str, nome: str, ms: float, erro: bool = False) -> None:
        with self._trava:
            self._grupos[grupo][nome].registrar(ms, erro)

    @contextmanager
    def medir(self, grupo: str, nome: str):
        inicio = time.perf_counter()
        erro = False
        try:
            yield
        except Exception:
            erro = True
            raise
        finally:
            self.registrar(grupo, nome, (time.perf_counter() - inicio) * 1000, erro)

    def painel(self) -> dict:
        with self._trava:
            return {
                "desde": self.desde.isoformat(),
                **{
                    grupo: {nome: c.resumo() for nome, c in sorted(itens.items())}
                    for grupo, itens in sorted(self._grupos.items())
                },
            }


metricas = Metricas()


class FormatoJSON(logging.Formatter):
    def format(self, registro: logging.LogRecord) -> str:
        dados = {
            "quando": datetime.fromtimestamp(registro.created, UTC).isoformat(),
            "nivel": registro.levelname,
            "origem": registro.name,
            "mensagem": registro.getMessage(),
        }
        for campo in ("request_id", "rota", "status", "ms"):
            if hasattr(registro, campo):
                dados[campo] = getattr(registro, campo)
        if registro.exc_info:
            dados["erro"] = self.formatException(registro.exc_info)
        return json.dumps(dados, ensure_ascii=False)


def configurar_logs(formato: str = "texto") -> None:
    raiz = logging.getLogger()
    raiz.setLevel(logging.INFO)
    manipulador = logging.StreamHandler()
    if formato == "json":
        manipulador.setFormatter(FormatoJSON())
    else:
        manipulador.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    raiz.handlers = [manipulador]
