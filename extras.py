"""Datas nas conquistas e aba de Séries. Uso: aplicar_extras(app), depois de aplicar_tema(app)."""
import json
import re
import sys
import tkinter as tk
from tkinter import ttk

from abas import formulario, criar_abas
from tema import FUNDO, PAINEL, CAMPO, BORDA, VERMELHO, TEXTO, APAGADO

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def _data(mod, texto):
    """Aceita 09022026, 9/2/2026 ou 9/fev./2026 (formato da planilha)."""
    t = (texto or "").strip().lower()
    m = re.match(r"^(\d{1,2})/([a-zç]+)\.?/(\d{4})$", t)
    if m and m.group(2)[:3] in MESES:
        t = f"{m.group(1)}/{MESES.index(m.group(2)[:3]) + 1}/{m.group(3)}"
    return mod.format_date_br(mod.parse_date_br(t))


def _ler_data(mod, texto):
    try:
        return _data(mod, texto)
    except ValueError as erro:
        mod.messagebox.showwarning("Data inválida", str(erro))
        return None


def _conquistas(app, mod):
    lista = app.list_conquistas
    quadro = lista.master
    linha = quadro.winfo_children()[0]
    entrada = next(w for w in linha.winfo_children() if isinstance(w, ttk.Entry))
    botao = next(w for w in linha.winfo_children() if isinstance(w, ttk.Button))
    data_var = tk.StringVar()
    ttk.Label(linha, text="Data").pack(side="left", padx=(0, 4), before=botao)
    ttk.Entry(linha, textvariable=data_var, width=12).pack(side="left", padx=(0, 6), before=botao)

    def atualizar_listas():
        app.list_top10.delete(0, "end")
        for i, nome in enumerate(app.top10_favoritos, 1):
            app.list_top10.insert("end", f" #{i}  {nome}")
        lista.delete(0, "end")
        for c in app.conquistas:
            texto, data = (c["texto"], c.get("data", "")) if isinstance(c, dict) else (c, "")
            lista.insert("end", f" 🏆  {texto}" + (f"   ({data})" if data else ""))

    def adicionar(_e=None):
        texto = app.conq_var.get().strip()
        data = _ler_data(mod, data_var.get())
        if not texto or data is None:
            return
        app.conquistas.append({"texto": texto, "data": data})
        app.conq_var.set("")
        data_var.set("")
        app._persistir_tudo()
        atualizar_listas()

    def definir_data():
        sel = lista.curselection()
        data = _ler_data(mod, data_var.get())
        if not sel or data is None:
            return
        c = app.conquistas[sel[0]]
        texto = c["texto"] if isinstance(c, dict) else c
        app.conquistas[sel[0]] = {"texto": texto, "data": data}
        app._persistir_tudo()
        atualizar_listas()

    def editar_conquista(e):
        if not app.conquistas:
            return
        i = lista.nearest(e.y)
        lista.selection_clear(0, "end")
        lista.selection_set(i)
        c = app.conquistas[i]
        c = c if isinstance(c, dict) else {"texto": c, "data": ""}

        def salvar_edicao(d):
            data = _ler_data(mod, d["data"])
            if data is None or not d["texto"]:
                return False
            app.conquistas[i] = {"texto": d["texto"], "data": data}
            app._persistir_tudo()
            atualizar_listas()
            return True

        formulario(app, "Editar conquista", [("texto", "Conquista", "texto"), ("data", "Data", "data")],
                   c, salvar_edicao)

    lista.bind("<Button-3>", editar_conquista)
    lista.bind("<Double-1>", editar_conquista)
    botao.configure(command=adicionar)
    entrada.bind("<Return>", adicionar)
    ttk.Button(quadro.winfo_children()[-1], text="Aplicar data à selecionada",
               style="Dark.TButton", command=definir_data).pack(side="left")
    app._atualizar_hall_listas = atualizar_listas
    atualizar_listas()


def _series(app, mod):
    arquivo = mod.BASE_DIR / "series.json"  # separado: o jogos.json descarta chaves novas
    try:
        series = json.loads(arquivo.read_text(encoding="utf-8"))
    except FileNotFoundError:
        series = []
    except (OSError, ValueError):
        mod.messagebox.showerror("Séries", "Não consegui ler o series.json. A aba não será aberta.")
        return
    for s_ in series:  # "desistido" deixou de existir
        for j in s_["jogos"]:
            if j["status"] == "desistido":
                j.update(status="", data="")
    msg = mod.messagebox

    aba = tk.Frame(app.notebook, bg=FUNDO)
    app.notebook.add(aba, text="Séries")
    esq = ttk.LabelFrame(aba, text="Minhas séries", padding=10)
    esq.pack(side="left", fill="y", padx=(0, 10), pady=10)
    dir_ = ttk.LabelFrame(aba, text="Jogos da série", padding=10)
    dir_.pack(side="left", fill="both", expand=True, pady=10)

    ttk.Style().configure("Series.Treeview", rowheight=26, font=("Segoe UI", 10))
    resumo = ttk.Treeview(esq, columns=("serie", "pct"), show="headings",
                          style="Series.Treeview", height=12)
    for col, titulo, larg in (("serie", "Série", 170), ("pct", "Zerados", 110)):
        resumo.heading(col, text=titulo)
        resumo.column(col, width=larg)
    resumo.pack(fill="both", expand=True)

    nome_serie = tk.StringVar()
    ttk.Entry(esq, textvariable=nome_serie).pack(fill="x", pady=6)

    topo = tk.Frame(dir_, bg=PAINEL)
    topo.pack(fill="x", pady=(0, 6))
    jogos = ttk.Treeview(dir_, columns=("status", "data"), style="Series.Treeview")
    jogos.heading("#0", text="Jogo")
    jogos.heading("status", text="Situação")
    jogos.heading("data", text="Data")
    jogos.column("#0", width=520)
    jogos.column("status", width=130, anchor="center")
    jogos.column("data", width=130, anchor="center")
    jogos.tag_configure("grupo", background="#3b6fd6", foreground="#ffffff", font=("Segoe UI", 10, "bold"))
    jogos.tag_configure("zerado", background="#1f6b3f", foreground="#ffffff")
    jogos.pack(fill="both", expand=True)

    def salvar():
        arquivo.write_text(json.dumps(series, ensure_ascii=False, indent=2), encoding="utf-8")

    def atual():
        sel = resumo.selection()
        return series[int(sel[0])] if sel else None

    def placar(lista):
        z = sum(j["status"] == "zerado" for j in lista)
        pct = 100 * z / len(lista) if lista else 0
        return f"{z} / {len(lista)} - {pct:.1f}%".replace(".", ",")

    def mostrar_jogos(_e=None):
        jogos.delete(*jogos.get_children())
        s = atual()
        if not s:
            return
        dir_.configure(text=f"{s['nome']}  (total zerado: {placar(s['jogos'])})")
        grupos = {}
        for i, j in enumerate(s["jogos"]):
            grupos.setdefault(j["grupo"], []).append((i, j))
        for n, (grupo, itens) in enumerate(grupos.items()):
            pai = jogos.insert("", "end", iid=f"g{n}", open=True, tags=("grupo",),
                               text=f"{grupo}  ({placar([j for _, j in itens])})")
            for i, j in itens:
                jogos.insert(pai, "end", iid=str(i), text=j["nome"], tags=(j["status"],),
                             values=(j["status"].capitalize(), j["data"]))

    def mostrar_series(indice=None):
        resumo.delete(*resumo.get_children())
        for i, s in enumerate(series):
            resumo.insert("", "end", iid=str(i), values=(s["nome"], placar(s["jogos"])))
        if series:
            resumo.selection_set(str(indice if indice is not None else 0))
        mostrar_jogos()

    def indice():
        return int(resumo.selection()[0])

    def criar():
        nome = nome_serie.get().strip()
        if nome:
            series.append({"nome": nome, "jogos": []})
            nome_serie.set("")
            salvar()
            mostrar_series(len(series) - 1)

    def apagar():
        s = atual()
        if s and msg.askyesno("Remover série", f"Remover '{s['nome']}' e todos os jogos dela?"):
            series.remove(s)
            salvar()
            mostrar_series()

    data_var = tk.StringVar()

    def marcar(status):
        s = atual()
        itens = [int(i) for i in jogos.selection() if i.isdigit()]
        data = _ler_data(mod, data_var.get()) if status else ""
        if not s or not itens or data is None:
            return
        for i in itens:
            s["jogos"][i].update(status=status, data=data)
        salvar()
        mostrar_series(indice())

    def remover_jogos():
        s = atual()
        itens = sorted((int(i) for i in jogos.selection() if i.isdigit()), reverse=True)
        if s and itens and msg.askyesno("Remover", f"Remover {len(itens)} jogo(s) da série?"):
            for i in itens:
                del s["jogos"][i]
            salvar()
            mostrar_series(indice())

    def adicionar_varios():
        s = atual()
        if not s:
            msg.showinfo("Séries", "Crie ou selecione uma série primeiro.")
            return
        janela = tk.Toplevel(app.root, bg=PAINEL, padx=12, pady=12)
        janela.title("Adicionar jogos")
        ttk.Label(janela, text="Grupo (ex.: Série Principal, Spin-Off)").pack(anchor="w")
        grupo = tk.StringVar(value="Série Principal")
        ttk.Entry(janela, textvariable=grupo).pack(fill="x", pady=(2, 8))
        ttk.Label(janela, text="Um jogo por linha (pode colar da planilha, com a coluna de data)").pack(anchor="w")
        caixa = tk.Text(janela, width=70, height=18, bg=CAMPO, fg=TEXTO,
                        insertbackground=TEXTO, relief="flat")
        caixa.pack(pady=(2, 8))

        def confirmar():
            zerados = {g.get("jogo", "").lower(): g.get("fim", "") for g in app.jogos}
            novos = []
            for linha in caixa.get("1.0", "end").splitlines():
                partes = [p.strip() for p in linha.split("\t")]
                if not partes[0]:
                    continue
                try:
                    data = _data(mod, partes[1] if len(partes) > 1 else "")
                except ValueError:
                    data = ""
                ja = partes[0].lower() in zerados
                data = data or zerados.get(partes[0].lower(), "")
                novos.append({"nome": partes[0], "grupo": grupo.get().strip() or "Série Principal",
                              "status": "zerado" if data or ja else "", "data": data})
            s["jogos"].extend(novos)
            salvar()
            janela.destroy()
            mostrar_series(series.index(s))

        ttk.Button(janela, text="Adicionar", style="Red.TButton", command=confirmar).pack()

    botoes = tk.Frame(esq, bg=PAINEL)
    botoes.pack(fill="x")
    ttk.Button(botoes, text="Criar série", style="Red.TButton", command=criar).pack(side="left")
    ttk.Button(botoes, text="Remover série", style="Dark.TButton", command=apagar).pack(side="right")

    ttk.Button(topo, text="Adicionar jogos", style="Red.TButton", command=adicionar_varios).pack(side="left")
    ttk.Label(topo, text="Data").pack(side="left", padx=(16, 4))
    ttk.Entry(topo, textvariable=data_var, width=12).pack(side="left")
    for rotulo, status in (("Zerado", "zerado"), ("Desmarcar", "")):
        ttk.Button(topo, text=rotulo, style="Dark.TButton",
                   command=lambda st=status: marcar(st)).pack(side="left", padx=(6, 0))
    ttk.Button(topo, text="Remover jogo", style="Dark.TButton", command=remover_jogos).pack(side="right")

    def editar(_e=None):
        s = atual()
        sel = [i for i in jogos.selection() if i.isdigit()]
        if not s or not sel:
            return
        j = s["jogos"][int(sel[0])]

        def salvar_edicao(d):
            data = _ler_data(mod, d["data"])
            if data is None or not d["nome"]:
                return False
            j.update(nome=d["nome"], grupo=d["grupo"] or j["grupo"], data=data,
                     status="zerado" if data else j["status"])
            salvar()
            mostrar_series(series.index(s))
            return True

        formulario(app, "Editar jogo", [("nome", "Nome", "texto"), ("grupo", "Grupo", "texto"),
                                        ("data", "Data em que zerou", "data")], j, salvar_edicao)

    menu = tk.Menu(app.root, tearoff=0, bg=PAINEL, fg=TEXTO, activebackground=VERMELHO)
    menu.add_command(label="Editar", command=editar)
    menu.add_command(label="Remover", command=remover_jogos)

    def botao_direito(e):
        linha = jogos.identify_row(e.y)
        if linha.isdigit():
            jogos.selection_set(linha)
            menu.tk_popup(e.x_root, e.y_root)

    jogos.bind("<Button-3>", botao_direito)
    jogos.bind("<Double-1>", editar)
    resumo.bind("<<TreeviewSelect>>", mostrar_jogos)
    mostrar_series()


def aplicar_extras(app):
    mod = sys.modules[type(app).__module__]
    _conquistas(app, mod)
    _series(app, mod)
    criar_abas(app, mod, _data)
