"""
Modulo de visualizacao do historico de treinos.
Mostra um grafico de barras com as ultimas N sessoes (reps + score simetria).
Roda em uma janela Toplevel separada (modal nao-bloqueante).
"""

import tkinter as tk
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import database
from ui_helpers import criar_botao_custom


def abrir_janela_grafico(parent, limite=10):
    """Abre uma janela Toplevel com grafico das ultimas sessoes."""
    win = tk.Toplevel(parent)
    win.title("Smart Gym - Historico de Treinos")
    win.geometry("760x520")
    win.configure(bg='#0a0a0a')

    # Header
    tk.Label(win, text="HISTORICO DE TREINOS",
             font=("Arial", 14, "bold"),
             fg='#00c8ff', bg='#0a0a0a').pack(pady=(15, 5))
    tk.Label(win, text=f"Ultimas {limite} sessoes registradas",
             font=("Arial", 9), fg='#888', bg='#0a0a0a').pack(pady=(0, 10))

    # Busca dados do banco
    conn = database.conectar()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT COALESCE(a.nome, 'Convidado'), l.timestamp,
               l.reps_realizadas, l.duracao_segundos, l.score_simetria
        FROM acessos_log l
        LEFT JOIN alunos a ON a.id = l.aluno_id
        ORDER BY l.id DESC
        LIMIT ?
    ''', (limite,))
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        tk.Label(win, text="Nenhum treino registrado ainda.",
                 font=("Arial", 11), fg='#888', bg='#0a0a0a').pack(pady=80)
        criar_botao_custom(
            win, "Fechar", win.destroy,
            bg='#475569', fg='white', hover_bg='#64748b',
            fonte=("Arial", 9, "bold"), padx=20, pady=8
        ).pack(pady=20)
        return

    # Inverte para mostrar do mais antigo ao mais recente
    rows = list(reversed(rows))
    nomes = [r[0][:10] for r in rows]
    timestamps = [r[1].split()[1][:5] for r in rows]
    labels = [f"{n}\n{t}" for n, t in zip(nomes, timestamps)]
    reps = [r[2] for r in rows]
    duracoes = [r[3] or 0 for r in rows]
    scores = [r[4] or 0 for r in rows]

    # Cria figura matplotlib
    fig = Figure(figsize=(7.5, 3.7), dpi=90, facecolor='#0a0a0a')
    fig.subplots_adjust(left=0.08, right=0.92, top=0.92, bottom=0.18, hspace=0.35)

    # === Subplot 1: Reps por sessao ===
    ax1 = fig.add_subplot(211)
    ax1.set_facecolor('#181818')
    bars = ax1.bar(range(len(reps)), reps, color='#fbbf24', alpha=0.9, edgecolor='#fcd34d', linewidth=1)
    ax1.set_title('Repeticoes por Sessao', color='white', fontsize=10, pad=5)
    ax1.set_ylabel('Reps', color='#aaa', fontsize=8)
    ax1.tick_params(axis='y', colors='#aaa', labelsize=7)
    ax1.set_xticks(range(len(reps)))
    ax1.set_xticklabels([])
    ax1.spines['top'].set_visible(False)
    ax1.spines['right'].set_visible(False)
    ax1.spines['bottom'].set_color('#444')
    ax1.spines['left'].set_color('#444')
    ax1.grid(axis='y', alpha=0.15, color='white')
    for bar, val in zip(bars, reps):
        ax1.text(bar.get_x() + bar.get_width() / 2, val + 0.3, str(val),
                 ha='center', va='bottom', color='white', fontsize=8, fontweight='bold')

    # === Subplot 2: Score de simetria ===
    ax2 = fig.add_subplot(212)
    ax2.set_facecolor('#181818')
    ax2.plot(range(len(scores)), scores, color='#00ff88', linewidth=2, marker='o',
             markersize=6, markerfacecolor='#00ff88', markeredgecolor='white')
    ax2.fill_between(range(len(scores)), scores, alpha=0.2, color='#00ff88')
    ax2.set_title('Score de Simetria (qualidade da postura)', color='white', fontsize=10, pad=5)
    ax2.set_ylabel('Score', color='#aaa', fontsize=8)
    ax2.set_ylim(0, 105)
    ax2.tick_params(axis='y', colors='#aaa', labelsize=7)
    ax2.set_xticks(range(len(scores)))
    ax2.set_xticklabels(labels, rotation=0, color='#aaa', fontsize=7)
    ax2.spines['top'].set_visible(False)
    ax2.spines['right'].set_visible(False)
    ax2.spines['bottom'].set_color('#444')
    ax2.spines['left'].set_color('#444')
    ax2.grid(axis='y', alpha=0.15, color='white')
    ax2.axhline(y=80, color='#ffaa00', linestyle='--', linewidth=1, alpha=0.5)

    # Embedda no Tkinter
    canvas = FigureCanvasTkAgg(fig, master=win)
    canvas.draw()
    canvas.get_tk_widget().pack(fill='both', expand=True, padx=15, pady=10)

    # Tabela resumo
    frame_resumo = tk.Frame(win, bg='#0a0a0a')
    frame_resumo.pack(fill='x', padx=15, pady=(0, 10))

    total_reps = sum(reps)
    media_score = sum(scores) / len(scores) if scores else 0
    media_dur = sum(duracoes) / len(duracoes) if duracoes else 0

    for label_txt, valor, cor in [
        ("Total de reps", str(total_reps), '#fbbf24'),
        ("Score medio", f"{media_score:.0f}/100", '#10b981'),
        ("Duracao media", f"{media_dur:.1f}s", '#f59e0b'),
    ]:
        col = tk.Frame(frame_resumo, bg='#181818', padx=15, pady=8)
        col.pack(side='left', expand=True, fill='x', padx=4)
        tk.Label(col, text=label_txt, font=("Arial", 7),
                 fg='#888', bg='#181818').pack(anchor='w')
        tk.Label(col, text=valor, font=("Arial", 13, "bold"),
                 fg=cor, bg='#181818').pack(anchor='w')

    # Botao fechar
    criar_botao_custom(
        win, "Fechar", win.destroy,
        bg='#475569', fg='white', hover_bg='#64748b',
        fonte=("Arial", 9, "bold"), padx=22, pady=8
    ).pack(pady=(0, 15))


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Teste Grafico")
    root.geometry("300x100")
    tk.Button(root, text="Abrir grafico",
              command=lambda: abrir_janela_grafico(root)).pack(pady=30)
    root.mainloop()
