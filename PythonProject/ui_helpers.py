"""
Helpers de UI compartilhados.
Inclui um botao customizado (Frame+Label) com cores garantidas em qualquer plataforma.
"""

import tkinter as tk


def criar_botao_custom(parent, texto, comando, bg, fg='#ffffff',
                        hover_bg=None, hover_fg=None,
                        fonte=("Arial", 9, "bold"),
                        padx=12, pady=8):
    """
    Cria um botao com Frame + Label que respeita cores em qualquer plataforma
    (workaround pra tk.Button no macOS que nao renderiza bg corretamente).
    """
    if hover_bg is None:
        # Auto-darken
        hover_bg = bg
    if hover_fg is None:
        hover_fg = fg

    container = tk.Frame(parent, bg=bg, cursor='hand2',
                         highlightthickness=0, bd=0)
    label = tk.Label(container, text=texto, bg=bg, fg=fg,
                     font=fonte, cursor='hand2')
    label.pack(fill='both', expand=True, padx=padx, pady=pady)

    def on_click(_):
        comando()

    def on_enter(_):
        container.config(bg=hover_bg)
        label.config(bg=hover_bg, fg=hover_fg)

    def on_leave(_):
        container.config(bg=bg)
        label.config(bg=bg, fg=fg)

    for w in (container, label):
        w.bind('<Button-1>', on_click)
        w.bind('<Enter>', on_enter)
        w.bind('<Leave>', on_leave)

    return container
