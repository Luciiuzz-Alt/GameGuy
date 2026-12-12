"""Tema visual do GameGuy. Uso: aplicar_tema(app), depois de criar o GameGuyApp."""
import sys
import tkinter as tk
from tkinter import ttk

FUNDO, PAINEL, CAMPO, BORDA = "#100f17", "#191823", "#23212f", "#322f42"
VERMELHO, VERMELHO_HOVER, VERMELHO_SUAVE = "#e5383b", "#c92a2d", "#3d1d29"
TEXTO, APAGADO, DOURADO = "#f2f0f7", "#9d99b0", "#ffd166"

# cores antigas -> novas
TROCAS = {
    "#0b0b0e": FUNDO, "#141419": PAINEL, "#1d1d24": CAMPO, "#2d2d38": BORDA,
    "#dc2626": VERMELHO, "#3b1116": VERMELHO_SUAVE, "#f5f5f7": TEXTO,
    "#a1a1aa": APAGADO, "#ff5252": "#ff6b6e", "#fde047": DOURADO,
}

# (fundo, texto) por ano
CORES_ANO = [
    ("#261a22", "#ffa3a3"), ("#172130", "#9bdcff"), ("#252019", "#ffdc80"),
    ("#172523", "#92ebc4"), ("#221c32", "#dcc2ff"), ("#27201e", "#ffc595"),
    ("#172429", "#84ead9"), ("#271b2a", "#ffbade"), ("#20241d", "#cdee8c"),
    ("#1d1e33", "#b9c4ff"),
]


def _percorrer(widget):
    yield widget
    for filho in widget.winfo_children():
        yield from _percorrer(filho)


def _recolorir(widget):
    for opcao in ("bg", "fg", "highlightbackground", "selectcolor",
                  "activebackground", "insertbackground", "selectbackground"):
        try:
            atual = str(widget.cget(opcao)).lower()
            if atual in TROCAS:
                widget.configure(**{opcao: TROCAS[atual]})
        except tk.TclError:
            pass


def _estilos(root):
    s = ttk.Style(root)
    s.configure(".", background=FUNDO, foreground=TEXTO, fieldbackground=CAMPO,
                lightcolor=BORDA, darkcolor=BORDA, troughcolor=PAINEL)
    s.configure("TFrame", background=FUNDO)
    s.configure("TLabel", background=PAINEL, foreground=TEXTO)
    s.configure("Title.TLabel", background=FUNDO, font=("Bahnschrift", 26, "bold"))
    s.configure("Sub.TLabel", background=FUNDO, foreground=APAGADO, font=("Segoe UI", 10))

    s.configure("TNotebook", background=FUNDO, borderwidth=0, tabmargins=(0, 0, 0, 0))
    s.configure("TNotebook.Tab", background=FUNDO, foreground=APAGADO,
                padding=(20, 9), borderwidth=0, font=("Segoe UI", 10, "bold"))
    s.map("TNotebook.Tab",
          background=[("selected", VERMELHO), ("active", CAMPO)],
          foreground=[("selected", "#ffffff"), ("active", TEXTO)],
          padding=[("selected", (20, 9))])

    for nome in ("TLabelframe", "TLabelframe.Label"):
        s.configure(nome, background=PAINEL, bordercolor=BORDA)
    s.configure("TLabelframe.Label", foreground=TEXTO, font=("Bahnschrift", 12, "bold"))

    for nome in ("TEntry", "TCombobox"):
        s.configure(nome, fieldbackground=CAMPO, foreground=TEXTO, padding=6,
                    bordercolor=BORDA, insertcolor=TEXTO, arrowcolor=VERMELHO,
                    background=CAMPO)
        s.map(nome, bordercolor=[("focus", VERMELHO)], lightcolor=[("focus", VERMELHO)])
    # corrige o campo "só leitura", que ficava claro no tema clam
    s.map("TCombobox", fieldbackground=[("readonly", CAMPO)],
          foreground=[("readonly", TEXTO)], selectbackground=[("readonly", CAMPO)],
          selectforeground=[("readonly", TEXTO)])
    root.option_add("*TCombobox*Listbox.background", CAMPO)
    root.option_add("*TCombobox*Listbox.foreground", TEXTO)
    root.option_add("*TCombobox*Listbox.selectBackground", VERMELHO)

    s.configure("Red.TButton", background=VERMELHO, padding=(18, 9), bordercolor=VERMELHO,
                lightcolor=VERMELHO, darkcolor=VERMELHO)
    s.map("Red.TButton", background=[("active", VERMELHO_HOVER)])
    s.configure("Dark.TButton", background=CAMPO, padding=(14, 7), bordercolor=BORDA)
    s.map("Dark.TButton", background=[("active", VERMELHO_SUAVE)],
          bordercolor=[("active", VERMELHO)])

    s.configure("Treeview", background=PAINEL, fieldbackground=PAINEL, borderwidth=0,
                font=("Segoe UI", 10))
    s.configure("Treeview.Heading", background=CAMPO, foreground=APAGADO,
                padding=(6, 8), relief="flat", font=("Segoe UI", 9, "bold"))
    s.map("Treeview.Heading", background=[("active", VERMELHO_SUAVE)])
    s.configure("Side.Treeview", rowheight=22, font=("Segoe UI", 9))
    s.configure("Stats.Treeview", rowheight=32, font=("Segoe UI", 10))

    s.configure("Vertical.TScrollbar", background=BORDA, troughcolor=PAINEL,
                bordercolor=PAINEL, arrowcolor=APAGADO, width=12)
    s.map("Vertical.TScrollbar", background=[("active", VERMELHO)])


def _barra_titulo_escura(root):
    if sys.platform != "win32":
        return
    try:
        import ctypes
        root.update()
        janela = ctypes.windll.user32.GetParent(root.winfo_id())
        valor = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            janela, 20, ctypes.byref(valor), ctypes.sizeof(valor))
        root.state("zoomed")
    except Exception:
        pass


def _tempo_legivel(app, texto):
    seg = sys.modules[type(app).__module__].parse_tempo_segundos(texto)
    if seg <= 0:
        return "—" if texto.strip("0: ") == "" else texto
    h, m = seg // 3600, (seg % 3600) // 60
    return f"{h}h {m:02d}m" if m else f"{h}h"


def _marcar_linhas(app):
    """Dourado só no GOTY; estrela na nota 11."""
    anos = {}
    for g in app.jogos:
        ano = app._extrair_ano_zeramento(g)
        anos.setdefault(ano, len(anos) % len(CORES_ANO))
    for item, idx in app.item_to_jogo_idx.items():
        if not app.tree.exists(item) or idx >= len(app.jogos):
            continue
        g = app.jogos[idx]
        ano = app._extrair_ano_zeramento(g)
        nome = g.get("jogo", "")
        goty = app.goty_por_ano.get(ano) == nome
        app.tree.item(item, tags=("destaque_dourado" if goty else f"ano_cor_{anos[ano]}",))
        app.tree.set(item, "tempo", _tempo_legivel(app, g.get("tempo", "")))

        if app._eh_nota_11(g):
            app.tree.set(item, "nota", f"★ {g.get('nota')}")
        app.tree.set(item, "categoria", "")  # o texto colorido vai por cima
        app.tree.set(item, "condicao", g.get("condicao", ""))
    app.tree.event_generate("<<Redesenhar>>")


SELOS = {"Platinado": ("PLATINA", "#ffd166"), "100%": ("100%", "#4dff88")}


def _selos_coloridos(app):
    """A tabela não colore uma célula só, então um rótulo é posto sobre ela."""
    t = app.tree
    rotulos, pendente = [], []

    def desenhar():
        pendente.clear()
        for r in rotulos:
            r.destroy()
        rotulos.clear()
        for item in t.get_children():
            idx = app.item_to_jogo_idx.get(item)
            if idx is None or idx >= len(app.jogos):
                continue
            selo = SELOS.get(app.jogos[idx].get("conclusao"))
            area = t.bbox(item, "categoria")
            if not selo or not area:
                continue
            if item in t.selection():
                fundo = VERMELHO_SUAVE
            else:
                fundo = str(t.tag_configure(t.item(item, "tags")[0], "background"))
            r = tk.Label(t, text=selo[0], fg=selo[1], bg=fundo, font=("Segoe UI", 11, "bold"))
            r.place(x=area[0], y=area[1], width=area[2], height=area[3])
            r.bind("<Button-1>", lambda _e, i=item: (t.selection_set(i), "break")[1])
            r.bind("<Double-1>", lambda _e, x=area[0], y=area[1]:
                   t.event_generate("<Double-1>", x=x + 2, y=y + 2))
            r.bind("<Button-3>", lambda e, i=item: (t.selection_set(i), app.context_menu.tk_popup(e.x_root, e.y_root)))
            r.bind("<MouseWheel>", lambda e: t.yview_scroll(-1 if e.delta > 0 else 1, "units"))
            rotulos.append(r)

    def agendar(_e=None):
        if not pendente:
            pendente.append(t.after(20, desenhar))

    barra = next(w for w in t.master.winfo_children() if isinstance(w, ttk.Scrollbar))

    def rolou(inicio, fim):
        barra.set(inicio, fim)
        agendar()

    t.configure(yscrollcommand=rolou)
    for ev in ("<<Redesenhar>>", "<<TreeviewSelect>>", "<Configure>", "<Map>",
               "<B1-Motion>", "<ButtonRelease-1>"):
        t.bind(ev, agendar, add="+")
    agendar()


def _ligar_marcacoes(app):
    def envolver(nome):
        original = getattr(app, nome)

        def novo():
            original()
            _marcar_linhas(app)

        setattr(app, nome, novo)

    envolver("_atualizar_tudo")
    envolver("_atualizar_estatisticas_detalhadas")  # chamada ao mudar o GOTY
    for w in _percorrer(app.root):
        if isinstance(w, tk.Label) and str(w.cget("text")).startswith("Jogos Zerados (cores"):
            w.configure(text="Linha dourada: GOTY  |  ★: nota 11")
    _marcar_linhas(app)


def _coluna_categoria(app):
    t = app.tree
    cols = list(t["columns"])
    titulos = {c: t.heading(c, "text") for c in cols}
    opcoes = {c: {k: t.column(c, k) for k in ("width", "minwidth", "stretch", "anchor")} for c in cols}
    t["columns"] = cols + ["categoria"]  # isso zera as colunas, então restauramos
    for c in cols:
        t.heading(c, text=titulos[c])
        t.column(c, **opcoes[c])
    t.heading("categoria", text="Categoria")
    t.column("categoria", width=130, minwidth=115, stretch=False, anchor="center")
    t["displaycolumns"] = cols[:1] + ["categoria"] + cols[1:]


def _aba_editar(app):
    mod = sys.modules[type(app).__module__]
    msg = mod.messagebox
    aba = tk.Frame(app.notebook, bg=FUNDO)
    app.notebook.add(aba, text="Editar Jogo")
    caixa = ttk.LabelFrame(aba, text="Editar um jogo salvo", padding=16)
    caixa.pack(anchor="n", pady=16)

    escolha = ttk.Combobox(caixa, state="readonly", width=60)
    escolha.grid(row=0, column=0, columnspan=4, sticky="we", pady=(0, 12))

    campos = [("ordem", "Ordem (#)"), ("jogo", "Nome do jogo"), ("plataforma", "Plataforma"),
              ("genero", "Gênero"), ("subgenero", "Subgênero"), ("inicio", "Início"),
              ("fim", "Fim"), ("tempo", "Tempo"), ("nota", "Nota (1-11)"),
              ("dificuldade", "Dificuldade"), ("condicao", "Condição"), ("conclusao", "Categoria")]
    listas = {"dificuldade": ["", "AAA", "AA", "A", "B", "C"], "conclusao": mod.COMPLETION_MODES}
    vars_, atual = {}, {"jogo": None, "capa": ""}
    for i, (chave, rotulo) in enumerate(campos):
        linha, col = i // 2 + 1, (i % 2) * 2
        ttk.Label(caixa, text=rotulo).grid(row=linha, column=col, sticky="w", padx=6, pady=4)
        vars_[chave] = tk.StringVar()
        if chave in listas:
            w = ttk.Combobox(caixa, textvariable=vars_[chave], values=listas[chave], state="readonly", width=26)
        else:
            w = ttk.Entry(caixa, textvariable=vars_[chave], width=28)
        w.grid(row=linha, column=col + 1, padx=6, pady=4)

    def carregar(g):
        atual.update(jogo=g, capa="")
        for chave, var in vars_.items():
            var.set(str(g.get(chave, "")) if g else "")
        escolha.set(f"#{g.get('ordem', '')} - {g.get('jogo', '')}" if g else "")

    def atualizar_lista():
        escolha["values"] = [f"#{g.get('ordem', '')} - {g.get('jogo', '')}" for g in app.jogos]

    def nova_capa():
        caminho = mod.filedialog.askopenfilename(filetypes=[("Imagens", "*.png *.jpg *.jpeg *.webp")])
        if caminho:
            atual["capa"] = caminho
            msg.showinfo("Capa escolhida", "Clique em Salvar alterações para aplicar.")

    def salvar():
        g = atual["jogo"]
        if g not in app.jogos:
            msg.showwarning("Escolha um jogo", "Selecione na lista o jogo que quer editar.")
            return
        d = {k: v.get().strip() for k, v in vars_.items()}
        if not all(d[k] for k in ("jogo", "plataforma", "genero", "nota")):
            msg.showwarning("Campos obrigatórios", "Preencha nome, plataforma, gênero e nota.")
            return
        try:
            nota = float(d["nota"].replace(",", "."))
            ordem = int(d["ordem"])
            if not 1 <= nota <= 11 or ordem < 1:
                raise ValueError
        except ValueError:
            msg.showwarning("Valor inválido", "A nota vai de 1 a 11 e a ordem é um número inteiro a partir de 1.")
            return
        if any(o is not g and str(o.get("ordem")) == str(ordem) for o in app.jogos):
            msg.showwarning("Ordem repetida", f"O número #{ordem} já é de outro jogo.")
            return
        try:
            ini, fim = mod.parse_date_br(d["inicio"]), mod.parse_date_br(d["fim"])
        except ValueError as erro:
            msg.showwarning("Data inválida", str(erro))
            return
        if ini and fim and ini > fim:
            msg.showwarning("Datas incoerentes", "O início não pode ser depois do fim.")
            return

        nome_antigo, ano_antigo = g.get("jogo", ""), app._extrair_ano_zeramento(g)
        d.update(ordem=ordem, nota=int(nota) if nota.is_integer() else nota,
                 inicio=mod.format_date_br(ini), fim=mod.format_date_br(fim))
        if atual["capa"]:
            d["capa"] = app._copiar_capa_para_pasta(atual["capa"], d["jogo"])
        g.update(d)
        # mantém o GOTY e o Top 10 ligados ao jogo
        if app.goty_por_ano.get(ano_antigo) == nome_antigo:
            del app.goty_por_ano[ano_antigo]
            app.goty_por_ano.setdefault(app._extrair_ano_zeramento(g), g["jogo"])
        app.top10_favoritos[:] = [g["jogo"] if n == nome_antigo else n for n in app.top10_favoritos]
        app._persistir_tudo()
        app._atualizar_tudo()
        atualizar_lista()
        carregar(g)
        msg.showinfo("Pronto", "Alterações salvas.")

    escolha.configure(postcommand=atualizar_lista)
    escolha.bind("<<ComboboxSelected>>", lambda _e: carregar(app.jogos[escolha.current()]))
    botoes = tk.Frame(caixa, bg=PAINEL)
    botoes.grid(row=7, column=0, columnspan=4, pady=(14, 0))
    ttk.Button(botoes, text="Trocar capa", style="Dark.TButton", command=nova_capa).pack(side="left", padx=6)
    ttk.Button(botoes, text="Salvar alterações", style="Red.TButton", command=salvar).pack(side="left", padx=6)

    def abrir(evento):
        linha = app.tree.identify_row(evento.y)
        if linha:
            atualizar_lista()
            carregar(app.jogos[app.item_to_jogo_idx[linha]])
            app.notebook.select(aba)

    app.tree.bind("<Double-1>", abrir)


def aplicar_tema(app):
    root = app.root
    _estilos(root)
    root.configure(bg=FUNDO)

    for w in _percorrer(root):
        _recolorir(w)
        if isinstance(w, tk.Radiobutton):  # vira botão em formato de seletor
            w.configure(indicatoron=False, bg=CAMPO, selectcolor=VERMELHO,
                        activebackground=VERMELHO_SUAVE, relief="flat",
                        offrelief="flat", bd=0, padx=14, pady=5, cursor="hand2")
        elif isinstance(w, tk.Entry) and not isinstance(w, ttk.Entry):
            caixa = w.master
            w.bind("<FocusIn>", lambda _e, c=caixa: c.configure(highlightbackground=VERMELHO), add="+")
            w.bind("<FocusOut>", lambda _e, c=caixa: c.configure(highlightbackground=BORDA), add="+")

    cartoes = [
        (app.lbl_total_jogos, VERMELHO), (app.lbl_tempo_total, "#9bdcff"),
        (app.lbl_media_notas, DOURADO), (app.lbl_tempo_jornada, "#92ebc4"),
        (app.lbl_jogo_longo, "#dcc2ff"), (app.lbl_jogo_curto, "#ffbade"),
    ]
    for i, (valor, cor) in enumerate(cartoes):
        cartao = valor.master
        cartao.configure(pady=12)
        tk.Frame(cartao, bg=cor).place(x=-10, y=-12, relwidth=1, width=20, height=4)
        tamanho = 22 if i < 3 else 16 if i == 3 else 12
        valor.configure(font=("Bahnschrift", tamanho, "bold"), fg=cor, wraplength=220)

    for i, (fundo, texto) in enumerate(CORES_ANO):
        app.tree.tag_configure(f"ano_cor_{i}", background=fundo, foreground=texto,
                               font=("Segoe UI", 10))
    app.tree.tag_configure("destaque_dourado", background="#443613",
                           foreground="#ffe29a", font=("Segoe UI", 10, "bold"))

    _coluna_categoria(app)
    _ligar_marcacoes(app)
    _aba_editar(app)
    _selos_coloridos(app)
    _barra_titulo_escura(root)
