# Importa os bancos de questões de todas as 13 disciplinas da pasta database/
from database import (
    QUESTOES_LOGICA,
    QUESTOES_PYTHON,
    QUESTOES_ORG_COMPUTADORES,
    QUESTOES_BANCO_DADOS,
    QUESTOES_EMPREENDEDORISMO,
    QUESTOES_UI_UX,
    QUESTOES_REQUISITOS,
    QUESTOES_MOBILE,
    QUESTOES_IOT,
    QUESTOES_AGENTES_IA,
    QUESTOES_BI_BIG_DATA,
    QUESTOES_FUNDAMENTOS_IA,
    QUESTOES_APLICACOES_IA,
)

# Mapa centralizado ligando cada chave de disciplina ao seu título e lista de questões
BANCOS_QUESTOES = {
    "logica": {
        "titulo": "01 • Lógica de Programação com Python",
        "questoes": QUESTOES_LOGICA,
    },
    "python": {
        "titulo": "02 • Programação Python",
        "questoes": QUESTOES_PYTHON,
    },
    "org_computadores": {
        "titulo": "03 • Organização de Computadores",
        "questoes": QUESTOES_ORG_COMPUTADORES,
    },
    "banco_dados": {
        "titulo": "04 • Banco de Dados com Python",
        "questoes": QUESTOES_BANCO_DADOS,
    },
    "empreendedorismo": {
        "titulo": "05 • Empreendedorismo e Gerência de Projetos",
        "questoes": QUESTOES_EMPREENDEDORISMO,
    },
    "ui_ux": {
        "titulo": "06 • Projeto UI / UX",
        "questoes": QUESTOES_UI_UX,
    },
    "analise_requisitos": {
        "titulo": "07 • Análise de Requisitos",
        "questoes": QUESTOES_REQUISITOS,
    },
    "mobile": {
        "titulo": "08 • Desenvolvimento de Aplicativos Mobile",
        "questoes": QUESTOES_MOBILE,
    },
    "iot": {
        "titulo": "09 • Internet das Coisas (IoT)",
        "questoes": QUESTOES_IOT,
    },
    "agentes_ia": {
        "titulo": "10 • Agentes de IA",
        "questoes": QUESTOES_AGENTES_IA,
    },
    "bi_big_data": {
        "titulo": "11 • BI & Big Data",
        "questoes": QUESTOES_BI_BIG_DATA,
    },
    "fundamentos_ia": {
        "titulo": "12 • Fundamentos de IA e LLM (Módulo 1)",
        "questoes": QUESTOES_FUNDAMENTOS_IA,
    },
    "aplicacoes_ia": {
        "titulo": "13 • Programando Aplicações com IA",
        "questoes": QUESTOES_APLICACOES_IA,
    },
}
