from datetime import datetime
from zoneinfo import ZoneInfo

from alterme.agentes.datas import contexto_de_datas


def test_tabela_de_datas_numa_sexta():
    texto = contexto_de_datas(datetime(2026, 11, 27, 14, 0, tzinfo=ZoneInfo("America/Sao_Paulo")))
    assert "hoje = 2026-11-27" in texto
    assert "amanhã = 2026-11-28" in texto
    assert "- segunda = 2026-11-30" in texto
    assert "- sexta = 2026-12-04" in texto  # nunca hoje
    assert "- sexta = 2026-11-27" not in texto
