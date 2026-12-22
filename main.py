import re
import sys
from getpass import getpass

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


