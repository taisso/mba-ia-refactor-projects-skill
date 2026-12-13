"""Validação de entrada centralizada (mensagens e ordem das checagens do contrato original)."""
from src.config.constants import CATEGORIA_PADRAO, CATEGORIAS_VALIDAS, NOME_PRODUTO_MAX, NOME_PRODUTO_MIN
from src.errors import ValidationError


def _is_int(valor) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool)


def _is_number(valor) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def exigir_objeto(dados, mensagem: str = "Dados inválidos") -> dict:
    if not dados or not isinstance(dados, dict):
        raise ValidationError(mensagem)
    return dados


def validar_produto(dados) -> dict:
    dados = exigir_objeto(dados)
    for campo, mensagem in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"),
                            ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise ValidationError(mensagem)

    nome = dados["nome"]
    descricao = dados.get("descricao", "")
    preco = dados["preco"]
    estoque = dados["estoque"]
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not isinstance(nome, str):
        raise ValidationError("Nome deve ser texto")
    if not isinstance(descricao, str):
        raise ValidationError("Descrição deve ser texto")
    if not _is_number(preco):
        raise ValidationError("Preço deve ser numérico")
    if not _is_int(estoque):
        raise ValidationError("Estoque deve ser um número inteiro")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(nome) < NOME_PRODUTO_MIN:
        raise ValidationError("Nome muito curto")
    if len(nome) > NOME_PRODUTO_MAX:
        raise ValidationError("Nome muito longo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError("Categoria inválida. Válidas: " + str(CATEGORIAS_VALIDAS))

    return {"nome": nome, "descricao": descricao, "preco": preco, "estoque": estoque, "categoria": categoria}


def validar_pedido(dados) -> tuple[int, list[dict]]:
    dados = exigir_objeto(dados)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])

    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not _is_int(usuario_id):
        raise ValidationError("Usuario ID inválido")
    if not isinstance(itens, list):
        raise ValidationError("Itens do pedido inválidos")

    normalizados = []
    for item in itens:
        if (not isinstance(item, dict) or not _is_int(item.get("produto_id"))
                or not _is_int(item.get("quantidade")) or item["quantidade"] <= 0):
            raise ValidationError("Item inválido: produto_id e quantidade (inteiro positivo) são obrigatórios")
        normalizados.append({"produto_id": item["produto_id"], "quantidade": item["quantidade"]})
    return usuario_id, normalizados


def parse_float_opcional(valor, nome_parametro: str):
    if not valor:
        return None
    try:
        return float(valor)
    except (TypeError, ValueError):
        raise ValidationError(f"Parâmetro {nome_parametro} inválido") from None
