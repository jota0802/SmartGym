"""
Modulo de configuracoes da aplicacao.
Salva/carrega preferencias em settings.json.
"""

import json
import os
import tkinter as tk
from tkinter import ttk

from ui_helpers import criar_botao_custom

SETTINGS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'settings.json')

# Padrao
DEFAULTS = {
    "margem_acima": 20,        # pixels que cotovelo precisa subir acima do ombro
    "margem_abaixo": 20,       # pixels que cotovelo precisa descer abaixo do ombro
    "audio_ativado": True,     # liga/desliga sons
    "voz_ativada": True,       # liga/desliga TTS
    "limite_treino_rapido": 35,   # segundos
    "descanso_rapido": 90,        # segundos quando treino < limite
    "descanso_normal": 60,        # segundos quando treino >= limite
}


def carregar():
    """Carrega settings do arquivo JSON. Cria com padroes se nao existir."""
    if not os.path.exists(SETTINGS_PATH):
        salvar(DEFAULTS.copy())
        return DEFAULTS.copy()
    try:
        with open(SETTINGS_PATH, 'r') as f:
            dados = json.load(f)
        # Garante que todas as chaves existam
        for k, v in DEFAULTS.items():
            if k not in dados:
                dados[k] = v
        return dados
    except Exception:
        return DEFAULTS.copy()


def salvar(dados):
    """Persiste settings no arquivo JSON."""
    with open(SETTINGS_PATH, 'w') as f:
        json.dump(dados, f, indent=2)


def abrir_janela_settings(parent, on_save_callback=None):
    """Modal de configuracoes."""
    win = tk.Toplevel(parent)
    win.title("Smart Gym - Configuracoes")
    win.geometry("440x540")
    win.configure(bg='#0a0a0a')
    win.transient(parent)
    win.grab_set()

    cfg = carregar()

    # Header
    tk.Label(win, text="CONFIGURACOES",
             font=("Arial", 14, "bold"),
             fg='#00c8ff', bg='#0a0a0a').pack(pady=(15, 5))
    tk.Label(win, text="Ajuste a sensibilidade e o comportamento do sistema",
             font=("Arial", 8), fg='#888', bg='#0a0a0a').pack(pady=(0, 15))

    # === Sensibilidade ===
    secao_sens = tk.Frame(win, bg='#181818')
    secao_sens.pack(fill='x', padx=20, pady=4)
    tk.Label(secao_sens, text="SENSIBILIDADE DA CONTAGEM",
             font=("Arial", 8, "bold"),
             fg='#888', bg='#181818').pack(anchor='w', padx=15, pady=(12, 8))

    var_acima = tk.IntVar(value=cfg['margem_acima'])
    var_abaixo = tk.IntVar(value=cfg['margem_abaixo'])

    def slider_row(parent, label, var, minimo, maximo, descricao):
        f = tk.Frame(parent, bg='#181818')
        f.pack(fill='x', padx=15, pady=4)
        topo = tk.Frame(f, bg='#181818')
        topo.pack(fill='x')
        tk.Label(topo, text=label, font=("Arial", 9),
                 fg='white', bg='#181818').pack(side='left')
        lbl_val = tk.Label(topo, text=f"{var.get()} px",
                           font=("Arial", 9, "bold"),
                           fg='#00c8ff', bg='#181818')
        lbl_val.pack(side='right')

        def on_change(val):
            lbl_val.config(text=f"{int(float(val))} px")

        scale = ttk.Scale(f, from_=minimo, to=maximo,
                          orient='horizontal', variable=var,
                          command=on_change)
        scale.pack(fill='x', pady=(2, 0))
        tk.Label(f, text=descricao, font=("Arial", 7),
                 fg='#666', bg='#181818').pack(anchor='w')

    slider_row(secao_sens, "Margem ACIMA", var_acima, 5, 50,
               "Quantos pixels o cotovelo precisa subir acima da linha do ombro")
    slider_row(secao_sens, "Margem ABAIXO", var_abaixo, 5, 50,
               "Quantos pixels o cotovelo precisa descer para resetar a rep")
    tk.Label(secao_sens, text="", bg='#181818').pack(pady=4)

    # === Descanso ===
    secao_desc = tk.Frame(win, bg='#181818')
    secao_desc.pack(fill='x', padx=20, pady=4)
    tk.Label(secao_desc, text="DESCANSO ADAPTATIVO",
             font=("Arial", 8, "bold"),
             fg='#888', bg='#181818').pack(anchor='w', padx=15, pady=(12, 8))

    var_limite = tk.IntVar(value=cfg['limite_treino_rapido'])
    var_rapido = tk.IntVar(value=cfg['descanso_rapido'])
    var_normal = tk.IntVar(value=cfg['descanso_normal'])

    def slider_seg(parent, label, var, minimo, maximo, descricao):
        f = tk.Frame(parent, bg='#181818')
        f.pack(fill='x', padx=15, pady=4)
        topo = tk.Frame(f, bg='#181818')
        topo.pack(fill='x')
        tk.Label(topo, text=label, font=("Arial", 9),
                 fg='white', bg='#181818').pack(side='left')
        lbl_val = tk.Label(topo, text=f"{var.get()} s",
                           font=("Arial", 9, "bold"),
                           fg='#00c8ff', bg='#181818')
        lbl_val.pack(side='right')

        def on_change(val):
            lbl_val.config(text=f"{int(float(val))} s")

        scale = ttk.Scale(f, from_=minimo, to=maximo,
                          orient='horizontal', variable=var,
                          command=on_change)
        scale.pack(fill='x', pady=(2, 0))
        tk.Label(f, text=descricao, font=("Arial", 7),
                 fg='#666', bg='#181818').pack(anchor='w')

    slider_seg(secao_desc, "Limite ritmo rapido", var_limite, 10, 120,
               "Treinos abaixo desse tempo recebem descanso maior")
    slider_seg(secao_desc, "Descanso rapido", var_rapido, 30, 180,
               "Quando treino < limite acima")
    slider_seg(secao_desc, "Descanso normal", var_normal, 30, 180,
               "Quando treino >= limite acima")
    tk.Label(secao_desc, text="", bg='#181818').pack(pady=4)

    # === Audio ===
    secao_audio = tk.Frame(win, bg='#181818')
    secao_audio.pack(fill='x', padx=20, pady=4)
    tk.Label(secao_audio, text="AUDIO",
             font=("Arial", 8, "bold"),
             fg='#888', bg='#181818').pack(anchor='w', padx=15, pady=(12, 8))

    var_audio = tk.BooleanVar(value=cfg['audio_ativado'])
    var_voz = tk.BooleanVar(value=cfg['voz_ativada'])

    tk.Checkbutton(secao_audio, text="Sons (beep / sucesso)",
                   variable=var_audio, bg='#181818', fg='white',
                   selectcolor='#0a0a0a', activebackground='#181818',
                   activeforeground='white', font=("Arial", 9)
                   ).pack(anchor='w', padx=15, pady=2)
    tk.Checkbutton(secao_audio, text="Voz (boas-vindas e instrucoes)",
                   variable=var_voz, bg='#181818', fg='white',
                   selectcolor='#0a0a0a', activebackground='#181818',
                   activeforeground='white', font=("Arial", 9)
                   ).pack(anchor='w', padx=15, pady=(2, 12))

    # === Botoes ===
    frame_btn = tk.Frame(win, bg='#0a0a0a')
    frame_btn.pack(fill='x', padx=20, pady=15)

    def salvar_e_fechar():
        novo = {
            'margem_acima': var_acima.get(),
            'margem_abaixo': var_abaixo.get(),
            'audio_ativado': var_audio.get(),
            'voz_ativada': var_voz.get(),
            'limite_treino_rapido': var_limite.get(),
            'descanso_rapido': var_rapido.get(),
            'descanso_normal': var_normal.get(),
        }
        salvar(novo)
        if on_save_callback:
            on_save_callback(novo)
        win.destroy()

    def restaurar_padrao():
        var_acima.set(DEFAULTS['margem_acima'])
        var_abaixo.set(DEFAULTS['margem_abaixo'])
        var_audio.set(DEFAULTS['audio_ativado'])
        var_voz.set(DEFAULTS['voz_ativada'])
        var_limite.set(DEFAULTS['limite_treino_rapido'])
        var_rapido.set(DEFAULTS['descanso_rapido'])
        var_normal.set(DEFAULTS['descanso_normal'])

    criar_botao_custom(
        frame_btn, "Restaurar Padrao", restaurar_padrao,
        bg='#475569', fg='white', hover_bg='#64748b',
        fonte=("Arial", 9, "bold"), padx=14, pady=8
    ).pack(side='left')

    criar_botao_custom(
        frame_btn, "Salvar", salvar_e_fechar,
        bg='#16a34a', fg='white', hover_bg='#15803d',
        fonte=("Arial", 9, "bold"), padx=18, pady=8
    ).pack(side='right')

    criar_botao_custom(
        frame_btn, "Cancelar", win.destroy,
        bg='#475569', fg='white', hover_bg='#64748b',
        fonte=("Arial", 9, "bold"), padx=14, pady=8
    ).pack(side='right', padx=6)


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("300x100")
    tk.Button(root, text="Configuracoes",
              command=lambda: abrir_janela_settings(root,
                  on_save_callback=lambda c: print("Salvo:", c))).pack(pady=30)
    root.mainloop()
