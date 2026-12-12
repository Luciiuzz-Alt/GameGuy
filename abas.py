"""Janela de edição e as abas Em Andamento, Para Jogar e Comentários."""
import json
import sys
import time
import tkinter as tk
from tkinter import ttk

from tema import FUNDO, PAINEL, CAMPO, VERMELHO, TEXTO, APAGADO


def _baixar(app, url, janela):
    """Baixa a imagem para a pasta de capas e devolve o caminho."""
    mod = sys.modules[type(app).__module__]
    if not url.startswith(("http://", "https://")):
        mod.messagebox.showwarning("URL inválida", "A URL precisa começar com http:// ou https://", parent=janela)
        return None
    destino = mod.CAPAS_DIR / f"_temp_url_{time.time_ns()}.jpg"
    try:
        pedido = mod.Request(url, headers={"User-Agent": "Mozilla/5.0 (GameGuy App)"})
        with mod.urlopen(pedido, timeout=15) as resposta:
            destino.write_bytes(resposta.read())
        if mod.HAS_PIL:
            with mod.Image.open(destino) as img:
                extensao = "." + img.format.lower()
                img.verify()
            destino = destino.replace(destino.with_suffix(extensao))
    except Exception as erro:
        destino.unlink(missing_ok=True)
        mod.messagebox.showerror("Erro ao baixar", f"Não foi possível usar essa imagem:\n{erro}", parent=janela)
        return None
    return str(destino)


def formulario(app, titulo, campos, valores, ao_salvar):
    """campos: (chave, rótulo, tipo). ao_salvar(dados) devolve True para fechar."""
    mod_dialogo = tk.Toplevel(app.root, bg=PAINEL, padx=14, pady=14)
    mod_dialogo.title(titulo)
    mod_dialogo.transient(app.root)
    leitores = {}
    for chave, rotulo, tipo in campos:
        ttk.Label(mod_dialogo, text=rotulo).pack(anchor="w", pady=(6, 2))
        valor = str(valores.get(chave, ""))
        if tipo == "longo":
            w = tk.Text(mod_dialogo, width=60, height=10, wrap="word", bg=CAMPO, fg=TEXTO,
                        insertbackground=TEXTO, relief="flat", font=("Segoe UI", 10))
            w.insert("1.0", valor)
            w.pack(fill="x")
            leitores[chave] = lambda w=w: w.get("1.0", "end").strip()
            continue
        var = tk.StringVar(value=valor)
        leitores[chave] = lambda v=var: v.get().strip()
        if tipo == "simnao":
            ttk.Combobox(mod_dialogo, textvariable=var, values=["Sim", "Não"], state="readonly").pack(fill="x")
        elif tipo == "jogo":
            ttk.Combobox(mod_dialogo, textvariable=var, width=58,
                         values=[g.get("jogo", "") for g in app.jogos]).pack(fill="x")
        elif tipo == "capa":
            linha = tk.Frame(mod_dialogo, bg=PAINEL)
            linha.pack(fill="x")
            ttk.Entry(linha, textvariable=var, width=45).pack(side="left", fill="x", expand=True)

            def escolher(v=var):
                from tkinter import filedialog
                caminho = filedialog.askopenfilename(
                    parent=mod_dialogo, filetypes=[("Imagens", "*.png *.jpg *.jpeg *.webp")])
                if caminho:
                    v.set(caminho)

            ttk.Button(linha, text="Escolher", style="Dark.TButton", command=escolher).pack(side="left", padx=(6, 0))

            ttk.Label(mod_dialogo, text="Ou cole a URL da imagem").pack(anchor="w", pady=(6, 2))
            linha_url = tk.Frame(mod_dialogo, bg=PAINEL)
            linha_url.pack(fill="x")
            url_var = tk.StringVar()
            ttk.Entry(linha_url, textvariable=url_var, width=45).pack(side="left", fill="x", expand=True)

            def baixar(u=url_var, v=var):
                caminho = _baixar(app, u.get().strip(), mod_dialogo)
                if caminho:
                    v.set(caminho)

            ttk.Button(linha_url, text="Baixar URL", style="Dark.TButton", command=baixar).pack(side="left", padx=(6, 0))
        else:
            ttk.Entry(mod_dialogo, textvariable=var, width=60).pack(fill="x")

    def salvar():
        if ao_salvar({k: ler() for k, ler in leitores.items()}):
            mod_dialogo.destroy()

    ttk.Button(mod_dialogo, text="Salvar", style="Red.TButton", command=salvar).pack(pady=(12, 0))


def _aba_lista(app, mod, data_br, titulo, nome_arquivo, campos):
    arquivo = mod.BASE_DIR / nome_arquivo
    try:
        itens = json.loads(arquivo.read_text(encoding="utf-8"))
    except FileNotFoundError:
        itens = []
    except (OSError, ValueError):
        mod.messagebox.showerror(titulo, f"Não consegui ler {nome_arquivo}. A aba não será aberta.")
        return

    aba = tk.Frame(app.notebook, bg=FUNDO)
    app.notebook.add(aba, text=titulo)
    barra = tk.Frame(aba, bg=FUNDO)
    barra.pack(fill="x", pady=8)
    corpo = tk.Frame(aba, bg=FUNDO)
    corpo.pack(fill="both", expand=True)

    colunas = [c for c in campos if c[2] not in ("capa", "longo")]
    tabela = ttk.Treeview(corpo, columns=[c[0] for c in colunas], show="headings", style="Series.Treeview")
    for chave, rotulo, _ in colunas:
        tabela.heading(chave, text=rotulo.split(" (")[0])
        tabela.column(chave, width=260 if chave == "jogo" else 120,
                      anchor="w" if chave == "jogo" else "center")
    tabela.tag_configure("Sim", background="#1f6b3f", foreground="#ffffff")
    tabela.tag_configure("Não", background="#6e2b33", foreground="#ffffff")
    tabela.pack(side="left", fill="both", expand=True)

    com_capa = any(c[2] in ("capa", "longo") for c in campos)
    foto = {}
    if com_capa:
        lado = tk.Frame(corpo, bg=PAINEL, width=360, padx=12, pady=12)
        lado.pack(side="right", fill="y", padx=(10, 0))
        lado.pack_propagate(False)
        nome_lbl = tk.Label(lado, bg=PAINEL, fg=TEXTO, font=("Bahnschrift", 14, "bold"), wraplength=330)
        nome_lbl.pack()
        capa_lbl = tk.Label(lado, bg=PAINEL, fg=APAGADO)
        capa_lbl.pack(pady=8)
        texto_lbl = tk.Label(lado, bg=PAINEL, fg=TEXTO, wraplength=330, justify="left", font=("Segoe UI", 10))
        texto_lbl.pack(anchor="w")

    def selecionado():
        sel = tabela.selection()
        return itens[int(sel[0])] if sel else None

    def capa_zerado(nome):
        return next((g.get("capa", "") for g in app.jogos
                     if g.get("jogo", "").lower() == nome.lower()), "")

    def mostrar(_e=None):
        if not com_capa:
            return
        item = selecionado() or next((i for i in itens if i.get("prioridade") == "Sim"), {})
        nome_lbl.configure(text=item.get("jogo", "Selecione um jogo"))
        texto_lbl.configure(text=item.get("texto", ""))
        foto.clear()
        capa = item.get("capa") or capa_zerado(item.get("jogo", ""))
        if mod.HAS_PIL and capa:
            try:
                img = mod.Image.open(mod.BASE_DIR / capa)
                img.thumbnail((220, 300))
                foto["img"] = mod.ImageTk.PhotoImage(img)
            except Exception:
                pass
        capa_lbl.configure(image=foto.get("img", ""), text="" if foto else "Sem capa")

    def gravar():
        arquivo.write_text(json.dumps(itens, ensure_ascii=False, indent=2), encoding="utf-8")
        tabela.delete(*tabela.get_children())
        for i, item in enumerate(itens):
            tabela.insert("", "end", iid=str(i), tags=(item.get("tenho", ""),),
                          values=[item.get(c[0], "") for c in colunas])
        mostrar()

    def abrir(item=None):
        def salvar(d):
            if not d["jogo"]:
                mod.messagebox.showwarning(titulo, "Informe o nome do jogo.")
                return False
            if "texto" in d and d["jogo"].lower() not in [g.get("jogo", "").lower() for g in app.jogos]:
                mod.messagebox.showwarning(titulo, "Escolha um jogo da lista de zerados.")
                return False
            try:
                if "inicio" in d:
                    d["inicio"] = data_br(mod, d["inicio"])
                if "capa" in d:
                    if not d["capa"]:  # usa a capa de um jogo já zerado, se houver
                        rel = capa_zerado(d["jogo"])
                        d["capa"] = str(mod.BASE_DIR / rel) if rel else ""
                    if d["capa"] and d["capa"] != (item or {}).get("capa"):
                        d["capa"] = app._copiar_capa_para_pasta(d["capa"], d["jogo"])
            except (ValueError, OSError) as erro:
                mod.messagebox.showwarning(titulo, str(erro))
                return False
            if item is None:
                itens.append(d)
            else:
                item.update(d)
            gravar()
            return True

        formulario(app, titulo, campos, item or {}, salvar)

    def editar(_e=None):
        if selecionado() is not None:
            abrir(selecionado())

    def remover():
        item = selecionado()
        if item and mod.messagebox.askyesno(titulo, f"Remover '{item['jogo']}'?"):
            itens.remove(item)
            gravar()

    menu = tk.Menu(app.root, tearoff=0, bg=PAINEL, fg=TEXTO, activebackground=VERMELHO)
    menu.add_command(label="Editar", command=editar)
    menu.add_command(label="Remover", command=remover)

    def botao_direito(e):
        linha = tabela.identify_row(e.y)
        if linha:
            tabela.selection_set(linha)
            menu.tk_popup(e.x_root, e.y_root)

    tabela.bind("<Button-3>", botao_direito)
    tabela.bind("<Double-1>", editar)
    tabela.bind("<<TreeviewSelect>>", mostrar)
    ttk.Button(barra, text="Adicionar", style="Red.TButton", command=abrir).pack(side="left")
    ttk.Button(barra, text="Editar", style="Dark.TButton", command=editar).pack(side="left", padx=6)
    ttk.Button(barra, text="Remover", style="Dark.TButton", command=remover).pack(side="left")
    gravar()


def criar_abas(app, mod, data_br):
    _aba_lista(app, mod, data_br, "Em Andamento", "andamento.json", [
        ("jogo", "Jogo", "jogo"), ("plataforma", "Plataforma", "texto"),
        ("inicio", "Iniciado em", "data"),
        ("capa", "Capa", "capa")])
    _aba_lista(app, mod, data_br, "Para Jogar", "para_jogar.json", [
        ("jogo", "Jogo", "texto"), ("plataforma", "Plataforma", "texto"), ("genero", "Gênero", "texto"),
        ("ano", "Ano de lançamento", "texto"), ("tenho", "Tenho o jogo?", "simnao"),
        ("prioridade", "Prioridade", "simnao"), ("capa", "Capa (opcional)", "capa")])
    _aba_lista(app, mod, data_br, "Comentários", "comentarios.json", [
        ("jogo", "Jogo zerado", "jogo"),
        ("texto", "Comentário ou análise", "longo")])
