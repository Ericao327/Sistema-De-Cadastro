import hashlib
import hmac
import secrets

ITERACOES = 600_000

def _derivar(senha, sal, iteracoes):
    return hashlib.pbkdf2_hmac("sha256", senha.encode(), sal, iteracoes)

def gerar_hash(senha):
    sal = secrets.token_bytes(16)
    return f"{ITERACOES}${sal.hex()}${_derivar(senha, sal, ITERACOES).hex()}"

def verificar_senha(senha, senha_hash):
    iteracoes, sal, esperado = senha_hash.split("$")
    calculado = _derivar(senha, bytes.fromhex(sal), int(iteracoes))
    return hmac.compare_digest(calculado, bytes.fromhex(esperado))
