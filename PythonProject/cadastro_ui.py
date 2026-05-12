"""
Modulo da janela de cadastro de aluno (modal Tkinter).
Permite cadastrar novos alunos diretamente pela interface.
Tambem suporta auto-preenchimento do UID via leitura do RFID.
"""

import tkinter as tk
from tkinter import ttk, messagebox

import database
from ui_helpers import criar_botao_custom

EXERCICIOS_DISPONIVEIS = [
    "Desenvolvimento Ombro",
    "Rosca Direta",
    "Agachamento",
    "Elevacao Lateral",
]


def abrir_janela_cadastro(parent, ser_arduino=None, on_cadastro_callback=None):
    """
    Modal de cadastro de aluno.

    Args:
        parent: janela Tkinter pai
        ser_arduino: serial.Serial do Arduino (opcional, para ler UID via RFID)
        on_cadastro_callback: funcao chamada apos cadastro com sucesso
    """
    win = tk.Toplevel(parent)
    win.title("Smart Gym - Cadastro de Aluno")
    win.geometry("440x440")
    win.configure(bg='#0a0a0a')
    win.transient(parent)
    win.grab_set()

    # Header
    tk.Label(win, text="CADASTRAR NOVO ALUNO",
             font=("Arial", 14, "bold"),
             fg='#00c8ff', bg='#0a0a0a').pack(pady=(15, 5))
    tk.Label(win, text="Preencha os dados ou aproxime o cartao RFID",
             font=("Arial", 8), fg='#888', bg='#0a0a0a').pack(pady=(0, 12))

    # Container de formulario
    form = tk.Frame(win, bg='#181818')
    form.pack(fill='both', expand=True, padx=20, pady=4)

    # === UID com botao de leitura ===
    tk.Label(form, text="UID DO CARTAO RFID",
             font=("Arial", 8, "bold"),
             fg='#888', bg='#181818').pack(anchor='w', padx=15, pady=(15, 2))

    frame_uid = tk.Frame(form, bg='#181818')
    frame_uid.pack(fill='x', padx=15)

    var_uid = tk.StringVar()
    entry_uid = tk.Entry(frame_uid, textvariable=var_uid,
                         font=("Courier", 11), bg='#0a0a0a', fg='white',
                         insertbackground='white', relief='flat')
    entry_uid.pack(side='left', fill='x', expand=True, ipady=6, padx=(0, 5))

    lbl_status_uid = tk.Label(form, text="", font=("Arial", 7),
                              fg='#888', bg='#181818')
    lbl_status_uid.pack(anchor='w', padx=15, pady=(2, 8))

    lendo_rfid = {'ativo': False}

    def ler_rfid():
        """Le proxima tag aproximada do leitor."""
        if not ser_arduino:
            messagebox.showwarning("Arduino", "Arduino nao conectado.", parent=win)
            return
        if lendo_rfid['ativo']:
            return
        lendo_rfid['ativo'] = True
        lbl_status_uid.config(text="Aguardando aproximacao do cartao...", fg='#ffaa00')
        try:
            ser_arduino.reset_input_buffer()
        except Exception:
            pass

        def poll():
            if not lendo_rfid['ativo']:
                return
            try:
                if ser_arduino.in_waiting > 0:
                    raw = ser_arduino.readline().decode('utf-8', errors='ignore').strip()
                    if "UID:" in raw:
                        raw = raw.split("UID:")[-1].strip()
                    if raw and len(raw) > 5:
                        var_uid.set(raw)
                        lbl_status_uid.config(text=f"Cartao lido: {raw}", fg='#00ff88')
                        lendo_rfid['ativo'] = False
                        return
            except Exception:
                pass
            win.after(150, poll)

        poll()

    btn_rfid = criar_botao_custom(
        frame_uid, "Ler RFID", ler_rfid,
        bg='#2563eb', fg='white', hover_bg='#1d4ed8',
        fonte=("Arial", 8, "bold"), padx=12, pady=6
    )
    btn_rfid.pack(side='right')

    # === Nome ===
    tk.Label(form, text="NOME COMPLETO",
             font=("Arial", 8, "bold"),
             fg='#888', bg='#181818').pack(anchor='w', padx=15, pady=(2, 2))
    var_nome = tk.StringVar()
    tk.Entry(form, textvariable=var_nome,
             font=("Arial", 10), bg='#0a0a0a', fg='white',
             insertbackground='white', relief='flat'
             ).pack(fill='x', padx=15, ipady=6, pady=(0, 10))

    # === Exercicio ===
    tk.Label(form, text="EXERCICIO",
             font=("Arial", 8, "bold"),
             fg='#888', bg='#181818').pack(anchor='w', padx=15, pady=(2, 2))
    var_exercicio = tk.StringVar(value=EXERCICIOS_DISPONIVEIS[0])
    combo = ttk.Combobox(form, textvariable=var_exercicio,
                         values=EXERCICIOS_DISPONIVEIS, state='readonly',
                         font=("Arial", 10))
    combo.pack(fill='x', padx=15, pady=(0, 10), ipady=2)

    # === Objetivo ===
    tk.Label(form, text="OBJETIVO DE REPETICOES",
             font=("Arial", 8, "bold"),
             fg='#888', bg='#181818').pack(anchor='w', padx=15, pady=(2, 2))
    var_objetivo = tk.IntVar(value=8)
    spin = tk.Spinbox(form, from_=1, to=50, textvariable=var_objetivo,
                      font=("Arial", 10), bg='#0a0a0a', fg='white',
                      insertbackground='white', relief='flat',
                      buttonbackground='#262626')
    spin.pack(fill='x', padx=15, pady=(0, 15), ipady=4)

    # === Botoes ===
    frame_btn = tk.Frame(win, bg='#0a0a0a')
    frame_btn.pack(fill='x', padx=20, pady=12)

    def salvar():
        uid = var_uid.get().strip()
        nome = var_nome.get().strip()
        exercicio = var_exercicio.get()
        objetivo = var_objetivo.get()

        if not uid:
            messagebox.showerror("Erro", "UID do cartao e obrigatorio.", parent=win)
            return
        if not nome:
            messagebox.showerror("Erro", "Nome e obrigatorio.", parent=win)
            return
        if objetivo < 1:
            messagebox.showerror("Erro", "Objetivo deve ser >= 1.", parent=win)
            return

        if database.cadastrar_aluno(uid, nome, exercicio, objetivo):
            messagebox.showinfo("Sucesso",
                                f"{nome} cadastrado!\nUID: {uid}",
                                parent=win)
            if on_cadastro_callback:
                on_cadastro_callback()
            win.destroy()
        else:
            messagebox.showerror("Erro",
                                 f"UID '{uid}' ja esta cadastrado.",
                                 parent=win)

    def cancelar():
        lendo_rfid['ativo'] = False
        win.destroy()

    criar_botao_custom(
        frame_btn, "Cadastrar", salvar,
        bg='#16a34a', fg='white', hover_bg='#15803d',
        fonte=("Arial", 10, "bold"), padx=20, pady=10
    ).pack(side='right')

    criar_botao_custom(
        frame_btn, "Cancelar", cancelar,
        bg='#475569', fg='white', hover_bg='#64748b',
        fonte=("Arial", 10, "bold"), padx=16, pady=10
    ).pack(side='right', padx=6)

    win.protocol("WM_DELETE_WINDOW", cancelar)
    entry_uid.focus()


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("300x100")
    tk.Button(root, text="Cadastrar aluno",
              command=lambda: abrir_janela_cadastro(root,
                  on_cadastro_callback=lambda: print("Cadastrado!"))).pack(pady=30)
    root.mainloop()
