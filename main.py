import ast
import os
import traceback

# Compatibilidade com Python 3.14+ no Android (onde ast.Str/Num/Bytes e ast.Constant.s/.n
# foram removidos e ainda são consultados pelo parser de f-strings do Kivy no python-for-android)
if not hasattr(ast.Constant, "s"):
    ast.Constant.s = property(
        lambda self: self.value,
        lambda self, v: setattr(self, "value", v),
    )
if not hasattr(ast.Constant, "n"):
    ast.Constant.n = property(
        lambda self: self.value,
        lambda self, v: setattr(self, "value", v),
    )
if not hasattr(ast, "Str"):
    class _AstCompatMeta(type):
        def __instancecheck__(cls, inst):
            if not isinstance(inst, ast.Constant):
                return False
            return isinstance(inst.value, cls._tipos) and not isinstance(
                inst.value, cls._excluir
            )

    class _AstStr(ast.Constant, metaclass=_AstCompatMeta):
        _tipos = (str,)
        _excluir = ()

    class _AstBytes(ast.Constant, metaclass=_AstCompatMeta):
        _tipos = (bytes,)
        _excluir = ()

    class _AstNum(ast.Constant, metaclass=_AstCompatMeta):
        _tipos = (int, float, complex)
        _excluir = (bool,)

    class _AstNameConstant(ast.Constant, metaclass=_AstCompatMeta):
        _tipos = (bool, type(None))
        _excluir = ()

    class _AstEllipsis(ast.Constant, metaclass=_AstCompatMeta):
        _tipos = (type(...),)
        _excluir = ()

    ast.Str = _AstStr
    ast.Bytes = _AstBytes
    ast.Num = _AstNum
    ast.NameConstant = _AstNameConstant
    ast.Ellipsis = _AstEllipsis

from kivy.utils import platform

IS_MOBILE = platform in ("android", "ios")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Define o nível de log apenas no desktop (no Android mantém log completo no Logcat)
if not IS_MOBILE:
    os.environ["KIVY_LOG_LEVEL"] = "error"


def _exibir_erro_mobile(erro_txt):
    """Exibe qualquer erro inesperado em tela limpa e opaca no celular, sem widgets antigos ativos."""
    from kivy.app import App as _FallbackKivyApp
    from kivy.core.window import Window as _FallbackWindow
    from kivy.graphics import Color as _Color, Rectangle as _Rectangle
    from kivy.uix.label import Label as _FallbackLabel
    from kivy.uix.scrollview import ScrollView as _FallbackScroll

    try:
        from kivymd.uix.behaviors.hover_behavior import HoverBehavior as _HB

        def on_mouse_update(self, *args):
            return

        _HB.on_mouse_update = on_mouse_update
    except Exception:
        pass

    try:
        for child in list(_FallbackWindow.children):
            _FallbackWindow.remove_widget(child)
    except Exception:
        pass

    class _TelaErroApp(_FallbackKivyApp):
        def build(self):
            sv = _FallbackScroll()
            with sv.canvas.before:
                _Color(0.07, 0.09, 0.13, 1)
                rect = _Rectangle(pos=sv.pos, size=sv.size)
            sv.bind(
                pos=lambda inst, val: setattr(rect, "pos", val),
                size=lambda inst, val: setattr(rect, "size", val),
            )
            lbl = _FallbackLabel(
                text="Erro ao iniciar app:\n\n" + str(erro_txt),
                color=(1, 1, 1, 1),
                size_hint_y=None,
                padding=(24, 24),
                halign="left",
                valign="top",
            )
            lbl.bind(
                width=lambda inst, w: setattr(inst, "text_size", (max(100, w - 48), None)),
                texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + 48),
            )
            sv.add_widget(lbl)
            return sv

    _TelaErroApp().run()


_ERRO_IMPORTACAO = None

# Configurações iniciais da janela (apenas no desktop para simular celular)
if not IS_MOBILE:
    from kivy.config import Config
    Config.set("graphics", "width", "390")       # Largura simulando tela de celular
    Config.set("graphics", "height", "700")      # Altura simulando tela de celular
    Config.set("graphics", "resizable", "0")     # Impede redimensionamento da janela

try:
    from kivy.clock import Clock
    from kivy.core.window import Window
    from kivy.lang import Builder
    from kivy.lang.parser import ParserRuleProperty
    from kivy.metrics import dp
    from kivy.properties import BooleanProperty, NumericProperty, StringProperty
    from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
    # Importação do ScrollView (usado na TelaPrincipal do arquivo layout.kv para rolar os cards)
    from kivy.uix.scrollview import ScrollView

    from kivymd.app import MDApp
    from kivymd.uix.behaviors.hover_behavior import HoverBehavior
    from kivymd.uix.card import MDCard
    from desempenho import ARQUIVO_DESEMPENHO, GerenciadorDesempenho
    from persistencia import ARQUIVO_BANCO_QUIZ, GerenciadorPersistenciaQuiz
    from questoes import BANCOS_QUESTOES         # Mapa com os bancos de questões de cada disciplina

    # Substitui o extrator de nomes de AST do Kivy por implementação 100% compatível com Python 3.13/3.14+
    def _get_names_py314(cls, node):
        if node is None:
            return
        if isinstance(node, ast.Name):
            yield node.id
        elif isinstance(node, ast.FormattedValue):
            yield from cls.get_names_from_expression(node.value)
        elif isinstance(node, (ast.JoinedStr, ast.BoolOp)):
            for n in node.values:
                yield from cls.get_names_from_expression(n)
        elif isinstance(node, ast.BinOp):
            yield from cls.get_names_from_expression(node.right)
            yield from cls.get_names_from_expression(node.left)
        elif isinstance(node, ast.IfExp):
            yield from cls.get_names_from_expression(node.test)
            yield from cls.get_names_from_expression(node.body)
            yield from cls.get_names_from_expression(node.orelse)
        elif isinstance(node, ast.Compare):
            yield from cls.get_names_from_expression(node.left)
            for comp in node.comparators:
                yield from cls.get_names_from_expression(comp)
        elif isinstance(node, ast.Subscript):
            yield from cls.get_names_from_expression(node.value)
            yield from cls.get_names_from_expression(node.slice)
        elif isinstance(node, ast.Slice):
            yield from cls.get_names_from_expression(node.lower)
            yield from cls.get_names_from_expression(node.upper)
            yield from cls.get_names_from_expression(node.step)
        elif isinstance(node, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
            for g in node.generators:
                yield from cls.get_names_from_expression(g.iter)
        elif isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            for elt in node.elts:
                yield from cls.get_names_from_expression(elt)
        elif isinstance(node, ast.Dict):
            for val in node.values:
                yield from cls.get_names_from_expression(val)
        elif isinstance(node, ast.UnaryOp):
            yield from cls.get_names_from_expression(node.operand)
        elif isinstance(node, ast.comprehension):
            yield from cls.get_names_from_expression(node.iter)
        elif isinstance(node, ast.Attribute):
            parts = []
            cur = node
            while isinstance(cur, ast.Attribute):
                parts.append(cur.attr)
                cur = cur.value
            if isinstance(cur, ast.Name):
                parts.append(cur.id)
                yield ".".join(reversed(parts))
        elif isinstance(node, ast.Call):
            yield from cls.get_names_from_expression(node.func)
            for arg in node.args:
                yield from cls.get_names_from_expression(arg)
            for kw in node.keywords:
                yield from cls.get_names_from_expression(kw.value)

    ParserRuleProperty.get_names_from_expression = classmethod(_get_names_py314)

    # No Android/iOS não há cursor de mouse: desativa o HoverBehavior (mantendo __name__ == "on_mouse_update"
    # exigido por kivy.weakmethod.WeakMethod em Window.bind) para impedir crashes disparados por _fix_mouse_pos.
    if IS_MOBILE:
        def on_mouse_update(self, *args):
            return

        HoverBehavior.on_mouse_update = on_mouse_update

    # Mantém _bg_color do MDCard sempre sincronizado com md_bg_color (evita card transparente ao soltar o toque no Android)
    _orig_mdcard_on_md_bg_color = MDCard.on_md_bg_color

    def _safe_mdcard_on_md_bg_color(self, instance, color):
        _orig_mdcard_on_md_bg_color(self, instance, color)
        if not getattr(self, "_state", 0.0):
            self._bg_color = color

    MDCard.on_md_bg_color = _safe_mdcard_on_md_bg_color

    # Evita que StateLayerBehavior._set_state_layer_color importe subpacotes não usados pelo app
    # (button, tab, textfield, navigationdrawer, appbar/asynckivy) a cada toque ou hover em MDCard.
    def _safe_mdcard_set_state_layer_color(self):
        if self.disabled:
            return
        target_color = self.theme_cls.onSurfaceColor
        if self._state == self.state_hover and self.focus_behavior:
            if (
                not self.focus_color
                or (self.theme_cls.dynamic_color and self.theme_focus_color == "Primary")
            ):
                self.state_layer_color = target_color[:-1] + [self._state]
            else:
                self.state_layer_color = self.focus_color
        elif self._state == self.state_press:
            self.state_layer_color = target_color[:-1] + [self._state]
        elif not self._state:
            self.state_layer_color = target_color[:-1] + [0.0]

    MDCard._set_state_layer_color = _safe_mdcard_set_state_layer_color

    # Evita que StateLayerBehavior.on_disabled importe subpacotes não usados (list -> fitimage -> behaviors.ios)
    # quando um MDCard é criado ou alterado com disabled=True no Android.
    def _safe_mdcard_on_disabled(self, instance, value):
        if value and not self._is_already_disabled:
            self._is_already_disabled = True
            self.state_layer_color = (
                {
                    "filled": self.theme_cls.surfaceColor[:-1]
                    + [self.card_filled_opacity_value_disabled_state_container],
                    "outlined": self.theme_cls.outlineColor[:-1]
                    + [self.card_outlined_opacity_value_disabled_state_container],
                    "elevated": self.theme_cls.surfaceVariantColor[:-1]
                    + [self.card_opacity_value_disabled_state_elevated_container],
                }.get(self.style, self.theme_cls.surfaceColor[:-1] + [0.38])
                if not self.md_bg_color_disabled
                else self.md_bg_color_disabled
            )
        elif not value and self._is_already_disabled:
            self.state_layer_color = self.theme_cls.transparentColor
            self._is_already_disabled = False

    MDCard.on_disabled = _safe_mdcard_on_disabled
except Exception:
    if not IS_MOBILE:
        raise
    _ERRO_IMPORTACAO = traceback.format_exc()
    ScreenManager = Screen = MDCard = MDApp = object
    SlideTransition = Builder = Window = Clock = None
    dp = lambda x: x
    BooleanProperty = NumericProperty = StringProperty = lambda *a, **kw: None
    ARQUIVO_DESEMPENHO = ""
    ARQUIVO_BANCO_QUIZ = ""
    GerenciadorDesempenho = None
    GerenciadorPersistenciaQuiz = None
    BANCOS_QUESTOES = {"logica": {"titulo": "", "questoes": []}}

# Usa Kaki (hot-reload) apenas no desktop quando disponível; no Android usa MDApp puro
if not IS_MOBILE:
    try:
        from kaki.app import App as _KakiApp
        USAR_KAKI = True
    except ImportError:
        _KakiApp = None
        USAR_KAKI = False
else:
    _KakiApp = None
    USAR_KAKI = False

# Define a posição inicial da janela apenas no computador
if not IS_MOBILE:
    Window.top = 50
    Window.left = 1000


class Gerenciador(ScreenManager):
    """Gerencia a navegação e as transições entre todas as telas do aplicativo."""

    # [TRANSIÇÃO TELA 1 -> TELA 2 | PASSO 3]
    # Recebe o nome da tela de destino ("pagina_card1") e a direção da animação ("left").
    def mudar_para(self, nome_tela, direcao="left"):
        """Troca para a tela informada aplicando uma animação de deslizamento."""
        # 1) Define o tipo de animação (SlideTransition = efeito de deslizar):
        #    - "left":  a tela atual sai para a esquerda e a nova tela entra pela direita (avançar)
        #    - "right": a tela atual sai para a direita e a nova tela entra pela esquerda (voltar)
        self.transition = SlideTransition(direction=direcao)

        # 2) Altera a propriedade "current" do ScreenManager para o "name" da tela desejada.
        #    O Kivy procura a Screen com name == nome_tela no layout.kv e executa a transição.
        self.current = nome_tela


class TelaPrincipal(Screen):
    """Tela inicial do app, exibindo cabeçalho, lista rolável (ScrollView) de disciplinas e rodapé."""
    pass


class TelaQuestoes(Screen):
    """Tela de resolução das questões de múltipla escolha das disciplinas ativas."""
    pass


class TelaDesempenho(Screen):
    """Tela que exibe o desempenho geral e por disciplina (acertos e acessos)."""
    pass


class TelaAcertos(Screen):
    """Seção dedicada às Questões Acertadas (Banco de Acertos / Revisão)."""
    pass


class ChipFiltroAcertos(MDCard):
    """Chip horizontal para filtrar as questões acertadas por tema."""

    chave_filtro = StringProperty("todas")
    titulo = StringProperty("Todos")
    ativo = BooleanProperty(False)


class CardQuestaoAcertada(MDCard):
    """Card exibindo uma questão acertada com gabarito, comentário e opção de devolução ao tema."""

    questao_id = StringProperty("")
    titulo_tema = StringProperty("")
    meta_questao = StringProperty("")
    enunciado = StringProperty("")
    texto_resposta_correta = StringProperty("")
    comentario = StringProperty("")


class CardDesempenhoDisciplina(MDCard):
    """Card reutilizável com estatísticas de acertos e acessos de uma disciplina."""

    chave_disciplina = StringProperty("")
    titulo = StringProperty("")
    texto_acertos = StringProperty("Acertos: 0/0 (0,0%)")
    texto_erros = StringProperty("Erros: 0")
    texto_acessos = StringProperty("Acessos: 0 (0,0%)")
    cor_acertos = StringProperty("#0B5369")
    progresso_acertos = NumericProperty(0.0)
    progresso_acessos = NumericProperty(0.0)


class TelaDisciplina(Screen):
    """Modelo genérico reutilizado pelas disciplinas ainda sem banco de questões cadastrado."""

    # Propriedade vinculada ao layout.kv para exibir dinamicamente o nome da disciplina
    titulo_disciplina = StringProperty("Disciplina")


_BASE_APP = (_KakiApp, MDApp) if USAR_KAKI else (MDApp,)


class MeuApp(*_BASE_APP):
    """Classe principal do aplicativo (KivyMD puro no Android e com Kaki hot-reload no PC)."""

    # Ativa o modo debug do Kaki apenas no desktop para recarregar o layout ao salvar layout.kv
    DEBUG = 1 if USAR_KAKI else 0

    # Arquivos .kv monitorados pelo hot-reload do Kaki
    KV_FILES = [
        os.path.join(BASE_DIR, "layout.kv"),
    ]

    # Mapeamento das classes Python usadas no layout.kv para recarregamento dinâmico
    CLASSES = {
        "Gerenciador": "main",
        "TelaPrincipal": "main",
        "TelaQuestoes": "main",
        "TelaDesempenho": "main",
        "TelaAcertos": "main",
        "ChipFiltroAcertos": "main",
        "CardQuestaoAcertada": "main",
        "CardDesempenhoDisciplina": "main",
        "TelaDisciplina": "main",
    }

    # Margens seguras (safe area) para não sobrepor barra de status nem barra de navegação do Android
    inset_topo = NumericProperty(0.0)
    inset_base = NumericProperty(0.0)

    # Controle de estado do simulado atual (disciplina ativa, lista de questões e índice)
    disciplina_atual = "logica"
    questoes_atuais = BANCOS_QUESTOES["logica"]["questoes"]
    indice_questao_atual = 0
    ja_respondeu = False
    _questao_acertada_atual = False
    confirmando_zerar = False
    filtro_acertos_atual = "todas"
    _limite_acertos_visiveis = 25
    _kv_carregado = False
    _teclado_vinculado = False
    _insets_vinculados = False

    def _atualizar_insets_sistema(self, *args):
        """Calcula a altura real da Status Bar / câmera frontal e da Navigation Bar no Android."""
        if not IS_MOBILE:
            self.inset_topo = 0.0
            self.inset_base = 0.0
            return

        topo_min = dp(36)
        base_min = dp(48)
        topo_px = 0
        base_px = 0

        try:
            from jnius import autoclass

            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            BuildVersion = autoclass("android.os.Build$VERSION")
            activity = PythonActivity.mActivity
            if activity is not None:
                res = activity.getResources()
                if res is not None:
                    sb_id = res.getIdentifier("status_bar_height", "dimen", "android")
                    if sb_id > 0:
                        topo_px = max(topo_px, int(res.getDimensionPixelSize(sb_id)))
                    nb_id = res.getIdentifier("navigation_bar_height", "dimen", "android")
                    if nb_id > 0:
                        base_px = max(base_px, int(res.getDimensionPixelSize(nb_id)))

                window = activity.getWindow()
                decor = window.getDecorView() if window is not None else None
                root_insets = decor.getRootWindowInsets() if decor is not None else None
                if root_insets is not None:
                    sdk_int = int(BuildVersion.SDK_INT)
                    if sdk_int >= 30:
                        WindowInsetsType = autoclass("android.view.WindowInsets$Type")
                        mask = WindowInsetsType.systemBars() | WindowInsetsType.displayCutout()
                        ins = root_insets.getInsets(mask)
                        if ins is not None:
                            topo_px = max(topo_px, int(ins.top))
                            base_px = max(base_px, int(ins.bottom))
                    else:
                        topo_px = max(topo_px, int(root_insets.getSystemWindowInsetTop()))
                        base_px = max(base_px, int(root_insets.getSystemWindowInsetBottom()))
        except Exception as exc:
            print(f"[INSETS] Usando margem segura padrão: {exc}")

        self.inset_topo = float(max(topo_min, topo_px) + dp(6))
        self.inset_base = float(max(base_min, base_px) + dp(6))

    def _caminho_arquivo_desempenho(self):
        """Usa user_data_dir no Android (pasta gravável persistente) e pasta local no PC."""
        if IS_MOBILE:
            return os.path.join(self.user_data_dir, "desempenho.json")
        return ARQUIVO_DESEMPENHO

    def _caminho_banco_quiz(self):
        """Usa user_data_dir no Android (pasta gravável persistente) e pasta local no PC."""
        if IS_MOBILE:
            return os.path.join(self.user_data_dir, "progresso_quiz.db")
        return ARQUIVO_BANCO_QUIZ

    def _ao_pressionar_tecla(self, window, key, *args):
        """Trata o botão Voltar físico/gesto do Android (keycode 27)."""
        if key == 27 and hasattr(self, "gerenciador") and self.gerenciador:
            if self.gerenciador.current != "tela_principal":
                self._resetar_botao_zerar()
                self.gerenciador.mudar_para("tela_principal", direcao="right")
                return True
        return False

    def build(self):
        """Ponto de entrada padrão do MDApp (usado no Android ou sem Kaki)."""
        if USAR_KAKI:
            return super().build()
        if not self._kv_carregado:
            Builder.load_file(os.path.join(BASE_DIR, "layout.kv"))
            self._kv_carregado = True
        return self.build_app()

    def build_app(self):
        """Constrói e retorna o widget raiz (Gerenciador de telas) do aplicativo."""
        self.theme_cls.theme_style = "Light"
        self.theme_cls.theme_style_switch_animation = False
        self.desempenho = GerenciadorDesempenho(
            BANCOS_QUESTOES.keys(),
            caminho_arquivo=self._caminho_arquivo_desempenho(),
        )
        self.persistencia = GerenciadorPersistenciaQuiz(
            caminho_banco=self._caminho_banco_quiz(),
        )
        if not self._teclado_vinculado:
            Window.bind(on_keyboard=self._ao_pressionar_tecla)
            self._teclado_vinculado = True
        if IS_MOBILE:
            self._atualizar_insets_sistema()
            Clock.schedule_once(self._atualizar_insets_sistema, 0.15)
            Clock.schedule_once(self._atualizar_insets_sistema, 0.6)
            if not self._insets_vinculados:
                Window.bind(on_resize=self._atualizar_insets_sistema)
                self._insets_vinculados = True
        # Guarda a instância do Gerenciador em self.gerenciador para permitir
        # trocar de tela e acessar os ids dos widgets a partir dos métodos do app
        self.gerenciador = Gerenciador()
        self.atualizar_contadores_temas()
        return self.gerenciador

    def atualizar_contadores_temas(self):
        """Atualiza nos 13 cards da TelaPrincipal quantas questões pendentes restam em cada tema."""
        if not hasattr(self, "gerenciador") or not self.gerenciador or not hasattr(self, "persistencia"):
            return
        ids = self.gerenciador.ids
        for idx, (chave, banco) in enumerate(BANCOS_QUESTOES.items(), 1):
            lbl_id = f"lbl_qtd_{chave}"
            if lbl_id not in ids:
                continue
            pendentes, acertadas, _, total = self.persistencia.contar_tema(chave, banco["questoes"])
            prefixo = f"{idx:02d}"
            if pendentes == 0 and total > 0:
                ids[lbl_id].text = f"{prefixo} • CONCLUÍDA ({total})"
            elif acertadas > 0:
                ids[lbl_id].text = f"{prefixo} • {pendentes} PENDENTES ({total})"
            else:
                ids[lbl_id].text = f"{prefixo} • {total} QUESTÕES"

    # [TRANSIÇÃO TELA 1 -> TELA 2 | PASSO 2]
    # Chamado pelo on_release dos cards com questões cadastradas em layout.kv.
    def abrir_disciplina(self, chave_disciplina):
        """Filtra apenas questões não respondidas ou erradas do tema e abre a Tela 2."""
        if chave_disciplina not in BANCOS_QUESTOES:
            return
        banco = BANCOS_QUESTOES[chave_disciplina]
        self.disciplina_atual = chave_disciplina
        self.questoes_atuais = self.persistencia.filtrar_questoes_tema(
            chave_disciplina,
            banco["questoes"],
        )
        self.desempenho.registrar_acesso(chave_disciplina)
        self._resetar_botao_zerar()

        # 1) Atualiza o título da disciplina exibido na Tela 2 e reinicia para a 1ª pendente
        self.gerenciador.ids.lbl_titulo_disciplina.text = banco["titulo"]
        self.indice_questao_atual = 0

        # 2) Preenche os widgets da Tela 2 (enunciado, alternativas, contador) via self.gerenciador.ids
        #    ANTES da transição acontecer, para a tela já aparecer pronta na animação
        self.carregar_questao()

        # 3) Pede ao Gerenciador para deslizar para a tela cujo name é "pagina_card1" (Tela 2)
        self.gerenciador.mudar_para("pagina_card1", direcao="left")

    def abrir_logica_programacao(self):
        """Atalho mantido por compatibilidade para abrir a disciplina 01 (Lógica de Programação)."""
        self.abrir_disciplina("logica")

    def _exibir_tema_concluido(self):
        """Exibe mensagem quando todas as questões do tema já foram acertadas."""
        ids = self.gerenciador.ids
        self.ja_respondeu = True
        self._questao_acertada_atual = False
        ids.lbl_contador_questao.text = "Tema Concluído"
        ids.lbl_nivel_questao.text = "100%"
        ids.lbl_enunciado.text = (
            "Parabéns! Você já acertou todas as questões disponíveis deste tema.\n\n"
            "Todas as questões acertadas ficam salvas na seção 'Acertos' (no rodapé), "
            "onde você pode revisá-las ou devolvê-las ao tema quando desejar."
        )
        for letra in ["A", "B", "C", "D", "E"]:
            card = ids[f"card_alt_{letra}"]
            card.opacity = 0
            card.disabled = True
        ids.card_comentario.opacity = 0
        ids.lbl_comentario.text = ""
        if "scroll_questoes" in ids:
            ids.scroll_questoes.scroll_y = 1

    def carregar_questao(self):
        """Preenche os labels e restaura as cores das alternativas para a questão pendente atual."""
        self.ja_respondeu = False
        self._questao_acertada_atual = False
        if not self.questoes_atuais:
            self._exibir_tema_concluido()
            return

        if self.indice_questao_atual >= len(self.questoes_atuais):
            self.indice_questao_atual = len(self.questoes_atuais) - 1
        if self.indice_questao_atual < 0:
            self.indice_questao_atual = 0

        q = self.questoes_atuais[self.indice_questao_atual]
        total_pendentes = len(self.questoes_atuais)
        posicao = self.indice_questao_atual + 1

        # Atalho para acessar os widgets definidos com 'id' no layout.kv
        ids = self.gerenciador.ids

        # Atualiza contador, nível de dificuldade e enunciado
        ids.lbl_contador_questao.text = f"Q{q['numero']} ({posicao}/{total_pendentes})"
        ids.lbl_nivel_questao.text = q["nivel"]
        ids.lbl_enunciado.text = q["enunciado"]

        # Atualiza o texto e reseta o estilo visual das alternativas de A até E
        for letra in ["A", "B", "C", "D", "E"]:
            card = ids[f"card_alt_{letra}"]
            label = ids[f"lbl_alt_{letra}"]

            card.opacity = 1
            card.disabled = False
            card.theme_bg_color = "Custom"
            card.md_bg_color = "#FFFFFF"
            card._bg_color = "#FFFFFF"
            card.theme_line_color = "Custom"
            card.line_color = [0, 0, 0, 0]
            label.text = f"{letra}) {q['alternativas'][letra]}"
            label.text_color = "#1E293B"
            label.bold = False

        # Oculta o card de comentário/gabarito até o usuário escolher uma alternativa
        ids.card_comentario.opacity = 0
        ids.card_comentario.theme_bg_color = "Custom"
        ids.card_comentario.md_bg_color = "#E0F2FE"
        ids.card_comentario._bg_color = "#E0F2FE"
        ids.card_comentario.line_color = [0, 0, 0, 0]
        ids.lbl_comentario.text_color = "#0B5369"
        ids.lbl_comentario.text = ""

        # Retorna a rolagem da tela de questões para o topo ao carregar uma nova questão
        if "scroll_questoes" in ids:
            ids.scroll_questoes.scroll_y = 1

    def responder_questao(self, letra_escolhida):
        """Valida a resposta selecionada, persiste acerto/erro no SQLite e exibe comentário."""
        # Impede responder a mesma questão mais de uma vez ou com tema vazio
        if self.ja_respondeu or not self.questoes_atuais:
            return
        self.ja_respondeu = True

        q = self.questoes_atuais[self.indice_questao_atual]
        correta = q["correta"]
        acertou = letra_escolhida == correta
        self.desempenho.registrar_resposta(self.disciplina_atual, acertou)
        if acertou:
            self.persistencia.registrar_acerto(self.disciplina_atual, q["numero"])
            self._questao_acertada_atual = True
        else:
            self.persistencia.registrar_erro(self.disciplina_atual, q["numero"])
            self._questao_acertada_atual = False
        self.atualizar_contadores_temas()
        ids = self.gerenciador.ids

        # Destaca em verde suave com borda verde e texto escuro legível a alternativa correta
        card_correta = ids[f"card_alt_{correta}"]
        card_correta.theme_bg_color = "Custom"
        card_correta.md_bg_color = "#DCFCE7"
        card_correta._bg_color = "#DCFCE7"
        card_correta.theme_line_color = "Custom"
        card_correta.line_color = "#16A34A"
        ids[f"lbl_alt_{correta}"].text_color = "#14532D"
        ids[f"lbl_alt_{correta}"].bold = True

        # Se o usuário errou, destaca em vermelho suave a alternativa marcada
        if letra_escolhida != correta:
            card_errada = ids[f"card_alt_{letra_escolhida}"]
            card_errada.theme_bg_color = "Custom"
            card_errada.md_bg_color = "#FEE2E2"
            card_errada._bg_color = "#FEE2E2"
            card_errada.theme_line_color = "Custom"
            card_errada.line_color = "#DC2626"
            ids[f"lbl_alt_{letra_escolhida}"].text_color = "#991B1B"
            ids.card_comentario.theme_bg_color = "Custom"
            ids.card_comentario.md_bg_color = "#FEF2F2"
            ids.card_comentario._bg_color = "#FEF2F2"
            ids.card_comentario.line_color = "#EF4444"
            ids.lbl_comentario.text_color = "#7F1D1D"
            status = f"Você marcou {letra_escolhida}. Gabarito: {correta}."
        else:
            ids.card_comentario.theme_bg_color = "Custom"
            ids.card_comentario.md_bg_color = "#DCFCE7"
            ids.card_comentario._bg_color = "#DCFCE7"
            ids.card_comentario.line_color = "#16A34A"
            ids.lbl_comentario.text_color = "#14532D"
            status = (
                f"Parabéns! Você acertou (Alternativa {correta}).\n"
                "Questão salva em 'Questões Acertadas' e removida da fila pendente."
            )

        # Exibe o feedback e o comentário detalhado da questão
        ids.lbl_comentario.text = f"{status}\n\nComentário: {q['comentario']}"
        ids.card_comentario.opacity = 1

    def proxima_questao(self):
        """Avança para a próxima questão pendente, removendo da fila se acabou de ser acertada."""
        if not self.questoes_atuais:
            self._exibir_tema_concluido()
            return
        if self._questao_acertada_atual:
            self.questoes_atuais.pop(self.indice_questao_atual)
            self._questao_acertada_atual = False
            if not self.questoes_atuais:
                self._exibir_tema_concluido()
                return
            if self.indice_questao_atual >= len(self.questoes_atuais):
                self.indice_questao_atual = len(self.questoes_atuais) - 1
            self.carregar_questao()
            return
        if self.indice_questao_atual < len(self.questoes_atuais) - 1:
            self.indice_questao_atual += 1
            self.carregar_questao()

    def questao_anterior(self):
        """Retorna para a questão pendente anterior da disciplina atual."""
        if not self.questoes_atuais:
            return
        if self._questao_acertada_atual:
            self.questoes_atuais.pop(self.indice_questao_atual)
            self._questao_acertada_atual = False
            if not self.questoes_atuais:
                self._exibir_tema_concluido()
                return
        if self.indice_questao_atual > 0:
            self.indice_questao_atual -= 1
        self.carregar_questao()

    @staticmethod
    def _formatar_pct(valor):
        """Formata um percentual com uma casa decimal no padrão brasileiro."""
        return f"{valor:.1f}%".replace(".", ",")

    @staticmethod
    def _cor_por_acerto(pct, respondidas):
        """Define a cor de destaque de acordo com a taxa de acertos."""
        if respondidas == 0:
            return "#0B5369"
        if pct >= 70.0:
            return "#16A34A"
        if pct >= 40.0:
            return "#D97706"
        return "#DC2626"

    def _resetar_botao_zerar(self):
        """Restaura o botão Zerar para seu estado padrão."""
        self.confirmando_zerar = False
        if not hasattr(self, "gerenciador") or not self.gerenciador:
            return
        ids = self.gerenciador.ids
        if "btn_zerar_desempenho" in ids and "lbl_zerar_desempenho" in ids:
            btn = ids.btn_zerar_desempenho
            btn.theme_bg_color = "Custom"
            btn.md_bg_color = "#1B6B84"
            btn._bg_color = "#1B6B84"
            ids.lbl_zerar_desempenho.text = "Zerar"

    def solicitar_zerar_desempenho(self):
        """Exige confirmação em dois cliques antes de zerar o histórico salvo."""
        ids = self.gerenciador.ids
        if not self.confirmando_zerar:
            self.confirmando_zerar = True
            btn = ids.btn_zerar_desempenho
            btn.theme_bg_color = "Custom"
            btn.md_bg_color = "#DC2626"
            btn._bg_color = "#DC2626"
            ids.lbl_zerar_desempenho.text = "Confirmar?"
            return

        self.desempenho.zerar()
        self.persistencia.zerar_tudo()
        self.atualizar_contadores_temas()
        self._resetar_botao_zerar()
        self.atualizar_tela_desempenho()

    def atualizar_tela_desempenho(self):
        """Preenche o resumo geral e os cards por disciplina na tela de Desempenho."""
        resumo = self.desempenho.obter_resumo()
        ids = self.gerenciador.ids

        pct_acertos_geral = resumo["pct_acertos_geral"]
        cor_geral = self._cor_por_acerto(pct_acertos_geral, resumo["total_respondidas"])

        ids.lbl_resumo_pct_acertos.text = self._formatar_pct(pct_acertos_geral)
        ids.lbl_resumo_pct_acertos.text_color = cor_geral
        ids.lbl_resumo_qtd_acertos.text = (
            f"{resumo['total_acertos']} de {resumo['total_respondidas']} respondidas"
        )
        ids.lbl_resumo_erros.text = f"Erros: {resumo['total_erros']}"

        ids.lbl_resumo_qtd_acessos.text = str(resumo["total_acessos"])
        ids.lbl_resumo_pct_acessos.text = (
            f"{self._formatar_pct(resumo['pct_cobertura_acessos'])} dos cards"
        )
        ids.lbl_resumo_disciplinas_acessadas.text = (
            f"{resumo['disciplinas_acessadas']} de {resumo['total_disciplinas']} disciplinas"
        )

        container = ids.lista_desempenho_disciplinas
        container.clear_widgets()

        for chave, banco in BANCOS_QUESTOES.items():
            d = resumo["por_disciplina"][chave]
            pct_acertos_str = self._formatar_pct(d["pct_acertos"])
            pct_acessos_str = self._formatar_pct(d["pct_acessos"])
            cor_disc = self._cor_por_acerto(d["pct_acertos"], d["respondidas"])
            palavra_acesso = "acesso" if d["acessos"] == 1 else "acessos"

            card = CardDesempenhoDisciplina(
                chave_disciplina=chave,
                titulo=banco["titulo"],
                texto_acertos=f"Acertos: {d['acertos']}/{d['respondidas']} ({pct_acertos_str})",
                texto_erros=f"Erros: {d['erros']}",
                texto_acessos=(
                    f"Acessos: {d['acessos']} {palavra_acesso} ({pct_acessos_str} do total)"
                ),
                cor_acertos=cor_disc,
                progresso_acertos=d["pct_acertos"] / 100.0,
                progresso_acessos=d["pct_acessos"] / 100.0,
            )
            container.add_widget(card)

    def abrir_desempenho(self):
        """Atualiza os dados de desempenho e abre a tela de Desempenho."""
        self._resetar_botao_zerar()
        self.atualizar_tela_desempenho()
        if "scroll_desempenho" in self.gerenciador.ids:
            self.gerenciador.ids.scroll_desempenho.scroll_y = 1
        if self.gerenciador.current != "tela_desempenho":
            self.gerenciador.mudar_para("tela_desempenho", direcao="left")

    def _atualizar_chips_acertos(self):
        """Atualiza a barra de filtros por tema na tela Questões Acertadas."""
        ids = self.gerenciador.ids
        if "lista_filtros_acertos" not in ids:
            return
        container = ids.lista_filtros_acertos
        container.clear_widgets()

        filtros = [("todas", "Todos")]
        for idx, (chave, banco) in enumerate(BANCOS_QUESTOES.items(), 1):
            nome_curto = banco["titulo"].split("•", 1)[-1].strip()
            if len(nome_curto) > 18:
                nome_curto = nome_curto[:17].rstrip() + "…"
            filtros.append((chave, f"{idx:02d} • {nome_curto}"))

        for chave, titulo in filtros:
            chip = ChipFiltroAcertos(
                chave_filtro=chave,
                titulo=titulo,
                ativo=(chave == self.filtro_acertos_atual),
            )
            container.add_widget(chip)

    def atualizar_tela_acertos(self):
        """Preenche a lista de Questões Acertadas conforme o filtro selecionado."""
        ids = self.gerenciador.ids
        self._atualizar_chips_acertos()

        itens = self.persistencia.listar_acertadas(
            BANCOS_QUESTOES,
            filtro_disciplina=self.filtro_acertos_atual,
        )
        total_filtrado = len(itens)
        total_geral = len(self.persistencia.ids_acertadas)

        if "lbl_total_acertos_banco" in ids:
            palavra = "acerto" if total_geral == 1 else "acertos"
            ids.lbl_total_acertos_banco.text = f"{total_geral} {palavra}"

        if "lbl_vazio_acertos" in ids:
            if total_filtrado == 0:
                ids.lbl_vazio_acertos.opacity = 1
                ids.lbl_vazio_acertos.height = dp(90)
            else:
                ids.lbl_vazio_acertos.opacity = 0
                ids.lbl_vazio_acertos.height = 0

        container = ids.lista_questoes_acertadas
        container.clear_widgets()

        visiveis = itens[: self._limite_acertos_visiveis]
        for item in visiveis:
            q = item["questao"]
            correta = q["correta"]
            card = CardQuestaoAcertada(
                questao_id=item["questao_id"],
                titulo_tema=item["titulo_disciplina"],
                meta_questao=f"Q{q['numero']} • {q['nivel']}",
                enunciado=q["enunciado"],
                texto_resposta_correta=f"Gabarito {correta}) {q['alternativas'][correta]}",
                comentario=f"Comentário: {q['comentario']}",
            )
            container.add_widget(card)

        if "btn_carregar_mais_acertos" in ids:
            restantes = total_filtrado - len(visiveis)
            btn = ids.btn_carregar_mais_acertos
            if restantes > 0:
                btn.opacity = 1
                btn.disabled = False
                btn.height = dp(44)
                ids.lbl_carregar_mais_acertos.text = f"Mostrar mais ({restantes} restantes)"
            else:
                btn.opacity = 0
                btn.disabled = True
                btn.height = 0

    def filtrar_acertos(self, chave_filtro):
        """Aplica filtro de tema na seção Questões Acertadas."""
        self.filtro_acertos_atual = chave_filtro
        self._limite_acertos_visiveis = 25
        self.atualizar_tela_acertos()
        if "scroll_acertos" in self.gerenciador.ids:
            self.gerenciador.ids.scroll_acertos.scroll_y = 1

    def carregar_mais_acertos(self):
        """Carrega mais 25 questões acertadas na lista de revisão."""
        self._limite_acertos_visiveis += 25
        self.atualizar_tela_acertos()

    def remover_questao_acertada(self, questao_id):
        """Remove a questão dos acertos e a devolve para o respectivo tema."""
        self.persistencia.remover_acerto(questao_id)
        self.atualizar_contadores_temas()
        self.atualizar_tela_acertos()

    def abrir_acertos(self):
        """Atualiza e abre a seção Questões Acertadas."""
        self._resetar_botao_zerar()
        self._limite_acertos_visiveis = 25
        self.atualizar_tela_acertos()
        if "scroll_acertos" in self.gerenciador.ids:
            self.gerenciador.ids.scroll_acertos.scroll_y = 1
        if self.gerenciador.current != "tela_acertos":
            self.gerenciador.mudar_para("tela_acertos", direcao="left")

    def ao_clicar_cabecalho(self, nome_botao):
        """Trata os cliques nos botões do cabeçalho da tela principal."""
        if nome_botao == "Início":
            self._resetar_botao_zerar()
            if self.gerenciador.current != "tela_principal":
                self.gerenciador.mudar_para("tela_principal", direcao="right")
            if "scroll_principal" in self.gerenciador.ids:
                self.gerenciador.ids.scroll_principal.scroll_y = 1
        elif nome_botao == "Questões":
            self.abrir_disciplina(self.disciplina_atual)
        elif nome_botao == "Perfil":
            self.abrir_desempenho()

    def ao_clicar_footer(self, nome_aba):
        """Trata os cliques nas abas do rodapé."""
        if nome_aba == "Desempenho":
            self.abrir_desempenho()
        elif nome_aba == "Acertos":
            self.abrir_acertos()
        elif nome_aba == "Simulados":
            self._resetar_botao_zerar()
            if self.gerenciador.current != "tela_principal":
                self.gerenciador.mudar_para("tela_principal", direcao="right")
            elif "scroll_principal" in self.gerenciador.ids:
                self.gerenciador.ids.scroll_principal.scroll_y = 1
        else:
            self.abrir_desempenho()


# Ponto de entrada do aplicativo
if __name__ == "__main__":
    if _ERRO_IMPORTACAO:
        print(_ERRO_IMPORTACAO)
        _exibir_erro_mobile(_ERRO_IMPORTACAO)
    else:
        try:
            MeuApp().run()
        except Exception:
            erro_txt = traceback.format_exc()
            print(erro_txt)
            if IS_MOBILE:
                _exibir_erro_mobile(erro_txt)
            else:
                raise