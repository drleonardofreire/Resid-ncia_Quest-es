import json
import os


ARQUIVO_DESEMPENHO = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "desempenho.json",
)


def _registro_vazio():
    return {"acessos": 0, "acertos": 0, "erros": 0}


class GerenciadorDesempenho:
    """Controla e persiste estatísticas de acessos e acertos por disciplina."""

    def __init__(self, chaves_disciplinas, caminho_arquivo=ARQUIVO_DESEMPENHO):
        self.chaves_disciplinas = list(chaves_disciplinas)
        self.caminho_arquivo = caminho_arquivo
        self.dados = {chave: _registro_vazio() for chave in self.chaves_disciplinas}
        self.carregar()

    def carregar(self):
        """Carrega o histórico salvo em JSON, mantendo compatibilidade com novas disciplinas."""
        base = {chave: _registro_vazio() for chave in self.chaves_disciplinas}
        if os.path.exists(self.caminho_arquivo):
            try:
                with open(self.caminho_arquivo, "r", encoding="utf-8") as f:
                    salvo = json.load(f)
                if isinstance(salvo, dict):
                    disciplinas_salvas = salvo.get("disciplinas", salvo)
                    if isinstance(disciplinas_salvas, dict):
                        for chave in self.chaves_disciplinas:
                            item = disciplinas_salvas.get(chave, {})
                            if isinstance(item, dict):
                                base[chave] = {
                                    "acessos": max(0, int(item.get("acessos", 0))),
                                    "acertos": max(0, int(item.get("acertos", 0))),
                                    "erros": max(0, int(item.get("erros", 0))),
                                }
            except (OSError, ValueError, TypeError):
                pass
        self.dados = base

    def salvar(self):
        """Salva o histórico atual no arquivo JSON."""
        payload = {"disciplinas": self.dados}
        try:
            pasta = os.path.dirname(self.caminho_arquivo)
            if pasta:
                os.makedirs(pasta, exist_ok=True)
            with open(self.caminho_arquivo, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def registrar_acesso(self, chave_disciplina):
        """Incrementa o contador de acessos da disciplina e persiste em disco."""
        if chave_disciplina not in self.dados:
            self.dados[chave_disciplina] = _registro_vazio()
        self.dados[chave_disciplina]["acessos"] += 1
        self.salvar()

    def registrar_resposta(self, chave_disciplina, acertou):
        """Registra um acerto ou erro na disciplina e persiste em disco."""
        if chave_disciplina not in self.dados:
            self.dados[chave_disciplina] = _registro_vazio()
        if acertou:
            self.dados[chave_disciplina]["acertos"] += 1
        else:
            self.dados[chave_disciplina]["erros"] += 1
        self.salvar()

    def zerar(self):
        """Zera todos os contadores de acessos, acertos e erros e salva em disco."""
        self.dados = {chave: _registro_vazio() for chave in self.chaves_disciplinas}
        self.salvar()

    def obter_resumo(self):
        """Retorna métricas consolidadas (gerais e por disciplina) com quantidades e porcentagens."""
        total_disciplinas = len(self.chaves_disciplinas)
        total_acessos = sum(self.dados[c]["acessos"] for c in self.chaves_disciplinas)
        total_acertos = sum(self.dados[c]["acertos"] for c in self.chaves_disciplinas)
        total_erros = sum(self.dados[c]["erros"] for c in self.chaves_disciplinas)
        total_respondidas = total_acertos + total_erros
        disciplinas_acessadas = sum(
            1 for c in self.chaves_disciplinas if self.dados[c]["acessos"] > 0
        )

        pct_acertos_geral = (
            (total_acertos / total_respondidas) * 100.0 if total_respondidas > 0 else 0.0
        )
        pct_cobertura_acessos = (
            (disciplinas_acessadas / total_disciplinas) * 100.0
            if total_disciplinas > 0
            else 0.0
        )

        por_disciplina = {}
        for chave in self.chaves_disciplinas:
            item = self.dados[chave]
            acessos = item["acessos"]
            acertos = item["acertos"]
            erros = item["erros"]
            respondidas = acertos + erros

            pct_acertos = (acertos / respondidas) * 100.0 if respondidas > 0 else 0.0
            pct_acessos = (acessos / total_acessos) * 100.0 if total_acessos > 0 else 0.0

            por_disciplina[chave] = {
                "acessos": acessos,
                "pct_acessos": pct_acessos,
                "acertos": acertos,
                "erros": erros,
                "respondidas": respondidas,
                "pct_acertos": pct_acertos,
            }

        return {
            "total_acessos": total_acessos,
            "disciplinas_acessadas": disciplinas_acessadas,
            "total_disciplinas": total_disciplinas,
            "pct_cobertura_acessos": pct_cobertura_acessos,
            "total_acertos": total_acertos,
            "total_erros": total_erros,
            "total_respondidas": total_respondidas,
            "pct_acertos_geral": pct_acertos_geral,
            "por_disciplina": por_disciplina,
        }
