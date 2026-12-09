# Reúne, combina e renumera sequencialmente os bancos de questões da pasta database/
from database.questoes_logica_programacao import QUESTOES_LOGICA
from database.questoes_python import QUESTOES_PYTHON
from database.questoes_org_computadores import QUESTOES_ORG_COMPUTADORES
from database.questoes_banco_dados import QUESTOES_BANCO_DADOS
from database.questoes_empreendedorismo import QUESTOES_EMPREENDEDORISMO
from database.questoes_ui_ux import QUESTOES_UI_UX
from database.questoes_requisitos import QUESTOES_REQUISITOS
from database.questoes_mobile import QUESTOES_MOBILE
from database.questoes_iot import QUESTOES_IOT
from database.questoes_agentes_ia_p1 import QUESTOES_AGENTES_IA_P1
from database.questoes_bi_caderno import QUESTOES_BI_BIG_DATA
from database.questoes_ia_lote11 import QUESTOES_IA_LOTE11
from database.questoes_aplicacoes_ia import QUESTOES_APLICACOES_IA


def _combinar_e_renumerar(*listas):
    """Une múltiplos lotes já deduplicados e renumera cada questão sequencialmente (01, 02, ...)."""
    combinadas = []
    for lista in listas:
        for q in lista:
            copia = dict(q)
            copia["numero"] = f"{len(combinadas) + 1:02d}"
            combinadas.append(copia)
    return combinadas


# Card 03 — Organização de Computadores: arquivo único consolidado = 127

# Card 04 — Banco de Dados com Python: arquivo único consolidado = 105

# Card 06 — Projeto UI / UX: arquivo único consolidado = 55

# Card 07 — Análise de Requisitos: arquivo único consolidado = 45

# Card 08 — Desenvolvimento de Aplicativos Mobile: arquivo único consolidado = 43

# Card 09 — Internet das Coisas (IoT): arquivo único consolidado = 170

# Card 10 — Agentes de IA: arquivo único consolidado = 157
QUESTOES_AGENTES_IA = _combinar_e_renumerar(
    QUESTOES_AGENTES_IA_P1,
)

# Card 11 — BI & Big Data: arquivo único consolidado = 132

# Card 12 — Fundamentos de IA e LLMs (Módulo 1): arquivo único consolidado = 56
QUESTOES_FUNDAMENTOS_IA = _combinar_e_renumerar(
    QUESTOES_IA_LOTE11,
)

__all__ = [
    "QUESTOES_LOGICA",
    "QUESTOES_PYTHON",
    "QUESTOES_ORG_COMPUTADORES",
    "QUESTOES_BANCO_DADOS",
    "QUESTOES_EMPREENDEDORISMO",
    "QUESTOES_UI_UX",
    "QUESTOES_REQUISITOS",
    "QUESTOES_MOBILE",
    "QUESTOES_IOT",
    "QUESTOES_AGENTES_IA",
    "QUESTOES_BI_BIG_DATA",
    "QUESTOES_FUNDAMENTOS_IA",
    "QUESTOES_APLICACOES_IA",
]
