import re
import sys
from getpass import getpass
from datetime import datetime, timezone

import psycopg

import banco
from seguranca import gerar_hash, verificar_senha

def ler_senha(mensagem):
    if sys.stdin.isatty():
        return getpass(mensagem)
    return input(mensagem)

def email_valido(email):
    return len(email) <= 150 and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)

def validar(nome, email):
    if not 2 <= len(nome) <= 100:
        print("O nome deve ter entre 2 e 100 caracteres.")
        return False
    if not email_valido(email):
        print("E-mail inválido.")
        return False
    return True

def pedir_nova_senha():
    senha = ler_senha("Senha (mínimo 8 caracteres): ")
    if len(senha) < 8:
        print("Senha muito curta.")
        return None
    if senha != ler_senha("Confirme a senha: "):
        print("As senhas não conferem.")
        return None
    return senha

def cadastrar():
    print("\n--- Cadastro ---")
    nome = input("Nome: ").strip()
    email = input("Email: ").strip().lower()
    if not validar(nome, email):
        return
    senha = pedir_nova_senha()
    if senha is None:
        return
    try:
        banco.inserir_usuario(nome, email, gerar_hash(senha))
        print("Cadastro realizado com sucesso!")
    except psycopg.errors.UniqueViolation:
        print("Já existe um cadastro com esse e-mail.")

def login():
    print("\n--- Login ---")
    email = input("E-mail: ").strip().lower()
    senha = ler_senha("Senha: ")
    usuario = banco.buscar_por_email(email)

    if usuario is None:
        print("E-mail ou senha incorretos.")
        return None

    bloqueado_ate = usuario["bloqueado_ate"]
    if bloqueado_ate:
        agora = datetime.now(timezone.utc)
        if bloqueado_ate > agora:
            minutos = int((bloqueado_ate - agora).total_seconds() // 60) + 1
            print(f"Conta bloqueada por excesso de tentativas. Tente novamente em {minutos} minuto(s).")
            return None
        banco.resetar_tentativas(usuario["id"])  # o bloqueio expirou

    if verificar_senha(senha, usuario["senha_hash"]):
        banco.resetar_tentativas(usuario["id"])
        print(f"Bem-vindo(a), {usuario['nome']}!")
        return usuario

    resultado = banco.registrar_falha_login(usuario["id"])
    if resultado["bloqueado_ate"] and resultado["tentativas_falhas"] >= banco.MAX_TENTATIVAS:
        print(f"Senha incorreta. Conta bloqueada por {banco.MINUTOS_BLOQUEIO} minutos.")
    else:
        restantes = banco.MAX_TENTATIVAS - resultado["tentativas_falhas"]
        print(f"E-mail ou senha incorretos. Restam {restantes} tentativa(s).")
    return None


def editar(usuario):
    print("\n--- Editar cadastro (Enter mantém o valor atual) ---")
    nome = input(f"Nome [{usuario['nome']}]: ").strip() or usuario["nome"]
    email = input(f"E-mail [{usuario['email']}]: ").strip().lower() or usuario["email"]
    if not validar(nome, email):
        return usuario

    senha_hash = usuario["senha_hash"]
    if input("Alterar a senha? (s/n): ").strip().lower() == "s":
        senha = pedir_nova_senha()
        if senha is None:
            return usuario
        senha_hash = gerar_hash(senha)

    try:
        banco.atualizar_usuario(usuario["id"], nome, email, senha_hash)
    except psycopg.errors.UniqueViolation:
        print("Esse e-mail já está em uso.")
        return usuario
    print("Cadastro atualizado!")
    return banco.buscar_por_email(email)


def excluir(usuario):
    print("\n--- Excluir cadastro ---")
    if not verificar_senha(ler_senha("Digite sua senha: "), usuario["senha_hash"]):
        print("Senha incorreta.")
        return usuario
    if input("Tem certeza? (s/n): ").strip().lower() != "s":
        print("Exclusão cancelada.")
        return usuario
    banco.excluir_usuario(usuario["id"])
    print("Cadastro excluído.")
    return None


def menu():
    usuario = None
    while True:
        if usuario is None:
            print("\n=== MENU ===\n1 - Cadastrar\n2 - Login\n0 - Sair")
        else:
            print(f"\n=== {usuario['nome']} ===\n1 - Editar cadastro"
                  "\n2 - Excluir cadastro\n3 - Logout\n0 - Sair")
        opcao = input("Opção: ").strip()

        if opcao == "0":
            print("Até logo!")
            break
        if usuario is None and opcao == "1":
            cadastrar()
        elif usuario is None and opcao == "2":
            usuario = login()
        elif usuario and opcao == "1":
            usuario = editar(usuario)
        elif usuario and opcao == "2":
            usuario = excluir(usuario)
        elif usuario and opcao == "3":
            usuario = None
        else:
            print("Opção inválida.")


if __name__ == "__main__":
    try:
        banco.inicializar()
        menu()
    except psycopg.OperationalError as erro:
        print(f"Erro de conexão com o PostgreSQL. Confira o config.py.\n{erro}")
        sys.exit(1)
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma encerrado.")

