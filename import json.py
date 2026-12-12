import json
import os
import re
import sys
from tema import aplicar_tema
import shutil
from datetime import date, datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from extras import aplicar_extras 

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

BASE_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
CAPAS_DIR = BASE_DIR / "capas"
DATA_FILE = BASE_DIR / "jogos.json"

BG_BLACK = "#0b0b0e"
PANEL_DARK = "#141419"
FIELD_DARK = "#1d1d24"
BORDER_DARK = "#2d2d38"
RED_ACCENT = "#dc2626"
RED_HOVER = "#b91c1c"
RED_SOFT = "#3b1116"
TEXT_MAIN = "#f5f5f7"
TEXT_MUTED = "#a1a1aa"
GOLD_ROW_BG = "#2b2106"
GOLD_ROW_FG = "#fde047"

YEAR_COLOR_PALETTE = [
    ("#240b0e", "#ff7b7b"),  # 1: Vermelho escuro / coral
    ("#0b1d26", "#7dd3fc"),  # 2: Azul petróleo / azul claro
    ("#1f1608", "#fcd34d"),  # 3: Âmbar escuro / dourado
    ("#0d2216", "#6ee7b7"),  # 4: Verde escuro / menta
    ("#1e1029", "#d8b4fe"),  # 5: Roxo escuro / lavanda
    ("#261208", "#fdba74"),  # 6: Laranja queimado / pêssego
    ("#0b2021", "#5eead4"),  # 7: Ciano escuro / turquesa
    ("#260d1b", "#f9a8d4"),  # 8: Vinho / rosa claro
    ("#1b1d0c", "#bef264"),  # 9: Oliva escuro / lima
    ("#171926", "#a5b4fc"),  # 10: Índigo escuro / anil
]

SCORE_SCALE = [
    (11, "11 (Jogo da Vida)"),
    (10, "10 (Incrível)"),
    (9, "9 (Ótimo)"),
    (8, "8 (Muito Bom)"),
    (7, "7 (Bom)"),
    (6, "6 (Decente)"),
    (5, "5 (Tanto Faz)"),
    (4, "4 (Medíocre)"),
    (3, "3 (Ruim)"),
    (2, "2 (Terrível)"),
    (1, "1 (Tragédia)"),
]

DIFFICULTY_SCALE = [
    ("AAA", "AAA (Imperdoável)"),
    ("AA", "AA (Difícil)"),
    ("A", "A (Complicado)"),
    ("B", "B (Médio)"),
    ("C", "C (Fácil)"),
]

COMPLETION_MODES = ["Nenhuma", "Platinado", "100%"]

FIELD_TIPS = {
    "ordem": "Posição de zeramento (#). Se deixar vazio, pega o próximo número livre. Não pode repetir.",
    "jogo": "Nome exato do jogo que você zerou.",
    "plataforma": "Onde você jogou e zerou (ex.: PC, PS2, Switch 2, SNES). Plataformas que você salvar aparecem como atalho.",
    "genero": "Gênero do jogo — digite livremente como preferir.",
    "subgenero": "Subgênero ou estilo do jogo (ex.: Survival Horror, Metroidvania). Subgêneros salvos aparecem como atalho.",
    "inicio": "Digite com ou sem barras (ex.: 06042002, 6 4 2002 ou 06/04/2002).",
    "fim": "Digite com ou sem barras (ex.: 10052026, 10 5 2026 ou 10/05/2026).",
    "tempo": "Tempo jogado (ex.: 14:30:00 ou 14.5 para 14h30).",
    "nota": "Sua nota de 1 a 11 (11 = Jogo da Vida).",
    "dificuldade": "Nível de dificuldade: AAA, AA, A, B ou C.",
    "condicao": "Ex.: Chegar ao Fim, derrotar o último chefe, ver os créditos.",
    "conclusao": "Escolha 'Platinado' para troféu ou '100%' para conclusão total (destaque dourado na linha).",
    "capa": "Escolha um arquivo de imagem ou cole a URL da capa para baixar e aplicar automaticamente.",
}


def parse_date_br(date_str):
    cleaned = (date_str or "").strip()
    if not cleaned:
        return None

    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue

    digits = re.sub(r"[^0-9]", "", cleaned)
    if len(digits) == 8:
        for fmt in ("%d%m%Y", "%Y%m%d"):
            try:
                return datetime.strptime(digits, fmt).date()
            except ValueError:
                continue

    parts = [p for p in re.split(r"[^0-9]+", cleaned) if p]
    if len(parts) == 3:
        d_s, m_s, y_s = parts
        if len(y_s) == 2:
            y_int = int(y_s)
            y_s = f"20{y_int:02d}" if y_int <= 50 else f"19{y_int:02d}"
        try:
            return datetime(int(y_s), int(m_s), int(d_s)).date()
        except ValueError:
            pass

    raise ValueError(f"Data inválida: '{cleaned}'. Use algo como 6 4 2002, 06042002 ou 06/04/2002.")


def format_date_br(dt):
    return dt.strftime("%d/%m/%Y") if dt else ""


def format_condicao_exibicao(condicao, modo_conclusao):
    base = (condicao or "").strip()
    modo = (modo_conclusao or "").strip()
    if modo == "Platinado":
        selo = "🏆 Platinado"
    elif modo == "100%":
        selo = "💯 100%"
    else:
        selo = ""

    if base and selo:
        return f"{base} • {selo}"
    return selo or base


def parse_tempo_segundos(tempo_str):
    cleaned = (tempo_str or "").strip()
    if not cleaned:
        return 0
    if ":" in cleaned:
        parts = cleaned.split(":")
        try:
            nums = [float(p) for p in parts]
        except ValueError:
            return 0
        if len(nums) == 3:
            return int(nums[0] * 3600 + nums[1] * 60 + nums[2])
        if len(nums) == 2:
            return int(nums[0] * 3600 + nums[1] * 60)
    try:
        horas = float(cleaned.replace(",", "."))
        return int(max(0, horas) * 3600)
    except ValueError:
        return 0


def format_horas_totais(total_seg):
    horas = int(total_seg) // 3600
    minutos = (int(total_seg) % 3600) // 60
    return f"{horas}h {minutos:02d}m"


def obter_data_jogo_para_jornada(jogo_dict):
    for campo in ("inicio", "fim"):
        raw = (jogo_dict.get(campo) or "").strip()
        if not raw:
            continue
        try:
            dt = parse_date_br(raw)
            if dt:
                return dt
        except ValueError:
            pass
    return None


def obter_inicio_jornada(jogos):
    datas = []
    for g in jogos:
        dt = obter_data_jogo_para_jornada(g)
        if dt:
            datas.append(dt)
    return min(datas) if datas else None


def formatar_tempo_jornada(jogos):
    inicio_jornada = obter_inicio_jornada(jogos)
    if not inicio_jornada:
        return "0d (sem data)" if jogos else "0d (—)"

    hoje = date.today()
    dias = max(0, (hoje - inicio_jornada).days)

    anos = dias // 365
    resto_dias = dias % 365
    if anos > 0:
        return f"{dias}d ({anos}a {resto_dias}d)"
    return f"{dias}d"


def formatar_data_inicio_jornada(jogos):
    inicio_jornada = obter_inicio_jornada(jogos)
    if not inicio_jornada:
        return "Início: --/--/----"
    return f"Início: {format_date_br(inicio_jornada)}"


def carregar_dados_arquivo():
    padrao = {
        "jogos": [],
        "goty_por_ano": {},
        "top10_favoritos": [],
        "conquistas": [],
    }
    if not DATA_FILE.exists():
        return padrao
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            dados = json.load(f)
        # Compatibilidade com formato antigo onde jogos.json era uma lista simples
        if isinstance(dados, list):
            padrao["jogos"] = dados
            return padrao
        if isinstance(dados, dict):
            padrao["jogos"] = dados.get("jogos", []) if isinstance(dados.get("jogos"), list) else []
            padrao["goty_por_ano"] = dados.get("goty_por_ano", {}) if isinstance(dados.get("goty_por_ano"), dict) else {}
            padrao["top10_favoritos"] = dados.get("top10_favoritos", []) if isinstance(dados.get("top10_favoritos"), list) else []
            padrao["conquistas"] = dados.get("conquistas", []) if isinstance(dados.get("conquistas"), list) else []
            return padrao
    except Exception:
        pass
    return padrao


def salvar_dados_arquivo(dados):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


class HoverTooltip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip_window = None
        widget.bind("<Enter>", self._show)
        widget.bind("<Leave>", self._hide)

    def _show(self, _event=None):
        if self.tip_window or not self.text:
            return
        x = self.widget.winfo_rootx() + 16
        y = self.widget.winfo_rooty() + 18
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(
            tw,
            text=self.text,
            justify="left",
            background="#1b090b",
            foreground=TEXT_MAIN,
            relief="solid",
            borderwidth=1,
            highlightbackground=RED_ACCENT,
            font=("Segoe UI", 8),
            padx=8,
            pady=5,
            wraplength=280,
        )
        label.pack()

    def _hide(self, _event=None):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None


class DynamicEntryField:
    """Campo de texto limpo (sem setinha por padrão). Quando o usuário já salvou
    valores anteriores, exibe uma setinha discreta de atalho para selecioná-los."""

    def __init__(self, parent, textvariable, width=20):
        self.textvariable = textvariable
        self.opcoes = []

        self.frame = tk.Frame(
            parent,
            bg=FIELD_DARK,
            highlightbackground=BORDER_DARK,
            highlightthickness=1,
        )

        self.entry = tk.Entry(
            self.frame,
            textvariable=textvariable,
            width=width,
            bg=FIELD_DARK,
            fg=TEXT_MAIN,
            insertbackground="#ff5252",
            relief="flat",
            font=("Segoe UI", 9),
        )
        self.entry.pack(side="left", fill="both", expand=True, padx=(5, 4), pady=4)

        self.arrow_btn = tk.Label(
            self.frame,
            text="▾",
            bg=FIELD_DARK,
            fg="#ff7b7b",
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
            padx=4,
        )
        self.arrow_btn.bind("<Button-1>", self._abrir_atalhos)

        self.menu = tk.Menu(
            self.frame,
            tearoff=0,
            bg=PANEL_DARK,
            fg=TEXT_MAIN,
            activebackground=RED_ACCENT,
            activeforeground="#ffffff",
            font=("Segoe UI", 9),
        )

    def grid(self, **kwargs):
        self.frame.grid(**kwargs)

    def set_opcoes(self, opcoes):
        self.opcoes = list(opcoes)
        if self.opcoes:
            if not self.arrow_btn.winfo_ismapped():
                self.arrow_btn.pack(side="right", fill="y", padx=(0, 2))
        else:
            if self.arrow_btn.winfo_ismapped():
                self.arrow_btn.pack_forget()

    def _abrir_atalhos(self, _event=None):
        if not self.opcoes:
            return
        self.menu.delete(0, "end")
        for item in self.opcoes:
            self.menu.add_command(
                label=item,
                command=lambda val=item: self.textvariable.set(val),
            )
        x = self.frame.winfo_rootx()
        y = self.frame.winfo_rooty() + self.frame.winfo_height()
        self.menu.tk_popup(x, y)


class GameGuyApp:
    def __init__(self, root):
        self.root = root
        self.root.title("GameGuy")
        self.root.geometry("1520x950")
        self.root.configure(bg=BG_BLACK)

        CAPAS_DIR.mkdir(exist_ok=True)
        self.dados = carregar_dados_arquivo()
        self.jogos = self.dados["jogos"]
        self.goty_por_ano = self.dados["goty_por_ano"]
        self.top10_favoritos = self.dados["top10_favoritos"]
        self.conquistas = self.dados["conquistas"]

        self.capa_selecionada = ""
        self.preview_photo = None
        self.goty_preview_photo = None
        self.row_photos = []
        self.item_to_jogo_idx = {}
        self._jornada_job = None

        self._configurar_estilo()
        self._montar_interface()
        self._atualizar_tudo()
        self._agendar_atualizacao_jornada()
        self.root.bind_all("<Button-1>", self._ao_clicar_global, add="+")

    def _persistir_tudo(self):
        self.dados["jogos"] = self.jogos
        self.dados["goty_por_ano"] = self.goty_por_ano
        self.dados["top10_favoritos"] = self.top10_favoritos
        self.dados["conquistas"] = self.conquistas
        salvar_dados_arquivo(self.dados)

    def _ao_clicar_global(self, event):
        if not hasattr(self, "tree") or not self.tree.winfo_exists():
            return
        if not self.tree.selection():
            return
        widget = event.widget
        if widget == self.tree:
            if self.tree.identify_row(event.y) == "":
                self.tree.selection_remove(*self.tree.selection())
            return
        if getattr(self, "btn_remover", None) is not None and widget == self.btn_remover:
            return
        self.tree.selection_remove(*self.tree.selection())

    def _atualizar_card_jornada(self):
        self.lbl_tempo_jornada.config(text=formatar_tempo_jornada(self.jogos))
        self.lbl_data_jornada.config(text=formatar_data_inicio_jornada(self.jogos))

    def _tick_jornada(self):
        self._atualizar_card_jornada()
        self._agendar_atualizacao_jornada()

    def _agendar_atualizacao_jornada(self):
        if self._jornada_job is not None:
            try:
                self.root.after_cancel(self._jornada_job)
            except Exception:
                pass
        self._jornada_job = self.root.after(60_000, self._tick_jornada)

    def _configurar_estilo(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", background=BG_BLACK, foreground=TEXT_MAIN, fieldbackground=FIELD_DARK)
        style.configure("TFrame", background=BG_BLACK)
        style.configure("TLabel", background=PANEL_DARK, foreground=TEXT_MAIN, font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=BG_BLACK, foreground=TEXT_MAIN, font=("Segoe UI", 17, "bold"))
        style.configure("Sub.TLabel", background=BG_BLACK, foreground=TEXT_MUTED, font=("Segoe UI", 9))

        style.configure(
            "TNotebook",
            background=BG_BLACK,
            borderwidth=0,
        )
        style.configure(
            "TNotebook.Tab",
            background=PANEL_DARK,
            foreground=TEXT_MUTED,
            padding=(14, 6),
            font=("Segoe UI", 9, "bold"),
            borderwidth=0,
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", RED_ACCENT), ("active", RED_SOFT)],
            foreground=[("selected", "#ffffff"), ("active", TEXT_MAIN)],
        )

        style.configure(
            "TLabelframe",
            background=PANEL_DARK,
            foreground="#ff5252",
            bordercolor=BORDER_DARK,
            borderwidth=1,
        )
        style.configure(
            "TLabelframe.Label",
            background=PANEL_DARK,
            foreground="#ff5252",
            font=("Segoe UI", 10, "bold"),
        )

        style.configure(
            "TEntry",
            fieldbackground=FIELD_DARK,
            foreground=TEXT_MAIN,
            insertcolor="#ff5252",
            bordercolor=BORDER_DARK,
            padding=4,
        )
        style.configure(
            "TCombobox",
            fieldbackground=FIELD_DARK,
            foreground=TEXT_MAIN,
            arrowcolor="#ff5252",
            bordercolor=BORDER_DARK,
            padding=3,
        )

        style.configure(
            "Red.TButton",
            background=RED_ACCENT,
            foreground="#ffffff",
            font=("Segoe UI", 9, "bold"),
            borderwidth=0,
            padding=(14, 6),
        )
        style.map(
            "Red.TButton",
            background=[("active", RED_HOVER), ("pressed", "#991b1b")],
        )

        style.configure(
            "Dark.TButton",
            background=FIELD_DARK,
            foreground=TEXT_MAIN,
            font=("Segoe UI", 9, "bold"),
            bordercolor=RED_ACCENT,
            borderwidth=1,
            padding=(10, 4),
        )
        style.map(
            "Dark.TButton",
            background=[("active", RED_SOFT)],
        )

        style.configure(
            "Treeview",
            background=PANEL_DARK,
            foreground=TEXT_MAIN,
            fieldbackground=PANEL_DARK,
            bordercolor=BORDER_DARK,
            font=("Segoe UI", 9),
            rowheight=126,
        )
        style.configure(
            "Treeview.Heading",
            background="#1a0b0d",
            foreground="#ff6b6b",
            font=("Segoe UI", 9, "bold"),
            bordercolor=BORDER_DARK,
        )
        style.map(
            "Treeview",
            background=[("selected", RED_SOFT)],
            foreground=[("selected", "#ffffff")],
        )

        style.configure("Side.Treeview", rowheight=22, font=("Segoe UI", 8))
        style.configure("Stats.Treeview", rowheight=26, font=("Segoe UI", 9))

    def _criar_label_info(self, parent, texto, chave_dica, row, col):
        cell = tk.Frame(parent, bg=PANEL_DARK)
        cell.grid(row=row, column=col, sticky="w", padx=4, pady=(6, 2))
        lbl = tk.Label(cell, text=texto, bg=PANEL_DARK, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold"))
        lbl.pack(side="left")
        badge = tk.Label(
            cell,
            text=" i ",
            bg=RED_SOFT,
            fg="#ff7b7b",
            font=("Segoe UI", 8, "bold"),
            cursor="hand2",
        )
        badge.pack(side="left", padx=(4, 0))
        HoverTooltip(badge, FIELD_TIPS[chave_dica])
        HoverTooltip(lbl, FIELD_TIPS[chave_dica])

    def _criar_card_resumo(self, parent, titulo, col, fonte_valor=None, subtitulo_inicial=None):
        card = tk.Frame(
            parent,
            bg=PANEL_DARK,
            highlightbackground=BORDER_DARK,
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 8, 0))
        parent.columnconfigure(col, weight=1)

        tk.Label(card, text=titulo, bg=PANEL_DARK, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack()
        valor_lbl = tk.Label(
            card,
            text="0",
            bg=PANEL_DARK,
            fg=TEXT_MAIN,
            font=fonte_valor or ("Segoe UI", 13, "bold"),
        )
        valor_lbl.pack(pady=(2, 0))
        sub_lbl = None
        if subtitulo_inicial is not None:
            sub_lbl = tk.Label(
                card,
                text=subtitulo_inicial,
                bg=PANEL_DARK,
                fg=TEXT_MUTED,
                font=("Segoe UI", 8, "bold"),
            )
            sub_lbl.pack(pady=(2, 0))
        return valor_lbl, sub_lbl

    def _montar_interface(self):
        top_bar = ttk.Frame(self.root)
        top_bar.pack(fill="x", padx=14, pady=(10, 4))
        titulo = ttk.Label(top_bar, text=" GameGuy", style="Title.TLabel", compound="left")
        titulo.pack(anchor="w")
        arquivo_logo = BASE_DIR / "logo.png"
        if HAS_PIL and arquivo_logo.exists():
            imagem = Image.open(arquivo_logo)
            imagem.thumbnail((48, 48))
            self.logo_img = ImageTk.PhotoImage(imagem)
            titulo.configure(image=self.logo_img)
            self.root.iconphoto(True, self.logo_img)
        ttk.Label(top_bar, text="Diário local de jogos zerados", style="Sub.TLabel").pack(anchor="w")

        if not HAS_PIL:
            tk.Label(
                top_bar,
                text="Dica: instale 'Pillow' (pip install pillow) para exibir as capas na tabela e prévia.",
                bg=BG_BLACK,
                fg="#fca5a5",
                font=("Segoe UI", 8, "bold"),
            ).pack(anchor="w", pady=(2, 0))

        main_container = ttk.Frame(self.root)
        main_container.pack(fill="both", expand=True, padx=14, pady=6)

        # Cartões superiores (agora com Jogo Mais Longo e Jogo Mais Curto)
        cards_row = tk.Frame(main_container, bg=BG_BLACK)
        cards_row.pack(fill="x", pady=(0, 8))
        self.lbl_total_jogos, _ = self._criar_card_resumo(cards_row, "Jogos Zerados", 0)
        self.lbl_tempo_total, _ = self._criar_card_resumo(cards_row, "Tempo Total", 1)
        self.lbl_media_notas, _ = self._criar_card_resumo(cards_row, "Média das Notas", 2)
        self.lbl_tempo_jornada, self.lbl_data_jornada = self._criar_card_resumo(
            cards_row,
            "Tempo Desde o Início da Jornada",
            3,
            fonte_valor=("Segoe UI", 12, "bold"),
            subtitulo_inicial="Início: --/--/----",
        )
        self.lbl_jogo_longo, self.lbl_jogo_longo_tempo = self._criar_card_resumo(
            cards_row,
            "Jogo Mais Longo",
            4,
            fonte_valor=("Segoe UI", 10, "bold"),
            subtitulo_inicial="—",
        )
        self.lbl_jogo_curto, self.lbl_jogo_curto_tempo = self._criar_card_resumo(
            cards_row,
            "Jogo Mais Curto",
            5,
            fonte_valor=("Segoe UI", 10, "bold"),
            subtitulo_inicial="—",
        )

        # Abas principais para manter a tela principal limpa e organizar os novos blocos
        self.notebook = ttk.Notebook(main_container)
        self.notebook.pack(fill="both", expand=True)

        self.tab_diario = tk.Frame(self.notebook, bg=BG_BLACK)
        self.tab_estatisticas = tk.Frame(self.notebook, bg=BG_BLACK)
        self.tab_hall = tk.Frame(self.notebook, bg=BG_BLACK)

        self.notebook.add(self.tab_diario, text="Diário & Registro")
        self.notebook.add(self.tab_estatisticas, text="Resumo Anual, GOTY, Plataformas & Gêneros")
        self.notebook.add(self.tab_hall, text="Top 10 Favoritos & Conquistas")

        self._montar_aba_diario()
        self._montar_aba_estatisticas()
        self._montar_aba_hall()

    # =========================================================================
    # ABA 1: DIÁRIO & REGISTRO
    # =========================================================================
    def _montar_aba_diario(self):
        top_split = tk.Frame(self.tab_diario, bg=BG_BLACK)
        top_split.pack(fill="x", pady=(8, 8))

        form_frame = ttk.LabelFrame(top_split, text="Adicionar Jogo Zerado", padding=10)
        form_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

        campos_left = tk.Frame(form_frame, bg=PANEL_DARK)
        campos_left.pack(side="left", fill="y", padx=(0, 8))

        self._criar_label_info(campos_left, "Ordem (#)", "ordem", 0, 0)
        self.ordem_var = tk.StringVar()
        ttk.Entry(campos_left, textvariable=self.ordem_var, width=20).grid(row=1, column=0, sticky="w", padx=4, pady=(0, 4))

        self._criar_label_info(campos_left, "Nome do jogo*", "jogo", 0, 1)
        self.jogo_var = tk.StringVar()
        ttk.Entry(campos_left, textvariable=self.jogo_var, width=26).grid(row=1, column=1, sticky="w", padx=4, pady=(0, 4))

        self._criar_label_info(campos_left, "Plataforma*", "plataforma", 2, 0)
        self.plat_var = tk.StringVar()
        self.plat_field = DynamicEntryField(campos_left, textvariable=self.plat_var, width=16)
        self.plat_field.grid(row=3, column=0, sticky="w", padx=4, pady=(0, 4))

        self._criar_label_info(campos_left, "Gênero*", "genero", 2, 1)
        self.gen_var = tk.StringVar()
        ttk.Entry(campos_left, textvariable=self.gen_var, width=26).grid(row=3, column=1, sticky="w", padx=4, pady=(0, 4))

        self._criar_label_info(campos_left, "Subgênero", "subgenero", 4, 0)
        self.subgen_var = tk.StringVar()
        self.subgen_field = DynamicEntryField(campos_left, textvariable=self.subgen_var, width=16)
        self.subgen_field.grid(row=5, column=0, sticky="w", padx=4, pady=(0, 4))

        datas_cell = tk.Frame(campos_left, bg=PANEL_DARK)
        datas_cell.grid(row=4, column=1, rowspan=2, sticky="w", padx=4, pady=(0, 4))
        sub_d_top = tk.Frame(datas_cell, bg=PANEL_DARK)
        sub_d_top.pack(anchor="w")

        ini_hdr = tk.Frame(sub_d_top, bg=PANEL_DARK)
        ini_hdr.pack(side="left", padx=(0, 10))
        tk.Label(ini_hdr, text="Inicio", bg=PANEL_DARK, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).pack(side="left")
        b_ini = tk.Label(ini_hdr, text=" i ", bg=RED_SOFT, fg="#ff7b7b", font=("Segoe UI", 8, "bold"), cursor="hand2")
        b_ini.pack(side="left", padx=(3, 0))
        HoverTooltip(b_ini, FIELD_TIPS["inicio"])

        fim_hdr = tk.Frame(sub_d_top, bg=PANEL_DARK)
        fim_hdr.pack(side="left")
        tk.Label(fim_hdr, text="Fim", bg=PANEL_DARK, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).pack(side="left")
        b_fim = tk.Label(fim_hdr, text=" i ", bg=RED_SOFT, fg="#ff7b7b", font=("Segoe UI", 8, "bold"), cursor="hand2")
        b_fim.pack(side="left", padx=(3, 0))
        HoverTooltip(b_fim, FIELD_TIPS["fim"])

        sub_d_in = tk.Frame(datas_cell, bg=PANEL_DARK)
        sub_d_in.pack(anchor="w", pady=(2, 0))
        self.ini_var = tk.StringVar()
        ini_entry = ttk.Entry(sub_d_in, textvariable=self.ini_var, width=12)
        ini_entry.pack(side="left", padx=(0, 8))
        ini_entry.bind("<FocusOut>", lambda _e: self._formatar_campo_data(self.ini_var))

        self.fim_var = tk.StringVar()
        fim_entry = ttk.Entry(sub_d_in, textvariable=self.fim_var, width=12)
        fim_entry.pack(side="left")
        fim_entry.bind("<FocusOut>", lambda _e: self._formatar_campo_data(self.fim_var))

        self._criar_label_info(campos_left, "Tempo", "tempo", 6, 0)
        self.tempo_var = tk.StringVar()
        ttk.Entry(campos_left, textvariable=self.tempo_var, width=20).grid(row=7, column=0, sticky="w", padx=4, pady=(0, 4))

        self._criar_label_info(campos_left, "Nota (1-11)*", "nota", 6, 1)
        self.nota_var = tk.StringVar()
        ttk.Entry(campos_left, textvariable=self.nota_var, width=26).grid(row=7, column=1, sticky="w", padx=4, pady=(0, 4))

        self._criar_label_info(campos_left, "Dificuldade", "dificuldade", 8, 0)
        self.dif_var = tk.StringVar()
        ttk.Combobox(
            campos_left,
            textvariable=self.dif_var,
            values=["", "AAA", "AA", "A", "B", "C"],
            width=17,
            state="readonly",
        ).grid(row=9, column=0, sticky="w", padx=4, pady=(0, 4))

        self._criar_label_info(campos_left, "Condição", "condicao", 8, 1)
        self.cond_var = tk.StringVar()
        ttk.Entry(campos_left, textvariable=self.cond_var, width=26).grid(row=9, column=1, sticky="w", padx=4, pady=(0, 4))

        conclusao_row = tk.Frame(campos_left, bg=PANEL_DARK)
        conclusao_row.grid(row=10, column=0, columnspan=2, sticky="w", padx=4, pady=(4, 2))

        conc_hdr = tk.Frame(conclusao_row, bg=PANEL_DARK)
        conc_hdr.pack(side="left", padx=(0, 8))
        tk.Label(conc_hdr, text="Conclusão:", bg=PANEL_DARK, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).pack(side="left")
        b_conc = tk.Label(conc_hdr, text=" i ", bg=RED_SOFT, fg="#ff7b7b", font=("Segoe UI", 8, "bold"), cursor="hand2")
        b_conc.pack(side="left", padx=(4, 0))
        HoverTooltip(b_conc, FIELD_TIPS["conclusao"])

        self.conclusao_var = tk.StringVar(value="Nenhuma")
        for modo in COMPLETION_MODES:
            rb = tk.Radiobutton(
                conclusao_row,
                text=modo,
                variable=self.conclusao_var,
                value=modo,
                bg=PANEL_DARK,
                fg=TEXT_MAIN,
                selectcolor=RED_SOFT,
                activebackground=PANEL_DARK,
                activeforeground="#ffffff",
                font=("Segoe UI", 8, "bold"),
            )
            rb.pack(side="left", padx=(0, 8))

        capa_col = tk.Frame(form_frame, bg=PANEL_DARK, padx=10)
        capa_col.pack(side="left", fill="both", expand=True, anchor="n")

        capa_hdr = tk.Frame(capa_col, bg=PANEL_DARK)
        capa_hdr.pack(anchor="w", pady=(2, 4))
        tk.Label(capa_hdr, text="Capa do Jogo", bg=PANEL_DARK, fg=TEXT_MAIN, font=("Segoe UI", 9, "bold")).pack(side="left")
        b_capa = tk.Label(capa_hdr, text=" i ", bg=RED_SOFT, fg="#ff7b7b", font=("Segoe UI", 8, "bold"), cursor="hand2")
        b_capa.pack(side="left", padx=(4, 0))
        HoverTooltip(b_capa, FIELD_TIPS["capa"])

        preview_box = tk.Frame(
            capa_col,
            bg=FIELD_DARK,
            width=185,
            height=225,
            highlightbackground=RED_ACCENT,
            highlightthickness=1,
        )
        preview_box.pack()
        preview_box.pack_propagate(False)

        self.preview_label = tk.Label(
            preview_box,
            text="Prévia da Capa\n(185x225px)",
            bg=FIELD_DARK,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
        )
        self.preview_label.pack(expand=True, fill="both")

        self.capa_info_label = tk.Label(
            capa_col,
            text="Nenhuma capa aplicada",
            bg=PANEL_DARK,
            fg=TEXT_MUTED,
            font=("Segoe UI", 8),
        )
        self.capa_info_label.pack(pady=(3, 4))

        url_box = tk.Frame(capa_col, bg=PANEL_DARK)
        url_box.pack(pady=(0, 4))
        self.url_var = tk.StringVar()
        ttk.Entry(url_box, textvariable=self.url_var, width=22).pack(side="left", padx=(0, 4))
        ttk.Button(url_box, text="Baixar URL", style="Dark.TButton", command=self._baixar_capa_url).pack(side="left")

        btn_row = tk.Frame(capa_col, bg=PANEL_DARK)
        btn_row.pack(pady=(2, 0))
        ttk.Button(btn_row, text="Escolher Capa*", style="Dark.TButton", command=self._escolher_capa).pack(
            side="left", padx=(0, 6)
        )
        ttk.Button(btn_row, text="Salvar Jogo", style="Red.TButton", command=self._adicionar_jogo).pack(side="left")

        side_stats = tk.Frame(top_split, bg=BG_BLACK)
        side_stats.pack(side="right", fill="y")

        score_frame = ttk.LabelFrame(side_stats, text="Pontuação", padding=6)
        score_frame.pack(fill="x", pady=(0, 6))

        self.score_tree = ttk.Treeview(
            score_frame,
            columns=("pontuacao", "qtd"),
            show="headings",
            height=11,
            style="Side.Treeview",
        )
        self.score_tree.heading("pontuacao", text="Pontuação")
        self.score_tree.heading("qtd", text="Jogos")
        self.score_tree.column("pontuacao", width=170, anchor="w")
        self.score_tree.column("qtd", width=65, anchor="e")
        self.score_tree.pack()

        dif_frame = ttk.LabelFrame(side_stats, text="Nível de Dificuldade", padding=6)
        dif_frame.pack(fill="x")

        self.dif_tree = ttk.Treeview(
            dif_frame,
            columns=("nivel", "qtd"),
            show="headings",
            height=5,
            style="Side.Treeview",
        )
        self.dif_tree.heading("nivel", text="Nível de Dificuldade")
        self.dif_tree.heading("qtd", text="Jogos")
        self.dif_tree.column("nivel", width=170, anchor="w")
        self.dif_tree.column("qtd", width=65, anchor="e")
        self.dif_tree.pack()

        table_section = tk.Frame(self.tab_diario, bg=BG_BLACK)
        table_section.pack(fill="both", expand=True)

        action_bar = tk.Frame(table_section, bg=BG_BLACK)
        action_bar.pack(fill="x", pady=(0, 4))

        tk.Label(
            action_bar,
            text="Jogos Zerados (cores por ano • destaque dourado para Nota 11, Platinado ou 100%)",
            bg=BG_BLACK,
            fg=TEXT_MUTED,
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left")

        self.btn_remover = ttk.Button(
            action_bar,
            text="Remover Jogo Selecionado",
            style="Dark.TButton",
            command=self._remover_jogo_selecionado,
        )
        self.btn_remover.pack(side="right")

        table_wrap = tk.Frame(
            table_section,
            bg=PANEL_DARK,
            highlightbackground=BORDER_DARK,
            highlightthickness=1,
        )
        table_wrap.pack(fill="both", expand=True)

        colunas = ("jogo", "plataforma", "genero", "subgenero", "inicio", "fim", "tempo", "nota", "dif", "condicao")
        self.tree = ttk.Treeview(table_wrap, columns=colunas, show="tree headings", height=10)

        self.tree.heading("#0", text="Capa / #")
        self.tree.column("#0", width=140, minwidth=140, stretch=False, anchor="w")

        config_colunas = {
            "jogo": ("Nome do jogo", 240, 150, True, "center"),
            "plataforma": ("Plataforma", 95, 75, False, "center"),
            "genero": ("Gênero", 105, 80, False, "center"),
            "subgenero": ("Subgênero", 135, 95, False, "center"),
            "inicio": ("Inicio", 96, 85, False, "center"),
            "fim": ("Fim", 96, 85, False, "center"),
            "tempo": ("Tempo", 88, 75, False, "center"),
            "nota": ("Nota (1-11)", 105, 80, False, "center"),
            "dif": ("Dificuldade", 90, 70, False, "center"),
            "condicao": ("Condição", 195, 110, True, "center"),
        }

        for col, (titulo, largura, min_w, estica, ancoragem) in config_colunas.items():
            self.tree.heading(col, text=titulo)
            self.tree.column(col, width=largura, minwidth=min_w, stretch=estica, anchor=ancoragem)

        for idx, (bg_cor, fg_cor) in enumerate(YEAR_COLOR_PALETTE):
            self.tree.tag_configure(
                f"ano_cor_{idx}",
                background=bg_cor,
                foreground=fg_cor,
                font=("Segoe UI", 9, "bold"),
            )

        self.tree.tag_configure(
            "destaque_dourado",
            background=GOLD_ROW_BG,
            foreground=GOLD_ROW_FG,
            font=("Segoe UI", 9, "bold"),
        )

        self.tree.bind("<Delete>", lambda _e: self._remover_jogo_selecionado())

        self.context_menu = tk.Menu(self.root, tearoff=0, bg=PANEL_DARK, fg=TEXT_MAIN, activebackground=RED_ACCENT)
        self.context_menu.add_command(label="Remover jogo", command=self._remover_jogo_selecionado)
        self.tree.bind("<Button-3>", self._abrir_menu_contexto)

        v_scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=v_scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        v_scroll.pack(side="right", fill="y")

    # =========================================================================
    # ABA 2: RESUMO ANUAL + GOTY, PLATAFORMAS E GÊNEROS
    # =========================================================================
    def _montar_aba_estatisticas(self):
        container = tk.Frame(self.tab_estatisticas, bg=BG_BLACK)
        container.pack(fill="both", expand=True, pady=(10, 4))

        # Coluna Esquerda: Resumo por Ano & Jogo do Ano (GOTY)
        anual_frame = ttk.LabelFrame(container, text="Total Zerado no Ano, Horas Jogadas & Jogo do Ano (GOTY)", padding=10)
        anual_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self.anos_tree = ttk.Treeview(
            anual_frame,
            columns=("ano", "zerados", "horas", "goty"),
            show="headings",
            height=12,
            style="Stats.Treeview",
        )
        self.anos_tree.heading("ano", text="Ano")
        self.anos_tree.heading("zerados", text="Zerados")
        self.anos_tree.heading("horas", text="Horas Jogadas")
        self.anos_tree.heading("goty", text="Jogo do Ano (GOTY)")

        self.anos_tree.column("ano", width=80, anchor="center")
        self.anos_tree.column("zerados", width=90, anchor="center")
        self.anos_tree.column("horas", width=120, anchor="center")
        self.anos_tree.column("goty", width=260, anchor="w")
        self.anos_tree.pack(fill="both", expand=True, pady=(0, 10))
        self.anos_tree.bind("<<TreeviewSelect>>", self._ao_selecionar_ano_goty)

        # Painel de seleção do GOTY e prévia da capa
        goty_panel = tk.Frame(
            anual_frame,
            bg=FIELD_DARK,
            highlightbackground=BORDER_DARK,
            highlightthickness=1,
            padx=10,
            pady=10,
        )
        goty_panel.pack(fill="x")

        goty_capa_box = tk.Frame(
            goty_panel,
            bg=PANEL_DARK,
            width=120,
            height=155,
            highlightbackground=GOLD_ROW_FG,
            highlightthickness=1,
        )
        goty_capa_box.pack(side="left", padx=(0, 12))
        goty_capa_box.pack_propagate(False)

        self.lbl_goty_capa = tk.Label(
            goty_capa_box,
            text="Prévia Capa\nGOTY",
            bg=PANEL_DARK,
            fg=TEXT_MUTED,
            font=("Segoe UI", 8),
        )
        self.lbl_goty_capa.pack(expand=True, fill="both")

        goty_ctrl = tk.Frame(goty_panel, bg=FIELD_DARK)
        goty_ctrl.pack(side="left", fill="both", expand=True)

        self.lbl_goty_ano_sel = tk.Label(
            goty_ctrl,
            text="Selecione um ano na tabela acima para escolher o GOTY",
            bg=FIELD_DARK,
            fg=GOLD_ROW_FG,
            font=("Segoe UI", 9, "bold"),
        )
        self.lbl_goty_ano_sel.pack(anchor="w", pady=(2, 6))

        self.goty_combo_var = tk.StringVar()
        self.goty_combo = ttk.Combobox(
            goty_ctrl,
            textvariable=self.goty_combo_var,
            state="readonly",
            width=36,
        )
        self.goty_combo.pack(anchor="w", pady=(0, 8))

        btns_goty = tk.Frame(goty_ctrl, bg=FIELD_DARK)
        btns_goty.pack(anchor="w")
        ttk.Button(btns_goty, text="Definir GOTY do Ano", style="Red.TButton", command=self._salvar_goty_ano).pack(
            side="left", padx=(0, 6)
        )
        ttk.Button(btns_goty, text="Limpar GOTY", style="Dark.TButton", command=self._limpar_goty_ano).pack(side="left")

        # Coluna Direita: Plataformas e Gêneros
        right_col = tk.Frame(container, bg=BG_BLACK)
        right_col.pack(side="right", fill="both", expand=True, padx=(8, 0))

        plat_frame = ttk.LabelFrame(right_col, text="Jogos Zerados e Tempo por Sistema / Plataforma", padding=10)
        plat_frame.pack(fill="both", expand=True, pady=(0, 8))

        self.plat_tree = ttk.Treeview(
            plat_frame,
            columns=("plataforma", "zerados", "tempo"),
            show="headings",
            height=9,
            style="Stats.Treeview",
        )
        self.plat_tree.heading("plataforma", text="Sistema / Plataforma")
        self.plat_tree.heading("zerados", text="Jogos Zerados")
        self.plat_tree.heading("tempo", text="Tempo Total")
        self.plat_tree.column("plataforma", width=220, anchor="w")
        self.plat_tree.column("zerados", width=110, anchor="center")
        self.plat_tree.column("tempo", width=130, anchor="center")
        self.plat_tree.pack(fill="both", expand=True)

        gen_frame = ttk.LabelFrame(right_col, text="Estatísticas de Gênero", padding=10)
        gen_frame.pack(fill="both", expand=True, pady=(8, 0))

        self.gen_tree = ttk.Treeview(
            gen_frame,
            columns=("genero", "zerados", "tempo"),
            show="headings",
            height=9,
            style="Stats.Treeview",
        )
        self.gen_tree.heading("genero", text="Gênero")
        self.gen_tree.heading("zerados", text="Jogos Zerados")
        self.gen_tree.heading("tempo", text="Tempo Total")
        self.gen_tree.column("genero", width=220, anchor="w")
        self.gen_tree.column("zerados", width=110, anchor="center")
        self.gen_tree.column("tempo", width=130, anchor="center")
        self.gen_tree.pack(fill="both", expand=True)

    # =========================================================================
    # ABA 3: TOP 10 FAVORITOS & CONQUISTAS
    # =========================================================================
    def _montar_aba_hall(self):
        container = tk.Frame(self.tab_hall, bg=BG_BLACK)
        container.pack(fill="both", expand=True, pady=(10, 4))

        # Bloco Top 10 Jogos Favoritos
        top10_frame = ttk.LabelFrame(container, text="Top 10 Jogos Favoritos", padding=12)
        top10_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))

        add_top_row = tk.Frame(top10_frame, bg=PANEL_DARK)
        add_top_row.pack(fill="x", pady=(0, 8))

        self.top10_var = tk.StringVar()
        ent_top10 = ttk.Entry(add_top_row, textvariable=self.top10_var)
        ent_top10.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ent_top10.bind("<Return>", lambda _e: self._adicionar_top10())

        ttk.Button(add_top_row, text="Adicionar", style="Red.TButton", command=self._adicionar_top10).pack(side="left")

        self.list_top10 = tk.Listbox(
            top10_frame,
            bg=FIELD_DARK,
            fg=GOLD_ROW_FG,
            selectbackground=RED_ACCENT,
            selectforeground="#ffffff",
            relief="flat",
            highlightbackground=BORDER_DARK,
            highlightthickness=1,
            font=("Segoe UI", 10, "bold"),
        )
        self.list_top10.pack(fill="both", expand=True, pady=(0, 8))

        top_btns = tk.Frame(top10_frame, bg=PANEL_DARK)
        top_btns.pack(fill="x")
        ttk.Button(top_btns, text="Subir ↑", style="Dark.TButton", command=lambda: self._mover_top10(-1)).pack(side="left", padx=(0, 6))
        ttk.Button(top_btns, text="Descer ↓", style="Dark.TButton", command=lambda: self._mover_top10(1)).pack(side="left")
        ttk.Button(top_btns, text="Remover Selecionado", style="Dark.TButton", command=self._remover_top10).pack(side="right")

        # Bloco Conquistas
        conq_frame = ttk.LabelFrame(container, text="Conquistas", padding=12)
        conq_frame.pack(side="right", fill="both", expand=True, padx=(8, 0))

        add_conq_row = tk.Frame(conq_frame, bg=PANEL_DARK)
        add_conq_row.pack(fill="x", pady=(0, 8))

        self.conq_var = tk.StringVar()
        ent_conq = ttk.Entry(add_conq_row, textvariable=self.conq_var)
        ent_conq.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ent_conq.bind("<Return>", lambda _e: self._adicionar_conquista())

        ttk.Button(add_conq_row, text="Adicionar", style="Red.TButton", command=self._adicionar_conquista).pack(side="left")

        self.list_conquistas = tk.Listbox(
            conq_frame,
            bg=FIELD_DARK,
            fg=TEXT_MAIN,
            selectbackground=RED_ACCENT,
            selectforeground="#ffffff",
            relief="flat",
            highlightbackground=BORDER_DARK,
            highlightthickness=1,
            font=("Segoe UI", 10),
        )
        self.list_conquistas.pack(fill="both", expand=True, pady=(0, 8))

        conq_btns = tk.Frame(conq_frame, bg=PANEL_DARK)
        conq_btns.pack(fill="x")
        ttk.Button(conq_btns, text="Remover Selecionada", style="Dark.TButton", command=self._remover_conquista).pack(side="right")

    # =========================================================================
    # FUNÇÕES DE GOTY, TOP 10 E CONQUISTAS
    # =========================================================================
    def _ao_selecionar_ano_goty(self, _event=None):
        sel = self.anos_tree.selection()
        if not sel:
            return
        ano = str(self.anos_tree.item(sel[0], "values")[0])
        self.lbl_goty_ano_sel.config(text=f"Jogo do Ano ({ano}):")

        jogos_ano = [g for g in self.jogos if self._extrair_ano_zeramento(g) == ano]
        nomes = [g.get("jogo", "") for g in jogos_ano if g.get("jogo")]
        self.goty_combo["values"] = nomes

        atual = self.goty_por_ano.get(ano, "")
        if atual in nomes:
            self.goty_combo_var.set(atual)
            jogo_obj = next((g for g in jogos_ano if g.get("jogo") == atual), None)
            self._exibir_capa_goty(jogo_obj.get("capa", "") if jogo_obj else "")
        else:
            self.goty_combo_var.set("")
            self._exibir_capa_goty("")

    def _salvar_goty_ano(self):
        sel = self.anos_tree.selection()
        if not sel:
            messagebox.showinfo("Selecione um ano", "Clique em um ano na tabela acima antes de definir o GOTY.")
            return
        ano = str(self.anos_tree.item(sel[0], "values")[0])
        escolhido = self.goty_combo_var.get().strip()
        if not escolhido:
            messagebox.showwarning("Escolha um jogo", "Selecione um jogo zerado neste ano para ser o GOTY.")
            return

        self.goty_por_ano[ano] = escolhido
        self._persistir_tudo()
        self._atualizar_estatisticas_detalhadas()

        # Mantém o ano selecionado e atualiza a prévia da capa
        for item in self.anos_tree.get_children():
            if str(self.anos_tree.item(item, "values")[0]) == ano:
                self.anos_tree.selection_set(item)
                break
        jogo_obj = next(
            (g for g in self.jogos if self._extrair_ano_zeramento(g) == ano and g.get("jogo") == escolhido),
            None,
        )
        self._exibir_capa_goty(jogo_obj.get("capa", "") if jogo_obj else "")

    def _limpar_goty_ano(self):
        sel = self.anos_tree.selection()
        if not sel:
            return
        ano = str(self.anos_tree.item(sel[0], "values")[0])
        if ano in self.goty_por_ano:
            del self.goty_por_ano[ano]
            self._persistir_tudo()
            self._atualizar_estatisticas_detalhadas()
        self.goty_combo_var.set("")
        self._exibir_capa_goty("")

    def _exibir_capa_goty(self, capa_rel):
        if HAS_PIL and capa_rel:
            caminho = BASE_DIR / capa_rel
            if caminho.exists():
                try:
                    img = Image.open(caminho)
                    img.thumbnail((114, 149))
                    self.goty_preview_photo = ImageTk.PhotoImage(img)
                    self.lbl_goty_capa.config(image=self.goty_preview_photo, text="")
                    return
                except Exception:
                    pass
        self.goty_preview_photo = None
        self.lbl_goty_capa.config(image="", text="Prévia Capa\nGOTY")

    def _adicionar_top10(self):
        nome = self.top10_var.get().strip()
        if not nome:
            return
        if len(self.top10_favoritos) >= 10:
            messagebox.showinfo("Limite atingido", "O Top 10 já tem 10 jogos. Remova um antes de adicionar outro.")
            return
        self.top10_favoritos.append(nome)
        self.top10_var.set("")
        self._persistir_tudo()
        self._atualizar_hall_listas()

    def _mover_top10(self, direcao):
        sel = self.list_top10.curselection()
        if not sel:
            return
        idx = sel[0]
        novo_idx = idx + direcao
        if 0 <= novo_idx < len(self.top10_favoritos):
            self.top10_favoritos[idx], self.top10_favoritos[novo_idx] = (
                self.top10_favoritos[novo_idx],
                self.top10_favoritos[idx],
            )
            self._persistir_tudo()
            self._atualizar_hall_listas()
            self.list_top10.selection_set(novo_idx)

    def _remover_top10(self):
        sel = self.list_top10.curselection()
        if not sel:
            return
        self.top10_favoritos.pop(sel[0])
        self._persistir_tudo()
        self._atualizar_hall_listas()

    def _adicionar_conquista(self):
        texto = self.conq_var.get().strip()
        if not texto:
            return
        self.conquistas.append(texto)
        self.conq_var.set("")
        self._persistir_tudo()
        self._atualizar_hall_listas()

    def _remover_conquista(self):
        sel = self.list_conquistas.curselection()
        if not sel:
            return
        self.conquistas.pop(sel[0])
        self._persistir_tudo()
        self._atualizar_hall_listas()

    # =========================================================================
    # ATALHOS, REMOÇÃO, CAPAS E VALIDAÇÕES
    # =========================================================================
    def _atualizar_atalhos_campos(self):
        plataformas_vistas = []
        subgeneros_vistos = []
        vistos_p = set()
        vistos_s = set()

        for g in self.jogos:
            p = (g.get("plataforma") or "").strip()
            if p and p.lower() not in vistos_p:
                vistos_p.add(p.lower())
                plataformas_vistas.append(p)

            s = (g.get("subgenero") or "").strip()
            if s and s.lower() not in vistos_s:
                vistos_s.add(s.lower())
                subgeneros_vistos.append(s)

        self.plat_field.set_opcoes(plataformas_vistas)
        self.subgen_field.set_opcoes(subgeneros_vistos)

    def _abrir_menu_contexto(self, event):
        row_id = self.tree.identify_row(event.y)
        if row_id:
            self.tree.selection_set(row_id)
            self.context_menu.tk_popup(event.x_root, event.y_root)

    def _remover_jogo_selecionado(self):
        selecionados = self.tree.selection()
        if not selecionados:
            messagebox.showinfo("Nenhum jogo selecionado", "Clique em um jogo na tabela abaixo para removê-lo.")
            return

        item_id = selecionados[0]
        jogo_idx = self.item_to_jogo_idx.get(item_id)
        if jogo_idx is None or not (0 <= jogo_idx < len(self.jogos)):
            return

        jogo_obj = self.jogos[jogo_idx]
        nome = jogo_obj.get("jogo", "este jogo")
        ordem = jogo_obj.get("ordem", "")
        titulo_confirm = f"#{ordem} - {nome}" if ordem != "" else nome

        if not messagebox.askyesno("Confirmar remoção", f"Deseja realmente remover '{titulo_confirm}' da lista?"):
            return

        capa_rel = (jogo_obj.get("capa") or "").strip()
        self.jogos.pop(jogo_idx)
        self._persistir_tudo()

        if capa_rel:
            ainda_usada = any((g.get("capa") or "").strip() == capa_rel for g in self.jogos)
            if not ainda_usada:
                capa_path = BASE_DIR / capa_rel
                if capa_path.exists() and capa_path.parent.resolve() == CAPAS_DIR.resolve():
                    try:
                        capa_path.unlink()
                    except Exception:
                        pass

        self._atualizar_tudo()

    def _formatar_campo_data(self, var):
        raw = var.get().strip()
        if not raw:
            return
        try:
            dt = parse_date_br(raw)
            if dt:
                var.set(format_date_br(dt))
        except ValueError:
            pass

    def _aplicar_previa_capa(self, caminho_arq, rotulo_status):
        self.capa_selecionada = caminho_arq
        self.capa_info_label.config(text=rotulo_status, fg=TEXT_MAIN)
        if HAS_PIL:
            try:
                img = Image.open(caminho_arq)
                img.thumbnail((177, 217))
                self.preview_photo = ImageTk.PhotoImage(img)
                self.preview_label.config(image=self.preview_photo, text="")
                return
            except Exception:
                self.preview_photo = None
        self.preview_label.config(image="", text=f"Capa:\n{Path(caminho_arq).name}")

    def _escolher_capa(self):
        caminho = filedialog.askopenfilename(
            title="Selecione a foto de capa do jogo",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.webp")],
        )
        if not caminho:
            return
        self._aplicar_previa_capa(caminho, Path(caminho).name)

    def _baixar_capa_url(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("URL vazia", "Cole o link (URL) da imagem de capa primeiro.")
            return
        if not (url.startswith("http://") or url.startswith("https://")):
            messagebox.showwarning("URL inválida", "A URL precisa começar com http:// ou https://")
            return

        try:
            req = Request(url, headers={"User-Agent": "Mozilla/5.0 (GameGuy App)"})
            with urlopen(req, timeout=15) as resp:
                content_type = (resp.headers.get("Content-Type") or "").lower()
                dados = resp.read()
        except (HTTPError, URLError, Exception) as exc:
            messagebox.showerror("Erro ao baixar", f"Não foi possível baixar a imagem da URL:\n{exc}")
            return

        if not dados:
            messagebox.showerror("Imagem vazia", "O link não retornou nenhum arquivo de imagem.")
            return

        ext = ".jpg"
        if "png" in content_type or url.lower().endswith(".png"):
            ext = ".png"
        elif "webp" in content_type or url.lower().endswith(".webp"):
            ext = ".webp"
        elif "jpeg" in content_type or url.lower().endswith(".jpeg"):
            ext = ".jpeg"

        temp_path = CAPAS_DIR / f"_temp_url_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
        with open(temp_path, "wb") as f:
            f.write(dados)

        if HAS_PIL:
            try:
                with Image.open(temp_path) as check_img:
                    check_img.verify()
            except Exception:
                temp_path.unlink(missing_ok=True)
                messagebox.showerror("Arquivo inválido", "O link não aponta para uma imagem válida.")
                return

        self._aplicar_previa_capa(str(temp_path), "Imagem baixada da URL")

    def _copiar_capa_para_pasta(self, origem_str, nome_jogo):
        origem_path = Path(origem_str)
        ext = origem_path.suffix.lower() or ".png"
        slug = re.sub(r"[^a-z0-9]+", "_", nome_jogo.lower()).strip("_") or "jogo"
        nome_arquivo = f"{slug}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
        destino = CAPAS_DIR / nome_arquivo
        if origem_path.parent.resolve() == CAPAS_DIR.resolve() and origem_path.name.startswith("_temp_url_"):
            origem_path.replace(destino)
        else:
            shutil.copy2(origem_str, destino)
        return f"capas/{nome_arquivo}"

    def _adicionar_jogo(self):
        jogo = self.jogo_var.get().strip()
        plataforma = self.plat_var.get().strip()
        genero = self.gen_var.get().strip()
        subgenero = self.subgen_var.get().strip()
        nota_txt = self.nota_var.get().strip()
        condicao_txt = self.cond_var.get().strip()
        modo_conclusao = self.conclusao_var.get().strip()

        if not jogo or not plataforma or not genero or not nota_txt:
            messagebox.showwarning("Campos obrigatórios", "Preencha Nome do jogo, Plataforma, Gênero e Nota.")
            return

        if not self.capa_selecionada or not os.path.exists(self.capa_selecionada):
            messagebox.showwarning("Capa obrigatória", "Escolha uma capa ou baixe por URL antes de salvar o jogo.")
            return

        try:
            nota = float(nota_txt.replace(",", "."))
        except ValueError:
            messagebox.showwarning("Nota inválida", "Digite um número válido para a nota (1 a 11).")
            return

        if nota < 1 or nota > 11:
            messagebox.showwarning("Nota fora da faixa", "A nota deve ficar entre 1 e 11.")
            return

        try:
            dt_inicio = parse_date_br(self.ini_var.get())
            dt_fim = parse_date_br(self.fim_var.get())
        except ValueError as exc:
            messagebox.showwarning("Data inválida", str(exc))
            return

        if dt_inicio and dt_fim and dt_inicio > dt_fim:
            messagebox.showwarning(
                "Datas incoerentes",
                f"A data de início ({format_date_br(dt_inicio)}) não pode ser posterior à data de fim ({format_date_br(dt_fim)}).",
            )
            return

        ordens_existentes = set()
        for g in self.jogos:
            try:
                ordens_existentes.add(int(g.get("ordem")))
            except (TypeError, ValueError):
                pass

        proxima_ordem = (max(ordens_existentes) + 1) if ordens_existentes else 1
        ordem_raw = self.ordem_var.get().strip()
        if ordem_raw:
            try:
                ordem = int(ordem_raw)
            except ValueError:
                messagebox.showwarning("Ordem inválida", "A posição de zeramento (#) precisa ser um número inteiro.")
                return
            if ordem < 1:
                messagebox.showwarning("Ordem inválida", "A posição de zeramento (#) deve ser maior ou igual a 1.")
                return
            if ordem in ordens_existentes:
                messagebox.showwarning(
                    "Número já utilizado",
                    f"O número #{ordem} já pertence a outro jogo zerado na lista. Escolha outro número ou deixe vazio.",
                )
                return
        else:
            ordem = proxima_ordem

        caminho_capa_relativo = self._copiar_capa_para_pasta(self.capa_selecionada, jogo)

        novo = {
            "ordem": ordem,
            "jogo": jogo,
            "plataforma": plataforma,
            "genero": genero,
            "subgenero": subgenero,
            "inicio": format_date_br(dt_inicio),
            "fim": format_date_br(dt_fim),
            "tempo": self.tempo_var.get().strip() or "00:00:00",
            "nota": int(nota) if nota.is_integer() else nota,
            "dificuldade": self.dif_var.get().strip(),
            "condicao": condicao_txt,
            "conclusao": modo_conclusao,
            "capa": caminho_capa_relativo,
        }

        self.jogos.insert(0, novo)
        self._persistir_tudo()

        for var in (
            self.ordem_var,
            self.jogo_var,
            self.plat_var,
            self.gen_var,
            self.subgen_var,
            self.ini_var,
            self.fim_var,
            self.tempo_var,
            self.nota_var,
            self.dif_var,
            self.cond_var,
            self.url_var,
        ):
            var.set("")
        self.conclusao_var.set("Nenhuma")

        self.capa_selecionada = ""
        self.preview_photo = None
        self.preview_label.config(image="", text="Prévia da Capa\n(185x225px)")
        self.capa_info_label.config(text="Nenhuma capa aplicada", fg=TEXT_MUTED)

        self._atualizar_tudo()

    def _carregar_miniatura_tabela(self, capa_rel):
        if not HAS_PIL or not capa_rel:
            return None
        caminho_completo = BASE_DIR / capa_rel
        if not caminho_completo.exists():
            return None
        try:
            img = Image.open(caminho_completo)
            img.thumbnail((74, 108))
            photo = ImageTk.PhotoImage(img)
            self.row_photos.append(photo)
            return photo
        except Exception:
            return None

    def _extrair_ano_zeramento(self, jogo_dict):
        fim_str = (jogo_dict.get("fim") or "").strip()
        if fim_str:
            try:
                dt = parse_date_br(fim_str)
                if dt:
                    return str(dt.year)
            except ValueError:
                pass
            m = re.search(r"(\d{4})", fim_str)
            if m:
                return m.group(1)

        ini_str = (jogo_dict.get("inicio") or "").strip()
        if ini_str:
            try:
                dt = parse_date_br(ini_str)
                if dt:
                    return str(dt.year)
            except ValueError:
                pass
            m = re.search(r"(\d{4})", ini_str)
            if m:
                return m.group(1)

        return "Sem ano"

    def _atualizar_tabelas_referencia(self):
        for item in self.score_tree.get_children():
            self.score_tree.delete(item)

        cont_notas = {val: 0 for val, _ in SCORE_SCALE}
        for g in self.jogos:
            try:
                n = int(round(float(g.get("nota", 0))))
                if n in cont_notas:
                    cont_notas[n] += 1
            except (TypeError, ValueError):
                pass

        for val, rotulo in SCORE_SCALE:
            self.score_tree.insert("", "end", values=(rotulo, cont_notas[val]))

        for item in self.dif_tree.get_children():
            self.dif_tree.delete(item)

        cont_dif = {cod: 0 for cod, _ in DIFFICULTY_SCALE}
        for g in self.jogos:
            d = (g.get("dificuldade") or "").strip().upper()
            if d in cont_dif:
                cont_dif[d] += 1

        for cod, rotulo in DIFFICULTY_SCALE:
            self.dif_tree.insert("", "end", values=(rotulo, cont_dif[cod]))

    def _eh_nota_11(self, jogo_dict):
        try:
            return float(str(jogo_dict.get("nota", "")).replace(",", ".")) == 11.0
        except (TypeError, ValueError):
            return False

    def _eh_destaque_dourado(self, jogo_dict):
        if self._eh_nota_11(jogo_dict):
            return True
        conclusao = (jogo_dict.get("conclusao") or "").strip()
        return conclusao in ("Platinado", "100%")

    def _atualizar_estatisticas_detalhadas(self):
        for tree in (self.anos_tree, self.plat_tree, self.gen_tree):
            for item in tree.get_children():
                tree.delete(item)

        por_ano = {}
        por_plat = {}
        por_gen = {}

        for g in self.jogos:
            seg = parse_tempo_segundos(g.get("tempo", ""))
            ano = self._extrair_ano_zeramento(g)
            plat = (g.get("plataforma") or "Sem Plataforma").strip() or "Sem Plataforma"
            gen = (g.get("genero") or "Sem Gênero").strip() or "Sem Gênero"

            por_ano.setdefault(ano, [0, 0])
            por_ano[ano][0] += 1
            por_ano[ano][1] += seg

            por_plat.setdefault(plat, [0, 0])
            por_plat[plat][0] += 1
            por_plat[plat][1] += seg

            por_gen.setdefault(gen, [0, 0])
            por_gen[gen][0] += 1
            por_gen[gen][1] += seg

        def ordem_ano(chave):
            return (0, -int(chave)) if chave.isdigit() else (1, chave)

        for ano in sorted(por_ano.keys(), key=ordem_ano):
            qtd, seg = por_ano[ano]
            goty = self.goty_por_ano.get(ano, "—")
            self.anos_tree.insert("", "end", values=(ano, qtd, format_horas_totais(seg), goty))

        for plat, (qtd, seg) in sorted(por_plat.items(), key=lambda x: (-x[1][0], -x[1][1], x[0].lower())):
            self.plat_tree.insert("", "end", values=(plat, qtd, format_horas_totais(seg)))

        for gen, (qtd, seg) in sorted(por_gen.items(), key=lambda x: (-x[1][0], -x[1][1], x[0].lower())):
            self.gen_tree.insert("", "end", values=(gen, qtd, format_horas_totais(seg)))

    def _atualizar_hall_listas(self):
        self.list_top10.delete(0, tk.END)
        for idx, nome in enumerate(self.top10_favoritos, start=1):
            self.list_top10.insert(tk.END, f" #{idx}  {nome}")

        self.list_conquistas.delete(0, tk.END)
        for texto in self.conquistas:
            self.list_conquistas.insert(tk.END, f" 🏆  {texto}")

    def _atualizar_cards_extremos_tempo(self):
        jogos_com_tempo = []
        for g in self.jogos:
            seg = parse_tempo_segundos(g.get("tempo", ""))
            if seg > 0:
                jogos_com_tempo.append((seg, g))

        if not jogos_com_tempo:
            self.lbl_jogo_longo.config(text="—")
            self.lbl_jogo_longo_tempo.config(text="Sem tempo registrado")
            self.lbl_jogo_curto.config(text="—")
            self.lbl_jogo_curto_tempo.config(text="Sem tempo registrado")
            return

        seg_max, jogo_max = max(jogos_com_tempo, key=lambda item: item[0])
        seg_min, jogo_min = min(jogos_com_tempo, key=lambda item: item[0])

        self.lbl_jogo_longo.config(text=jogo_max.get("jogo", "—"))
        self.lbl_jogo_longo_tempo.config(text=format_horas_totais(seg_max))

        self.lbl_jogo_curto.config(text=jogo_min.get("jogo", "—"))
        self.lbl_jogo_curto_tempo.config(text=format_horas_totais(seg_min))

    def _atualizar_tudo(self):
        self._atualizar_atalhos_campos()
        self._atualizar_tabelas_referencia()
        self._atualizar_estatisticas_detalhadas()
        self._atualizar_hall_listas()
        self._atualizar_cards_extremos_tempo()

        for item in self.tree.get_children():
            self.tree.delete(item)
        self.row_photos.clear()
        self.item_to_jogo_idx.clear()

        ano_para_cor = {}
        for g in self.jogos:
            ano = self._extrair_ano_zeramento(g)
            if ano not in ano_para_cor:
                ano_para_cor[ano] = len(ano_para_cor) % len(YEAR_COLOR_PALETTE)

        for idx_jogo, g in enumerate(self.jogos):
            ano = self._extrair_ano_zeramento(g)
            cor_idx = ano_para_cor[ano]
            tag_linha = "destaque_dourado" if self._eh_destaque_dourado(g) else f"ano_cor_{cor_idx}"

            photo = self._carregar_miniatura_tabela(g.get("capa", ""))
            ordem_val = g.get("ordem", "")
            rotulo_ordem = f" #{ordem_val}" if ordem_val != "" else ""

            nota_val = g.get("nota", "")
            nota_fmt = f"{nota_val} (Jogo da Vida)" if self._eh_nota_11(g) else str(nota_val)

            cond_fmt = format_condicao_exibicao(g.get("condicao", ""), g.get("conclusao", ""))

            kwargs = {"text": rotulo_ordem, "tags": (tag_linha,)}
            if photo:
                kwargs["image"] = photo

            item_id = self.tree.insert(
                "",
                "end",
                values=(
                    g.get("jogo", ""),
                    g.get("plataforma", ""),
                    g.get("genero", ""),
                    g.get("subgenero", ""),
                    g.get("inicio", ""),
                    g.get("fim", ""),
                    g.get("tempo", ""),
                    nota_fmt,
                    g.get("dificuldade", ""),
                    cond_fmt,
                ),
                **kwargs,
            )
            self.item_to_jogo_idx[item_id] = idx_jogo

        total = len(self.jogos)
        total_seg = sum(parse_tempo_segundos(g.get("tempo", "")) for g in self.jogos)
        notas = []
        for g in self.jogos:
            try:
                notas.append(float(str(g["nota"]).replace(",", ".")))
            except (KeyError, TypeError, ValueError):
                pass

        media = f"{sum(notas)/len(notas):.2f}" if notas else "0.00"

        self.lbl_total_jogos.config(text=str(total))
        self.lbl_tempo_total.config(text=format_horas_totais(total_seg))
        self.lbl_media_notas.config(text=media)
        self._atualizar_card_jornada()


if __name__ == "__main__":
    root = tk.Tk()
    app = GameGuyApp(root)
    aplicar_tema(app)
    aplicar_extras(app)
    root.mainloop()          # logo abaixo, antes do root.mainloop()