"""
Modulo de acesso ao banco de dados SQLite da Smart Gym.
Tabelas:
  - alunos: cadastro dos atletas (UID RFID, nome, exercicio, objetivo)
  - acessos_log: historico de logins e reps realizadas
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'smart_gym.db')


def conectar():
    return sqlite3.connect(DB_PATH)


def _adicionar_coluna_se_nao_existe(cursor, tabela, coluna, tipo_e_default):
    """Adiciona coluna a uma tabela se ainda nao existir (migracao segura)."""
    cursor.execute(f"PRAGMA table_info({tabela})")
    colunas = [row[1] for row in cursor.fetchall()]
    if coluna not in colunas:
        cursor.execute(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {tipo_e_default}")


def init_db():
    """Cria as tabelas se nao existirem."""
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alunos (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            uid_rfid      TEXT UNIQUE NOT NULL,
            nome          TEXT NOT NULL,
            exercicio     TEXT NOT NULL,
            objetivo_reps INTEGER NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS acessos_log (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            aluno_id        INTEGER,
            timestamp       TEXT NOT NULL,
            reps_realizadas INTEGER DEFAULT 0,
            FOREIGN KEY (aluno_id) REFERENCES alunos(id)
        )
    ''')
    # Migracao: novas colunas para metricas do treino (CP2 enhanced)
    _adicionar_coluna_se_nao_existe(cursor, 'acessos_log', 'duracao_segundos', 'REAL DEFAULT 0')
    _adicionar_coluna_se_nao_existe(cursor, 'acessos_log', 'tempo_medio_rep', 'REAL DEFAULT 0')
    _adicionar_coluna_se_nao_existe(cursor, 'acessos_log', 'score_simetria', 'REAL DEFAULT 100')
    conn.commit()
    conn.close()


def cadastrar_aluno(uid, nome, exercicio, objetivo):
    """Insere um aluno. Retorna True se inserido, False se ja existe."""
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO alunos (uid_rfid, nome, exercicio, objetivo_reps) VALUES (?, ?, ?, ?)",
            (uid, nome, exercicio, objetivo)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def buscar_aluno_por_uid(uid):
    """Retorna dict com dados do aluno ou None se nao cadastrado."""
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, nome, exercicio, objetivo_reps FROM alunos WHERE uid_rfid = ?",
        (uid,)
    )
    row = cursor.fetchone()
    conn.close()
    if row:
        return {'id': row[0], 'nome': row[1], 'exercicio': row[2], 'objetivo': row[3]}
    return None


def listar_alunos():
    """Retorna todos os alunos cadastrados."""
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, uid_rfid, nome, exercicio, objetivo_reps FROM alunos ORDER BY nome"
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def registrar_acesso(aluno_id, reps_realizadas=0):
    """Cria um log de acesso e retorna o ID do registro."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO acessos_log (aluno_id, timestamp, reps_realizadas) VALUES (?, ?, ?)",
        (aluno_id, timestamp, reps_realizadas)
    )
    log_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return log_id


def atualizar_reps_log(log_id, reps):
    """Atualiza o numero de reps de um log existente."""
    if log_id is None:
        return
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE acessos_log SET reps_realizadas = ? WHERE id = ?",
        (reps, log_id)
    )
    conn.commit()
    conn.close()


def finalizar_treino(log_id, duracao, tempo_medio_rep, score_simetria):
    """Salva as metricas finais do treino quando concluido."""
    if log_id is None:
        return
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE acessos_log
        SET duracao_segundos = ?, tempo_medio_rep = ?, score_simetria = ?
        WHERE id = ?
    ''', (duracao, tempo_medio_rep, score_simetria, log_id))
    conn.commit()
    conn.close()


def buscar_historico(limite=10):
    """Retorna os ultimos N acessos com nome do aluno."""
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.nome, l.timestamp, l.reps_realizadas
        FROM acessos_log l
        JOIN alunos a ON l.aluno_id = a.id
        ORDER BY l.id DESC
        LIMIT ?
    ''', (limite,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def total_reps_aluno(aluno_id):
    """Retorna o total acumulado de reps realizadas por um aluno em todos os treinos."""
    if aluno_id is None:
        return 0
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COALESCE(SUM(reps_realizadas), 0) FROM acessos_log WHERE aluno_id = ?",
        (aluno_id,)
    )
    total = cursor.fetchone()[0]
    conn.close()
    return total


def total_treinos_aluno(aluno_id):
    """Retorna o total de sessoes de treino de um aluno."""
    if aluno_id is None:
        return 0
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM acessos_log WHERE aluno_id = ?",
        (aluno_id,)
    )
    total = cursor.fetchone()[0]
    conn.close()
    return total
