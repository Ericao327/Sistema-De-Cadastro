from seguranca import gerar_hash, verificar_senha

def test_senha_correta():
    assert verificar_senha("abc12345", gerar_hash("abc12345"))

def test_senha_errada():
    assert not verificar_senha("errada", gerar_hash("abc12345"))

def test_hashes_diferentes_para_mesma_senha():
    assert gerar_hash("abc12345") != gerar_hash("abc12345")