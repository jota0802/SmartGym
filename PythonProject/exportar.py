"""
Modulo de exportacao de dados (CSV).
"""

import csv
import os
from datetime import datetime

import database


def exportar_historico_csv(pasta_destino=None):
    """
    Exporta todo o historico de treinos em CSV.
    Retorna o caminho do arquivo gerado.
    """
    if pasta_destino is None:
        pasta_destino = os.path.dirname(os.path.abspath(__file__))

    nome_arquivo = f"smart_gym_historico_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    caminho = os.path.join(pasta_destino, nome_arquivo)

    conn = database.conectar()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT
            COALESCE(a.nome, 'Convidado')         AS aluno,
            COALESCE(a.exercicio, '-')            AS exercicio,
            l.timestamp                           AS data_hora,
            l.reps_realizadas                     AS reps,
            ROUND(l.duracao_segundos, 1)          AS duracao_s,
            ROUND(l.tempo_medio_rep, 2)           AS cadencia_s_rep,
            ROUND(l.score_simetria, 0)            AS score_simetria
        FROM acessos_log l
        LEFT JOIN alunos a ON a.id = l.aluno_id
        ORDER BY l.id DESC
    ''')
    rows = cursor.fetchall()
    conn.close()

    with open(caminho, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f, delimiter=';')
        writer.writerow([
            'Aluno', 'Exercicio', 'Data/Hora', 'Reps Realizadas',
            'Duracao (s)', 'Cadencia (s/rep)', 'Score Simetria'
        ])
        writer.writerows(rows)

    return caminho, len(rows)


if __name__ == "__main__":
    caminho, total = exportar_historico_csv()
    print(f"[OK] {total} registros exportados para:")
    print(f"     {caminho}")
