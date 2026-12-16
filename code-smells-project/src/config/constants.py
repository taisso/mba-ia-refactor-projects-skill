"""Constantes de domínio (valores idênticos aos do código legado)."""

API_VERSION = "1.0.0"

CATEGORIAS_VALIDAS = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
CATEGORIA_PADRAO = "geral"
NOME_PRODUTO_MIN = 2
NOME_PRODUTO_MAX = 200

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_CANCELADO = "cancelado"
PEDIDO_STATUS = ["pendente", "aprovado", "enviado", "entregue", "cancelado"]

TIPO_ADMIN = "admin"
TIPO_CLIENTE = "cliente"

# Faixas de desconto do relatório: (faturamento acima de, taxa), da maior para a menor.
FAIXAS_DESCONTO = [(10000, 0.10), (5000, 0.05), (1000, 0.02)]
