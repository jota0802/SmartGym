"""
Script de seed: cria o banco e cadastra os alunos iniciais.
Execute uma vez antes de rodar o cp2_main.py.
"""

import database

ALUNOS_INICIAIS = [
    ("F9:39:53:73", "Lucca Borges",       "Desenvolvimento Ombro", 6),
    ("4A B9 3B 1B", "Lucca Borges",       "Desenvolvimento Ombro", 6),
    ("B3 22 A1 0C", "Ruan Melo",          "Desenvolvimento Ombro", 8),
    ("BD:84:7A:59", "Rodrigo Jimenez",    "Desenvolvimento Ombro", 10),
    ("D6:EE:4C:1F", "Joao Victor Franco", "Desenvolvimento Ombro", 12),
]


def main():
    print("=" * 60)
    print("Smart Gym - Cadastro Inicial de Alunos")
    print("=" * 60)

    database.init_db()
    print("\n[OK] Banco de dados inicializado em smart_gym.db")

    print("\n[+] Cadastrando alunos...")
    for uid, nome, exercicio, objetivo in ALUNOS_INICIAIS:
        if database.cadastrar_aluno(uid, nome, exercicio, objetivo):
            print(f"    + {nome:<25} UID: {uid}")
        else:
            print(f"    = {nome:<25} UID: {uid}  (ja cadastrado)")

    print("\n[*] Alunos no banco:")
    print("-" * 60)
    for aid, uid, nome, exercicio, objetivo in database.listar_alunos():
        print(f"  ID {aid:>3}  |  {uid:<14}  |  {nome:<25}  |  {objetivo} reps")
    print("-" * 60)
    print("\nPronto. Agora rode: python3 cp2_main.py\n")


if __name__ == "__main__":
    main()
