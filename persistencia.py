from datetime import datetime, timezone
import os
import sqlite3


ARQUIVO_BANCO_QUIZ = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "progresso_quiz.db",
)


def gerar_id_questao(chave_disciplina, numero):
    """Gera um identificador único e estável para cada questão (disciplina:numero)."""
    return f"{chave_disciplina}:{str(numero).strip()}"


class GerenciadorPersistenciaQuiz:
    """Persiste permanentemente em SQLite o histórico de questões acertadas e erradas."""

    def __init__(self, caminho_banco=ARQUIVO_BANCO_QUIZ):
        self.caminho_banco = caminho_banco
        self.registros = {}
        self.ids_acertadas = set()
        self.ids_erradas = set()
        self._inicializar_banco()
        self.carregar()

    def _conectar(self):
        return sqlite3.connect(self.caminho_banco, timeout=10.0)

    def _inicializar_banco(self):
        pasta = os.path.dirname(self.caminho_banco)
        if pasta:
            os.makedirs(pasta, exist_ok=True)
        with self._conectar() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS progresso_questoes (
                    questao_id TEXT PRIMARY KEY,
                    disciplina TEXT NOT NULL,
                    numero TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('acertada', 'errada')),
                    tentativas INTEGER NOT NULL DEFAULT 1,
                    acertada_em TEXT,
                    atualizada_em TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_progresso_disciplina_status
                ON progresso_questoes (disciplina, status)
                """
            )
            conn.commit()

    def carregar(self):
        """Carrega todos os registros salvos no SQLite para a memória."""
        registros = {}
        acertadas = set()
        erradas = set()
        with self._conectar() as conn:
            cursor = conn.execute(
                """
                SELECT questao_id, disciplina, numero, status, tentativas, acertada_em, atualizada_em
                FROM progresso_questoes
                """
            )
            for qid, disc, num, status, tentativas, acertada_em, atualizada_em in cursor:
                registros[qid] = {
                    "questao_id": qid,
                    "disciplina": disc,
                    "numero": num,
                    "status": status,
                    "tentativas": int(tentativas or 1),
                    "acertada_em": acertada_em,
                    "atualizada_em": atualizada_em,
                }
                if status == "acertada":
                    acertadas.add(qid)
                elif status == "errada":
                    erradas.add(qid)

        self.registros = registros
        self.ids_acertadas = acertadas
        self.ids_erradas = erradas

    @staticmethod
    def _agora_iso():
        return datetime.now(timezone.utc).isoformat()

    def registrar_acerto(self, chave_disciplina, numero):
        """Salva permanentemente a questão como acertada no SQLite."""
        qid = gerar_id_questao(chave_disciplina, numero)
        agora = self._agora_iso()
        with self._conectar() as conn:
            conn.execute(
                """
                INSERT INTO progresso_questoes
                    (questao_id, disciplina, numero, status, tentativas, acertada_em, atualizada_em)
                VALUES (?, ?, ?, 'acertada', 1, ?, ?)
                ON CONFLICT(questao_id) DO UPDATE SET
                    status = 'acertada',
                    tentativas = progresso_questoes.tentativas + 1,
                    acertada_em = COALESCE(progresso_questoes.acertada_em, excluded.acertada_em),
                    atualizada_em = excluded.atualizada_em
                """,
                (qid, chave_disciplina, str(numero).strip(), agora, agora),
            )
            conn.commit()

        anterior = self.registros.get(qid, {})
        self.registros[qid] = {
            "questao_id": qid,
            "disciplina": chave_disciplina,
            "numero": str(numero).strip(),
            "status": "acertada",
            "tentativas": int(anterior.get("tentativas", 0)) + 1,
            "acertada_em": anterior.get("acertada_em") or agora,
            "atualizada_em": agora,
        }
        self.ids_acertadas.add(qid)
        self.ids_erradas.discard(qid)
        return qid

    def registrar_erro(self, chave_disciplina, numero):
        """Salva permanentemente a questão como respondida incorretamente (continua visível no tema)."""
        qid = gerar_id_questao(chave_disciplina, numero)
        agora = self._agora_iso()
        with self._conectar() as conn:
            conn.execute(
                """
                INSERT INTO progresso_questoes
                    (questao_id, disciplina, numero, status, tentativas, acertada_em, atualizada_em)
                VALUES (?, ?, ?, 'errada', 1, NULL, ?)
                ON CONFLICT(questao_id) DO UPDATE SET
                    status = CASE
                        WHEN progresso_questoes.status = 'acertada' THEN 'acertada'
                        ELSE 'errada'
                    END,
                    tentativas = progresso_questoes.tentativas + 1,
                    atualizada_em = excluded.atualizada_em
                """,
                (qid, chave_disciplina, str(numero).strip(), agora),
            )
            conn.commit()

        if qid not in self.ids_acertadas:
            anterior = self.registros.get(qid, {})
            self.registros[qid] = {
                "questao_id": qid,
                "disciplina": chave_disciplina,
                "numero": str(numero).strip(),
                "status": "errada",
                "tentativas": int(anterior.get("tentativas", 0)) + 1,
                "acertada_em": None,
                "atualizada_em": agora,
            }
            self.ids_erradas.add(qid)
        return qid

    def remover_acerto(self, questao_id):
        """Remove uma questão dos acertos, fazendo-a voltar a aparecer normalmente no tema."""
        with self._conectar() as conn:
            conn.execute(
                "DELETE FROM progresso_questoes WHERE questao_id = ?",
                (questao_id,),
            )
            conn.commit()
        self.registros.pop(questao_id, None)
        self.ids_acertadas.discard(questao_id)
        self.ids_erradas.discard(questao_id)

    def zerar_tudo(self):
        """Remove todo o histórico de questões acertadas e erradas (reset explícito)."""
        with self._conectar() as conn:
            conn.execute("DELETE FROM progresso_questoes")
            conn.commit()
        self.registros.clear()
        self.ids_acertadas.clear()
        self.ids_erradas.clear()

    def esta_acertada(self, chave_disciplina, numero):
        return gerar_id_questao(chave_disciplina, numero) in self.ids_acertadas

    def filtrar_questoes_tema(self, chave_disciplina, questoes_originais):
        """
        Retorna apenas questões pendentes do tema (ocultando 100% das já acertadas).
        Prioriza questões respondidas incorretamente seguidas das ainda não respondidas/novas.
        """
        erradas = []
        nao_respondidas = []
        for q in questoes_originais:
            qid = gerar_id_questao(chave_disciplina, q["numero"])
            if qid in self.ids_acertadas:
                continue
            if qid in self.ids_erradas:
                erradas.append(q)
            else:
                nao_respondidas.append(q)
        return erradas + nao_respondidas

    def contar_tema(self, chave_disciplina, questoes_originais):
        """Retorna (pendentes, acertadas, erradas, total) para um tema."""
        total = len(questoes_originais)
        acertadas = 0
        erradas = 0
        for q in questoes_originais:
            qid = gerar_id_questao(chave_disciplina, q["numero"])
            if qid in self.ids_acertadas:
                acertadas += 1
            elif qid in self.ids_erradas:
                erradas += 1
        pendentes = total - acertadas
        return pendentes, acertadas, erradas, total

    def listar_acertadas(self, bancos_questoes, filtro_disciplina="todas"):
        """Lista todas as questões acertadas (mais recentes primeiro) com metadados completos."""
        itens = []
        for chave, banco in bancos_questoes.items():
            if filtro_disciplina != "todas" and chave != filtro_disciplina:
                continue
            titulo = banco["titulo"]
            for q in banco["questoes"]:
                qid = gerar_id_questao(chave, q["numero"])
                if qid in self.ids_acertadas:
                    reg = self.registros.get(qid, {})
                    itens.append(
                        {
                            "questao_id": qid,
                            "disciplina": chave,
                            "titulo_disciplina": titulo,
                            "questao": q,
                            "acertada_em": reg.get("acertada_em") or "",
                        }
                    )
        itens.sort(key=lambda item: item["acertada_em"], reverse=True)
        return itens
