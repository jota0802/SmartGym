"""
Smart Gym CP2 - Aplicacao Principal
Combina:
  - Tkinter (painel de informacoes / IHM)
  - OpenCV + MediaPipe (camera + esqueleto)
  - Arduino RFID (identificacao do aluno)
  - SQLite (cadastro e log de acessos)
  - Audio feedback (beep + TTS)
  - Cadencia / score de simetria / descanso adaptativo
  - Toolbar: cadastro, historico (grafico), export CSV, configuracoes
  - Multi-exercicio (Desenvolvimento Ombro, Rosca, Agachamento)
"""

import cv2
import time
import numpy as np
import serial
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

import os
import glob
import platform

import database
import settings as cfg_module
import exercicios
from exportar import exportar_historico_csv
from grafico_historico import abrir_janela_grafico
from settings import abrir_janela_settings
from cadastro_ui import abrir_janela_cadastro
from ui_helpers import criar_botao_custom

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'


# === DETECCAO AUTOMATICA DA PORTA SERIAL ===
def encontrar_porta_arduino():
    sistema = platform.system()
    if sistema == "Darwin":
        portas = glob.glob('/dev/cu.usbmodem*') + glob.glob('/dev/cu.usbserial*')
    elif sistema == "Linux":
        portas = glob.glob('/dev/ttyUSB*') + glob.glob('/dev/ttyACM*')
    else:
        portas = [f'COM{i}' for i in range(3, 20)]
    for porta in portas:
        try:
            s = serial.Serial(porta, 9600, timeout=0.1)
            print(f"Arduino encontrado: {porta}")
            return s
        except:
            continue
    return None


# === MEDIAPIPE ===
model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pose_landmarker_full.task')
base_options = python.BaseOptions(model_asset_path=model_path)
options = vision.PoseLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO
)
detector = vision.PoseLandmarker.create_from_options(options)


# === SUAVIZACAO TEMPORAL ===
SUAVIZACAO_FRAMES = 8


def suavizar_ponto(buffer, novo_valor, tamanho=SUAVIZACAO_FRAMES):
    buffer.append(novo_valor)
    if len(buffer) > tamanho:
        buffer.pop(0)
    if isinstance(novo_valor, list):
        return [int(np.mean([b[i] for b in buffer])) for i in range(len(novo_valor))]
    return float(np.mean(buffer))


def formatar_tempo(segundos):
    m, s = divmod(int(segundos), 60)
    return f"{m:02d}:{s:02d}"


# === APP PRINCIPAL ===
class SmartGymApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart Gym - Estacao Inteligente")
        self.root.geometry("540x820")
        self.root.configure(bg='#0a0a0a')
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Settings dinamicos
        self.settings = cfg_module.carregar()

        # Estado: AGUARDANDO_LOGIN | TREINO_ATIVO | RESUMO | DESCANSO
        self.estado = "AGUARDANDO_LOGIN"
        self.perfil_ativo = None
        self.exercicio_atual = exercicios.DesenvolvimentoOmbro
        self.contador_reps = 0
        self.estagio_exercicio = "abaixo"
        self.log_id_atual = None

        # Metricas do treino
        self.inicio_treino = None
        self.tempos_reps = []
        self.assimetrias = []
        self.ultimo_pico_esq = 0
        self.ultimo_pico_dir = 0

        # Descanso
        self.tempo_descanso_restante = 0

        # Buffers de suavizacao (genericos, indexados por nome)
        self.buffers = {}

        # StringVars
        self.var_status = tk.StringVar(value="AGUARDANDO LOGIN")
        self.var_nome = tk.StringVar(value="--")
        self.var_exercicio = tk.StringVar(value="--")
        self.var_reps = tk.StringVar(value="0")
        self.var_objetivo = tk.StringVar(value="/0")
        self.var_fase = tk.StringVar(value="--")
        self.var_uid = tk.StringVar(value="--")
        self.var_total_reps = tk.StringVar(value="0")
        self.var_total_treinos = tk.StringVar(value="0")
        self.var_tempo = tk.StringVar(value="00:00")
        self.var_cadencia = tk.StringVar(value="--")
        self.var_simetria = tk.StringVar(value="--")
        self.var_descanso = tk.StringVar(value="")

        # Inicializacao
        database.init_db()
        self.setup_ui()

        self.ser = encontrar_porta_arduino()
        self.arduino_conectado = self.ser is not None
        if self.arduino_conectado:
            time.sleep(1)
            self.ser.reset_input_buffer()
            print("Arduino ON - Sistema de Identificacao Pronto")
        else:
            print("Arduino OFF - Apenas modo Convidado disponivel (tecla 'S')")

        self.cap = cv2.VideoCapture(0)
        self.running = True

        self.atualizar_historico()
        self.frame_loop()
        self.tick_relogio()

    # ---------- AUDIO HELPERS ----------
    def tocar_som(self, nome_aiff):
        if not self.settings.get('audio_ativado', True):
            return
        try:
            subprocess.Popen(
                ['afplay', f'/System/Library/Sounds/{nome_aiff}.aiff'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        except Exception:
            pass

    def falar(self, texto):
        if not self.settings.get('voz_ativada', True):
            return
        try:
            subprocess.Popen(
                ['say', '-v', 'Felipe', texto],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        except Exception:
            pass

    # ---------- UI HELPERS ----------
    def _adicionar_hover(self, widget, cor_normal, cor_hover):
        """Aplica efeito visual de hover em botoes (legacy)."""
        def on_enter(e):
            widget.config(bg=cor_hover)
        def on_leave(e):
            widget.config(bg=cor_normal)
        widget.bind('<Enter>', on_enter)
        widget.bind('<Leave>', on_leave)

    def _criar_botao_acao(self, parent, texto, comando, cor_bg, cor_hover,
                           tamanho_fonte=9, bold=True, cor_texto='#ffffff'):
        """Wrapper sobre criar_botao_custom para compatibilidade."""
        peso = "bold" if bold else "normal"
        return criar_botao_custom(
            parent, texto, comando,
            bg=cor_bg, fg=cor_texto, hover_bg=cor_hover,
            fonte=("Arial", tamanho_fonte, peso),
            padx=12, pady=9
        )

    # ---------- ACOES CONTEXTUAIS / BYPASS ----------
    def atualizar_acoes_contextuais(self):
        """Atualiza os botoes de acao baseado no estado atual."""
        # Limpa botoes antigos
        for widget in self.frame_acoes.winfo_children():
            widget.destroy()

        if self.estado == "AGUARDANDO_LOGIN":
            tk.Label(self.frame_acoes, text="ACOES RAPIDAS",
                     font=("Arial", 7, "bold"),
                     fg='#666', bg='#0a0a0a').pack(anchor='w', pady=(0, 2))
            btn = self._criar_botao_acao(
                self.frame_acoes,
                "▶  Entrar como Convidado",
                self.bypass_login_convidado,
                '#2563eb', '#1d4ed8',  # azul vibrante
                tamanho_fonte=10
            )
            btn.pack(fill='x')

        elif self.estado == "TREINO_ATIVO":
            tk.Label(self.frame_acoes, text="BYPASS / ATALHOS",
                     font=("Arial", 7, "bold"),
                     fg='#d97706', bg='#0a0a0a').pack(anchor='w', pady=(0, 2))

            row = tk.Frame(self.frame_acoes, bg='#0a0a0a')
            row.pack(fill='x')

            self._criar_botao_acao(
                row, "+1 Rep  [+]", self.bypass_add_rep,
                '#d97706', '#b45309',  # ambar (bypass)
                tamanho_fonte=9
            ).pack(side='left', expand=True, fill='x', padx=(0, 2))

            self._criar_botao_acao(
                row, "Concluir  [P]", self.bypass_concluir,
                '#7c3aed', '#6d28d9',  # roxo (finalizar)
                tamanho_fonte=9
            ).pack(side='left', expand=True, fill='x', padx=2)

            self._criar_botao_acao(
                row, "Cancelar", self.bypass_cancelar,
                '#dc2626', '#b91c1c',  # vermelho (perigo)
                tamanho_fonte=9
            ).pack(side='left', expand=True, fill='x', padx=(2, 0))

        elif self.estado == "DESCANSO":
            tk.Label(self.frame_acoes, text="BYPASS",
                     font=("Arial", 7, "bold"),
                     fg='#d97706', bg='#0a0a0a').pack(anchor='w', pady=(0, 2))
            btn = self._criar_botao_acao(
                self.frame_acoes,
                "⏭  Pular Descanso  [P]",
                self.bypass_pular_descanso,
                '#d97706', '#b45309',  # ambar
                tamanho_fonte=10
            )
            btn.pack(fill='x')

        elif self.estado == "RESUMO":
            tk.Label(self.frame_acoes, text="",
                     font=("Arial", 7), bg='#0a0a0a').pack()

    def bypass_login_convidado(self):
        if self.estado != "AGUARDANDO_LOGIN":
            return
        convidado = {
            'id': None, 'nome': 'Convidado',
            'exercicio': 'Desenvolvimento Ombro', 'objetivo': 5
        }
        self.fazer_login(convidado, uid_origem="CONVIDADO")

    def bypass_add_rep(self):
        """Adiciona uma rep manualmente (modo bypass/demo)."""
        if self.estado != "TREINO_ATIVO" or not self.perfil_ativo:
            return
        self.contador_reps += 1
        # Marca essa rep como bypass (assimetria 0 = perfeita)
        self.assimetrias.append(0)
        self.atualizar_contador(time.time())
        print(f"[BYPASS] +1 rep manual ({self.contador_reps}/{self.perfil_ativo['objetivo']})")

    def bypass_concluir(self):
        """Forca conclusao do treino atual (modo bypass)."""
        if self.estado != "TREINO_ATIVO" or not self.perfil_ativo:
            return
        # Completa as reps faltantes
        faltam = self.perfil_ativo['objetivo'] - self.contador_reps
        for _ in range(faltam):
            self.contador_reps += 1
            self.assimetrias.append(0)
        if self.contador_reps > 0:
            self.atualizar_contador(time.time())
        print(f"[BYPASS] Treino concluido manualmente")

    def bypass_cancelar(self):
        """Cancela o treino atual sem registrar conclusao."""
        if self.estado != "TREINO_ATIVO":
            return
        # Atualiza log com reps parciais (ja foi feito nas atualizacoes)
        # mas nao chama finalizar_treino
        self.estado = "AGUARDANDO_LOGIN"
        self.reset_estacao()
        self.atualizar_acoes_contextuais()
        print("[BYPASS] Treino cancelado")

    def bypass_pular_descanso(self):
        """Pula o descanso atual."""
        if self.estado != "DESCANSO":
            return
        self.tempo_descanso_restante = 0
        print("[BYPASS] Descanso pulado")

    def bypass_aumentar_objetivo(self):
        """+1 na meta de reps do treino atual."""
        if not self.perfil_ativo:
            return
        self.perfil_ativo['objetivo'] = self.perfil_ativo['objetivo'] + 1
        self.var_objetivo.set(f"/{self.perfil_ativo['objetivo']}")
        progresso = min(self.contador_reps / max(self.perfil_ativo['objetivo'], 1), 1.0) * 100
        self.progresso['value'] = progresso
        print(f"[OBJETIVO] Novo objetivo: {self.perfil_ativo['objetivo']}")

    def bypass_diminuir_objetivo(self):
        """-1 na meta de reps do treino atual."""
        if not self.perfil_ativo:
            return
        if self.perfil_ativo['objetivo'] <= 1:
            return
        self.perfil_ativo['objetivo'] = self.perfil_ativo['objetivo'] - 1
        self.var_objetivo.set(f"/{self.perfil_ativo['objetivo']}")
        progresso = min(self.contador_reps / max(self.perfil_ativo['objetivo'], 1), 1.0) * 100
        self.progresso['value'] = progresso
        # Se ja completou, finaliza imediato
        if self.estado == "TREINO_ATIVO" and self.contador_reps >= self.perfil_ativo['objetivo']:
            duracao = time.time() - self.inicio_treino if self.inicio_treino else 0
            cadencia = duracao / max(self.contador_reps, 1)
            score = self.calcular_score_simetria()
            self.finalizar_treino(duracao, cadencia, score)
        print(f"[OBJETIVO] Novo objetivo: {self.perfil_ativo['objetivo']}")

    def desenhar_atalhos_camera(self, frame, w, h):
        """Desenha overlay no rodape da janela da camera com atalhos do estado atual."""
        if self.estado == "AGUARDANDO_LOGIN":
            txt = "[S] Convidado    [Q] Sair"
        elif self.estado == "TREINO_ATIVO":
            txt = "[+] Add Rep    [P] Concluir    [R] Cancelar    [Q] Sair"
        elif self.estado == "DESCANSO":
            txt = "[P] Pular Descanso    [R] Reset    [Q] Sair"
        else:
            return

        overlay = frame.copy()
        cv2.rectangle(overlay, (0, h - 32), (w, h), (10, 10, 10), -1)
        cv2.addWeighted(overlay, 0.85, frame, 0.15, 0, frame)
        # Linha amarela superior
        cv2.line(frame, (0, h - 32), (w, h - 32), (36, 191, 251), 1)  # BGR de #fbbf24
        cv2.putText(frame, txt, (15, h - 11),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (220, 220, 220), 1, cv2.LINE_AA)

    # ---------- UI ----------
    def setup_ui(self):
        # Header
        header = tk.Frame(self.root, bg='#0a0a0a')
        header.pack(fill='x', pady=(15, 5))
        tk.Label(header, text="SMART GYM",
                 font=("Arial", 26, "bold"),
                 fg='#fbbf24', bg='#0a0a0a').pack(anchor='w', padx=22)
        tk.Label(header, text="Estacao Inteligente • Multi-exercicio",
                 font=("Arial", 9), fg='#888', bg='#0a0a0a').pack(anchor='w', padx=22, pady=(0, 5))

        # === Toolbar (4 botoes) ===
        tk.Label(self.root, text="GERENCIAR",
                 font=("Arial", 7, "bold"),
                 fg='#666', bg='#0a0a0a').pack(anchor='w', padx=22, pady=(2, 2))

        toolbar = tk.Frame(self.root, bg='#0a0a0a')
        toolbar.pack(fill='x', padx=20, pady=(0, 8))
        for txt, cmd, cor, hover in [
            ("+ Cadastrar",   self.abrir_cadastro, '#16a34a', '#15803d'),  # verde
            ("Historico",     self.abrir_grafico,  '#2563eb', '#1d4ed8'),  # azul
            ("Exportar CSV",  self.exportar_csv,   '#d97706', '#b45309'),  # ambar
            ("Configuracoes", self.abrir_settings, '#475569', '#334155'),  # slate
        ]:
            btn = self._criar_botao_acao(
                toolbar, txt, cmd, cor, hover, tamanho_fonte=9
            )
            btn.pack(side='left', expand=True, fill='x', padx=2)

        # Status
        self.lbl_status = tk.Label(
            self.root, textvariable=self.var_status,
            font=("Arial", 12, "bold"),
            bg='#222222', fg='#ffaa00', pady=10
        )
        self.lbl_status.pack(fill='x', padx=20, pady=8)

        # === Card de acoes contextuais (BYPASS / atalhos) ===
        self.frame_acoes = tk.Frame(self.root, bg='#0a0a0a')
        self.frame_acoes.pack(fill='x', padx=20, pady=(0, 6))
        self.atualizar_acoes_contextuais()

        # === Card aluno ===
        card_aluno = tk.Frame(self.root, bg='#181818')
        card_aluno.pack(fill='x', padx=20, pady=4)

        tk.Label(card_aluno, text="ALUNO IDENTIFICADO", font=("Arial", 8, "bold"),
                 fg='#888', bg='#181818').pack(anchor='w', padx=15, pady=(12, 0))
        tk.Label(card_aluno, textvariable=self.var_nome,
                 font=("Arial", 18, "bold"), fg='white',
                 bg='#181818').pack(anchor='w', padx=15)
        tk.Label(card_aluno, textvariable=self.var_exercicio,
                 font=("Arial", 10), fg='#aaa',
                 bg='#181818').pack(anchor='w', padx=15)
        tk.Label(card_aluno, textvariable=self.var_uid,
                 font=("Courier", 8), fg='#666',
                 bg='#181818').pack(anchor='w', padx=15, pady=(0, 8))

        frame_stats = tk.Frame(card_aluno, bg='#181818')
        frame_stats.pack(fill='x', padx=15, pady=(0, 12))

        col1 = tk.Frame(frame_stats, bg='#181818')
        col1.pack(side='left', expand=True, fill='x')
        tk.Label(col1, text="REPS REALIZADAS", font=("Arial", 7),
                 fg='#888', bg='#181818').pack(anchor='w')
        tk.Label(col1, textvariable=self.var_total_reps,
                 font=("Arial", 14, "bold"), fg='#fbbf24',
                 bg='#181818').pack(anchor='w')

        col2 = tk.Frame(frame_stats, bg='#181818')
        col2.pack(side='left', expand=True, fill='x')
        tk.Label(col2, text="SESSOES DE TREINO", font=("Arial", 7),
                 fg='#888', bg='#181818').pack(anchor='w')
        tk.Label(col2, textvariable=self.var_total_treinos,
                 font=("Arial", 14, "bold"), fg='#fbbf24',
                 bg='#181818').pack(anchor='w')

        # === Card de contador ===
        card_count = tk.Frame(self.root, bg='#181818')
        card_count.pack(fill='x', padx=20, pady=4)

        tk.Label(card_count, text="REPETICOES", font=("Arial", 8, "bold"),
                 fg='#888', bg='#181818').pack(anchor='w', padx=15, pady=(12, 0))

        frame_count = tk.Frame(card_count, bg='#181818')
        frame_count.pack(fill='x', padx=15)
        tk.Label(frame_count, textvariable=self.var_reps,
                 font=("Arial", 42, "bold"), fg='#fbbf24',
                 bg='#181818').pack(side='left')
        tk.Label(frame_count, textvariable=self.var_objetivo,
                 font=("Arial", 18), fg='#888',
                 bg='#181818').pack(side='left', anchor='s', pady=(0, 10))

        # Botoes +/- para ajustar a meta de reps
        frame_meta_btns = tk.Frame(frame_count, bg='#181818')
        frame_meta_btns.pack(side='left', anchor='s', padx=(15, 0), pady=(0, 14))

        criar_botao_custom(
            frame_meta_btns, "−", self.bypass_diminuir_objetivo,
            bg='#262626', fg='#fbbf24', hover_bg='#fbbf24', hover_fg='#0a0a0a',
            fonte=("Arial", 12, "bold"), padx=8, pady=2
        ).pack(side='left', padx=(0, 4))

        criar_botao_custom(
            frame_meta_btns, "+", self.bypass_aumentar_objetivo,
            bg='#262626', fg='#fbbf24', hover_bg='#fbbf24', hover_fg='#0a0a0a',
            fonte=("Arial", 12, "bold"), padx=8, pady=2
        ).pack(side='left')

        tk.Label(frame_count, text="meta",
                 font=("Arial", 7), fg='#555',
                 bg='#181818').pack(side='left', anchor='s', padx=(6, 0), pady=(0, 16))

        style = ttk.Style()
        style.theme_use('default')
        style.configure("Amarelo.Horizontal.TProgressbar",
                        troughcolor='#0a0a0a', background='#fbbf24',
                        thickness=14, borderwidth=0,
                        lightcolor='#fbbf24', darkcolor='#fbbf24')
        self.progresso = ttk.Progressbar(
            card_count, length=460, mode='determinate', maximum=100,
            style="Amarelo.Horizontal.TProgressbar"
        )
        self.progresso.pack(padx=15, pady=(8, 8))

        # Linha de metricas em tempo real
        frame_metricas = tk.Frame(card_count, bg='#181818')
        frame_metricas.pack(fill='x', padx=15, pady=(2, 12))

        for label_txt, var, cor in [
            ("TEMPO",     self.var_tempo,     '#fbbf24'),  # amarelo (progresso)
            ("CADENCIA",  self.var_cadencia,  '#f59e0b'),  # ambar
            ("SIMETRIA",  self.var_simetria,  '#10b981'),  # verde (qualidade)
        ]:
            mini = tk.Frame(frame_metricas, bg='#181818')
            mini.pack(side='left', expand=True, fill='x')
            tk.Label(mini, text=label_txt, font=("Arial", 7),
                     fg='#666', bg='#181818').pack(anchor='w')
            tk.Label(mini, textvariable=var,
                     font=("Arial", 11, "bold"), fg=cor,
                     bg='#181818').pack(anchor='w')

        frame_fase = tk.Frame(card_count, bg='#181818')
        frame_fase.pack(fill='x', padx=15, pady=(0, 12))
        tk.Label(frame_fase, text="FASE:", font=("Arial", 8, "bold"),
                 fg='#888', bg='#181818').pack(side='left')
        self.lbl_fase = tk.Label(
            frame_fase, textvariable=self.var_fase,
            font=("Arial", 10, "bold"),
            fg='#ff6666', bg='#181818'
        )
        self.lbl_fase.pack(side='left', padx=8)

        # === Card de descanso (oculto inicialmente) ===
        self.card_descanso = tk.Frame(self.root, bg='#1f1408')
        tk.Label(self.card_descanso, text="DESCANSO RECOMENDADO",
                 font=("Arial", 9, "bold"),
                 fg='#fbbf24', bg='#1f1408').pack(anchor='w', padx=15, pady=(12, 0))
        tk.Label(self.card_descanso, textvariable=self.var_descanso,
                 font=("Arial", 32, "bold"),
                 fg='#fbbf24', bg='#1f1408').pack(padx=15, pady=(2, 4))
        tk.Label(self.card_descanso,
                 text="Aguarde antes de iniciar o proximo treino",
                 font=("Arial", 8),
                 fg='#888', bg='#1f1408').pack(padx=15, pady=(0, 6))
        tk.Label(self.card_descanso,
                 text="┌─ ATALHOS ──────────────────────────────┐",
                 font=("Courier", 7), fg='#666',
                 bg='#1f1408').pack(padx=15)
        tk.Label(self.card_descanso,
                 text="│  [P] na camera ou botao acima = pular  │",
                 font=("Courier", 7), fg='#fbbf24',
                 bg='#1f1408').pack(padx=15)
        tk.Label(self.card_descanso,
                 text="│  [R] para resetar e voltar ao login    │",
                 font=("Courier", 7), fg='#aaa',
                 bg='#1f1408').pack(padx=15)
        tk.Label(self.card_descanso,
                 text="└────────────────────────────────────────┘",
                 font=("Courier", 7), fg='#666',
                 bg='#1f1408').pack(padx=15, pady=(0, 12))

        # === Historico ===
        card_hist = tk.Frame(self.root, bg='#181818')
        card_hist.pack(fill='both', expand=True, padx=20, pady=4)

        tk.Label(card_hist, text="ULTIMOS ACESSOS", font=("Arial", 8, "bold"),
                 fg='#888', bg='#181818').pack(anchor='w', padx=15, pady=(12, 5))

        self.txt_hist = tk.Text(
            card_hist, height=7, font=("Courier", 9),
            bg='#0a0a0a', fg='#aaa',
            state='disabled', relief='flat', padx=10, pady=8
        )
        self.txt_hist.pack(fill='both', expand=True, padx=15, pady=(0, 12))

        # Footer
        footer = tk.Frame(self.root, bg='#0a0a0a')
        footer.pack(fill='x', pady=(5, 12))
        tk.Label(
            footer,
            text="[S] Convidado  •  [+] Add Rep  •  [P] Skip  •  [R] Reset  •  [Q] Sair",
            font=("Arial", 8), fg='#666', bg='#0a0a0a'
        ).pack()

    # ---------- TOOLBAR HANDLERS ----------
    def abrir_cadastro(self):
        abrir_janela_cadastro(self.root, ser_arduino=self.ser,
                              on_cadastro_callback=self.atualizar_historico)

    def abrir_grafico(self):
        abrir_janela_grafico(self.root, limite=10)

    def exportar_csv(self):
        try:
            caminho, total = exportar_historico_csv()
            messagebox.showinfo(
                "Exportacao concluida",
                f"{total} registros exportados.\n\nArquivo:\n{caminho}",
                parent=self.root
            )
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao exportar: {e}", parent=self.root)

    def abrir_settings(self):
        def on_save(novo):
            self.settings = novo
            print(f"[SETTINGS] Atualizado: {novo}")
        abrir_janela_settings(self.root, on_save_callback=on_save)

    # ---------- HISTORICO ----------
    def atualizar_historico(self):
        rows = database.buscar_historico(8)
        self.txt_hist.config(state='normal')
        self.txt_hist.delete('1.0', tk.END)
        if rows:
            self.txt_hist.insert(tk.END, f"{'Data/Hora':<22}{'Aluno':<20}{'Reps':>5}\n")
            self.txt_hist.insert(tk.END, "-" * 50 + "\n")
            for nome, ts, reps in rows:
                self.txt_hist.insert(tk.END, f"{ts:<22}{nome[:18]:<20}{reps:>5}\n")
        else:
            self.txt_hist.insert(tk.END, "  Nenhum acesso registrado ainda.\n")
        self.txt_hist.config(state='disabled')

    # ---------- ESTADO ----------
    def fazer_login(self, perfil, uid_origem="--"):
        self.perfil_ativo = perfil
        self.exercicio_atual = exercicios.obter(perfil['exercicio'])
        self.contador_reps = 0
        self.estagio_exercicio = "abaixo"
        self.tempos_reps = []
        self.assimetrias = []
        self.inicio_treino = time.time()

        # Limpa todos os buffers
        self.buffers = {}

        if perfil.get('id') is not None:
            self.log_id_atual = database.registrar_acesso(perfil['id'], 0)
            self.var_total_reps.set(str(database.total_reps_aluno(perfil['id'])))
            self.var_total_treinos.set(str(database.total_treinos_aluno(perfil['id'])))
        else:
            self.log_id_atual = None
            self.var_total_reps.set("--")
            self.var_total_treinos.set("--")

        self.estado = "TREINO_ATIVO"
        self.var_status.set("TREINO ATIVO")
        self.lbl_status.config(bg='#00aa55', fg='white')
        self.var_nome.set(perfil['nome'])
        self.var_exercicio.set(perfil['exercicio'])
        self.var_uid.set(f"UID: {uid_origem}")
        self.var_reps.set("0")
        self.var_objetivo.set(f"/{perfil['objetivo']}")
        self.var_tempo.set("00:00")
        self.var_cadencia.set("--")
        self.var_simetria.set("--")
        self.progresso['value'] = 0
        self.var_fase.set("ABAIXO")
        self.lbl_fase.config(fg='#ff6666')

        try:
            self.card_descanso.pack_forget()
        except Exception:
            pass

        primeiro_nome = perfil['nome'].split()[0]
        self.falar(f"Bem-vindo, {primeiro_nome}. Iniciando {perfil['exercicio']}.")

        self.atualizar_historico()
        self.atualizar_acoes_contextuais()
        print(f"[LOGIN] {perfil['nome']} - {perfil['exercicio']} - UID: {uid_origem}")

    def reset_estacao(self):
        self.estado = "AGUARDANDO_LOGIN"
        self.var_status.set("AGUARDANDO LOGIN")
        self.lbl_status.config(bg='#222222', fg='#ffaa00')
        self.var_nome.set("--")
        self.var_exercicio.set("--")
        self.var_uid.set("--")
        self.var_reps.set("0")
        self.var_objetivo.set("/0")
        self.var_fase.set("--")
        self.var_total_reps.set("0")
        self.var_total_treinos.set("0")
        self.var_tempo.set("00:00")
        self.var_cadencia.set("--")
        self.var_simetria.set("--")
        self.progresso['value'] = 0
        self.perfil_ativo = None
        self.log_id_atual = None
        self.inicio_treino = None
        self.tempos_reps = []
        self.assimetrias = []
        try:
            self.card_descanso.pack_forget()
        except Exception:
            pass
        self.atualizar_historico()
        self.atualizar_acoes_contextuais()

    def calcular_score_simetria(self):
        if not self.assimetrias:
            return 100.0
        media_assim = float(np.mean(self.assimetrias))
        score = max(0.0, min(100.0, 100.0 - media_assim * 1.5))
        return score

    def atualizar_contador(self, instante_rep):
        self.tempos_reps.append(instante_rep)
        duracao_total = instante_rep - self.inicio_treino
        cadencia = duracao_total / max(self.contador_reps, 1)
        self.var_cadencia.set(f"{cadencia:.1f}s/rep")

        self.var_reps.set(str(self.contador_reps))
        progresso = min(self.contador_reps / max(self.perfil_ativo['objetivo'], 1), 1.0) * 100
        self.progresso['value'] = progresso

        score = self.calcular_score_simetria()
        self.var_simetria.set(f"{score:.0f}/100")

        self.tocar_som("Tink")

        database.atualizar_reps_log(self.log_id_atual, self.contador_reps)
        if self.perfil_ativo and self.perfil_ativo.get('id'):
            self.var_total_reps.set(str(database.total_reps_aluno(self.perfil_ativo['id'])))

        if self.contador_reps >= self.perfil_ativo['objetivo']:
            self.finalizar_treino(duracao_total, cadencia, score)

    def finalizar_treino(self, duracao_total, cadencia, score_simetria):
        limite = self.settings.get('limite_treino_rapido', 35)
        if duracao_total < limite:
            descanso = self.settings.get('descanso_rapido', 90)
            motivo = "ritmo rapido detectado"
        else:
            descanso = self.settings.get('descanso_normal', 60)
            motivo = "ritmo controlado"

        database.finalizar_treino(self.log_id_atual, duracao_total, cadencia, score_simetria)

        self.tocar_som("Glass")
        self.falar(f"Treino concluido. {self.contador_reps} repeticoes. Descanse {descanso} segundos.")

        self.estado = "RESUMO"
        self.var_status.set(
            f"TREINO CONCLUIDO  •  {formatar_tempo(duracao_total)}  •  {score_simetria:.0f}/100"
        )
        self.lbl_status.config(bg='#0066cc', fg='white')

        print(f"[TREINO] Duracao={duracao_total:.1f}s  Cadencia={cadencia:.1f}s/rep  "
              f"Simetria={score_simetria:.0f}  Descanso={descanso}s ({motivo})")

        self.atualizar_acoes_contextuais()
        self.root.after(4000, lambda: self.iniciar_descanso(descanso))

    def iniciar_descanso(self, segundos):
        self.estado = "DESCANSO"
        self.tempo_descanso_restante = segundos
        self.var_status.set(f"DESCANSE  •  {segundos}s recomendados")
        self.lbl_status.config(bg='#5a3a8e', fg='white')

        self.card_descanso.pack(fill='x', padx=20, pady=4,
                                before=self.txt_hist.master)
        self.var_descanso.set(formatar_tempo(segundos))
        self.atualizar_historico()
        self.tick_descanso()

    def tick_descanso(self):
        if self.estado != "DESCANSO":
            return
        self.var_descanso.set(formatar_tempo(self.tempo_descanso_restante))
        self.var_status.set(f"DESCANSE  •  {self.tempo_descanso_restante}s restantes")

        if self.tempo_descanso_restante <= 0:
            self.tocar_som("Hero")
            self.falar("Descanso concluido. Pode iniciar novo treino.")
            self.reset_estacao()
            return

        self.tempo_descanso_restante -= 1
        self.root.after(1000, self.tick_descanso)

    # ---------- CRONOMETRO ----------
    def tick_relogio(self):
        if not self.running:
            return
        if self.estado == "TREINO_ATIVO" and self.inicio_treino:
            self.var_tempo.set(formatar_tempo(time.time() - self.inicio_treino))
        self.root.after(500, self.tick_relogio)

    # ---------- PROCESSAMENTO DA POSE ----------
    def _suaviza(self, chave, valor):
        if chave not in self.buffers:
            self.buffers[chave] = []
        return suavizar_ponto(self.buffers[chave], valor)

    def processar_pose(self, frame, w, h):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        resultado = detector.detect_for_video(mp_image, int(time.time() * 1000))

        if not resultado.pose_landmarks:
            return frame

        marcos = resultado.pose_landmarks[0]
        Ex = self.exercicio_atual

        # Extrai pontos crus
        pontos_raw = Ex.extrair_pontos(marcos, w, h)

        # Suaviza cada ponto
        pontos = {k: self._suaviza(k, v) for k, v in pontos_raw.items()}

        # Calcula metrica
        metrica, val_esq, val_dir, ref = Ex.calcular_metrica(pontos)
        metrica = self._suaviza('metrica', metrica)

        # Suaviza tambem ref (se tiver linha_y por exemplo)
        if 'linha_y' in ref:
            ref['linha_y'] = int(self._suaviza('linha_y', ref['linha_y']))

        # Desenha esqueleto
        Ex.desenhar(frame, pontos, ref)

        # Logica de contagem
        margem_a = self.settings.get('margem_acima', 20)
        margem_b = self.settings.get('margem_abaixo', 20)

        if Ex.fase_acima(metrica, margem_a) and self.estagio_exercicio == "abaixo":
            self.estagio_exercicio = "acima"
            self.var_fase.set("ACIMA")
            self.lbl_fase.config(fg='#00ff88')
            self.ultimo_pico_esq = val_esq
            self.ultimo_pico_dir = val_dir

        if self.estagio_exercicio == "acima":
            # Acompanha o pico (valor mais "extremo")
            if val_esq < self.ultimo_pico_esq:
                self.ultimo_pico_esq = val_esq
            if val_dir < self.ultimo_pico_dir:
                self.ultimo_pico_dir = val_dir

        if Ex.fase_abaixo(metrica, margem_b) and self.estagio_exercicio == "acima":
            self.estagio_exercicio = "abaixo"
            self.var_fase.set("ABAIXO")
            self.lbl_fase.config(fg='#ff6666')
            self.contador_reps += 1
            assim = abs(self.ultimo_pico_esq - self.ultimo_pico_dir)
            self.assimetrias.append(assim)
            self.atualizar_contador(time.time())

        return frame

    # ---------- LOOP PRINCIPAL ----------
    def frame_loop(self):
        if not self.running:
            return

        ret, frame = self.cap.read()
        if not ret:
            self.root.after(30, self.frame_loop)
            return

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape

        # === LOGIN VIA RFID ===
        if self.estado == "AGUARDANDO_LOGIN" and self.arduino_conectado and self.ser.in_waiting > 0:
            try:
                raw = self.ser.readline().decode('utf-8', errors='ignore').strip()
            except:
                raw = ""

            if raw:
                if "UID:" in raw:
                    raw = raw.split("UID:")[-1].strip()
                ids = [raw, raw.replace(":", " "), raw.replace(" ", ":")]
                for uid in ids:
                    perfil = database.buscar_aluno_por_uid(uid)
                    if perfil:
                        self.fazer_login(perfil, uid_origem=uid)
                        break
                else:
                    if len(raw) > 5:
                        print(f"[RFID] UID '{raw}' nao cadastrado")

        # === PROCESSAMENTO ===
        if self.estado == "TREINO_ATIVO":
            frame = self.processar_pose(frame, w, h)
            cor_fase = (0, 255, 100) if self.estagio_exercicio == "acima" else (100, 100, 255)
            cv2.circle(frame, (w - 35, 35), 14, cor_fase, -1)
            cv2.circle(frame, (w - 35, 35), 16, (255, 255, 255), 1)
            if self.inicio_treino:
                tempo_str = formatar_tempo(time.time() - self.inicio_treino)
                cv2.putText(frame, tempo_str, (w - 100, 75),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (36, 191, 251), 2)
        elif self.estado == "DESCANSO":
            overlay = frame.copy()
            cv2.rectangle(overlay, (0, 0), (w, h), (15, 25, 50), -1)
            cv2.addWeighted(overlay, 0.45, frame, 0.55, 0, frame)
            txt = f"DESCANSO {self.tempo_descanso_restante}s"
            tam = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, 1.4, 3)[0]
            cv2.putText(frame, txt, ((w - tam[0]) // 2, h // 2),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.4, (36, 191, 251), 3)
        elif self.estado == "RESUMO":
            overlay = frame.copy()
            cv2.rectangle(overlay, (0, 0), (w, h), (40, 30, 20), -1)
            cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)
            cv2.putText(frame, "TREINO CONCLUIDO", (w // 2 - 200, h // 2 - 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 150), 3)
            cv2.putText(frame, "Veja o resumo no painel", (w // 2 - 130, h // 2 + 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        else:
            # AGUARDANDO_LOGIN: titulo no topo
            overlay = frame.copy()
            cv2.rectangle(overlay, (0, 0), (w, 70), (10, 10, 10), -1)
            cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)
            cv2.putText(frame, "SMART GYM", (15, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (36, 191, 251), 2)
            cv2.putText(frame, "Aproxime o cartao RFID ou aperte [S] para entrar como convidado",
                        (15, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (220, 220, 220), 1)

        # Atalhos sempre visiveis no rodape
        self.desenhar_atalhos_camera(frame, w, h)

        cv2.imshow('Smart Gym - Camera', frame)
        tecla = cv2.waitKey(1) & 0xFF

        if tecla == ord('q'):
            self.on_close()
            return
        if tecla == ord('s') and self.estado == "AGUARDANDO_LOGIN":
            self.bypass_login_convidado()
        if tecla == ord('r') and self.estado in ("TREINO_ATIVO", "DESCANSO", "RESUMO"):
            self.reset_estacao()
        # Atalhos de bypass
        if tecla == ord('+') or tecla == ord('='):
            self.bypass_add_rep()
        if tecla == ord('p'):
            if self.estado == "TREINO_ATIVO":
                self.bypass_concluir()
            elif self.estado == "DESCANSO":
                self.bypass_pular_descanso()

        self.root.after(15, self.frame_loop)

    def on_close(self):
        print("Encerrando aplicacao...")
        self.running = False
        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()
        if self.ser:
            try:
                self.ser.close()
            except:
                pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = SmartGymApp(root)
    root.mainloop()
