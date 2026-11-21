from ninja import NinjaAPI, Schema
from typing import List, Optional
from decimal import Decimal
from django.utils import timezone
from django.db import transaction, models
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User
from collections import defaultdict

from apps.empresas.models import Empresa, PerfilUsuario
from apps.inventario.models import Categoria, Produto, MovimentoStock
from apps.vendas.models import SessaoCaixa, Venda, ItemVenda, SangriaCaixa
from apps.notificacoes.whatsapp import notificar_fecho_cego, notificar_venda_cancelada, notificar_sangria

api = NinjaAPI(
    title="KumbuControl API",
    version="1.0.0",
    description="Sistema de Controlo de Caixa, Anti-Roubo e Gestão de Stock para Angola"
)

# -------------------------------------------------------------
# SCHEMAS
# -------------------------------------------------------------

class CategoriaSchema(Schema):
    id: int
    nome: str
    total_produtos: int = 0

class CriarCategoriaSchema(Schema):
    nome: str

class ProdutoSchema(Schema):
    id: int
    nome: str
    preco_venda: float
    preco_custo: float
    stock_atual: int
    stock_minimo: int
    codigo_barras: Optional[str] = None
    categoria_id: Optional[int] = None
    categoria_nome: Optional[str] = None

class CriarProdutoSchema(Schema):
    nome: str
    preco_venda: float
    preco_custo: Optional[float] = 0.0
    stock_atual: int
    stock_minimo: Optional[int] = 5
    codigo_barras: Optional[str] = None
    categoria_id: Optional[int] = None

class AjustarStockSchema(Schema):
    quantidade: int
    tipo: str  # ENTRADA ou AJUSTE
    motivo: Optional[str] = "Abastecimento de Stock"

class AberturaCaixaSchema(Schema):
    saldo_inicial: float = 0.0

class FechoCegoSchema(Schema):
    dinheiro_declarado: float
    tpa_declarado: float
    observacoes: Optional[str] = None

class RegistrarSangriaSchema(Schema):
    valor: float
    motivo: str

class ItemVendaIn(Schema):
    produto_id: int
    quantidade: int

class ItemVendaOut(Schema):
    id: int
    produto_id: int
    nome_produto: str
    quantidade: int
    preco_unitario: float
    subtotal: float

class CriarVendaSchema(Schema):
    forma_pagamento: str  # DINHEIRO, TPA, EXPRESS, TRANSFERENCIA
    itens: List[ItemVendaIn]
    cliente_nome: Optional[str] = None
    cliente_telefone: Optional[str] = None

class CancelarVendaSchema(Schema):
    motivo: str

class VendaOut(Schema):
    id: int
    sessao_id: int
    operador: str
    total: float
    forma_pagamento: str
    status: str
    motivo_cancelamento: Optional[str] = None
    cliente_nome: Optional[str] = None
    cliente_telefone: Optional[str] = None
    data_hora: str
    itens: List[ItemVendaOut]

class SangriaOut(Schema):
    id: int
    sessao_id: int
    operador: str
    valor: float
    motivo: str
    data_hora: str

# -------------------------------------------------------------
# AUXILIAR: Obter ou criar Loja padrão para testes do MVP
# -------------------------------------------------------------
def get_current_empresa_and_user():
    empresa, _ = Empresa.objects.get_or_create(
        id=1,
        defaults={
            "nome": "Loja Principal (KumbuControl Demo)",
            "telefone_dono": "+244923000000",
            "endereco": "Talatona / Luanda"
        }
    )
    user, _ = User.objects.get_or_create(
        username="operador1",
        defaults={"first_name": "António", "last_name": "Caixa"}
    )
    PerfilUsuario.objects.get_or_create(
        user=user,
        defaults={"empresa": empresa, "cargo": "OPERADOR"}
    )
    return empresa, user

def serializar_venda(v: Venda) -> dict:
    return {
        "id": v.id,
        "sessao_id": v.sessao_caixa_id,
        "operador": v.operador.username,
        "total": float(v.total),
        "forma_pagamento": v.forma_pagamento,
        "status": v.status,
        "motivo_cancelamento": v.motivo_cancelamento,
        "cliente_nome": v.cliente_nome,
        "cliente_telefone": v.cliente_telefone,
        "data_hora": v.data_hora.strftime("%d/%m/%Y %H:%M:%S"),
        "itens": [
            {
                "id": it.id,
                "produto_id": it.produto_id,
                "nome_produto": it.nome_produto,
                "quantidade": it.quantidade,
                "preco_unitario": float(it.preco_unitario),
                "subtotal": float(it.subtotal)
            }
            for it in v.itens.all()
        ]
    }

# -------------------------------------------------------------
# ROTAS: CATEGORIAS & PRODUTOS
# -------------------------------------------------------------

@api.get("/categorias", response=List[CategoriaSchema], tags=["Categorias"])
def listar_categorias(request):
    empresa, _ = get_current_empresa_and_user()
    categorias = Categoria.objects.filter(empresa=empresa).order_by("nome")
    return [
        {
            "id": c.id,
            "nome": c.nome,
            "total_produtos": c.produtos.filter(ativo=True).count()
        }
        for c in categorias
    ]

@api.post("/categorias", tags=["Categorias"])
def criar_categoria(request, data: CriarCategoriaSchema):
    empresa, _ = get_current_empresa_and_user()
    nome_limpo = data.nome.strip()
    if not nome_limpo:
        return {"erro": "O nome da categoria não pode estar em branco."}

    categoria, created = Categoria.objects.get_or_create(
        empresa=empresa,
        nome=nome_limpo
    )
    if not created:
        return {"erro": f"A categoria '{nome_limpo}' já existe."}

    return {"id": categoria.id, "nome": categoria.nome, "mensagem": f"Categoria '{categoria.nome}' criada com sucesso!"}

@api.get("/produtos", response=List[ProdutoSchema], tags=["Produtos"])
def listar_produtos(request):
    empresa, _ = get_current_empresa_and_user()
    produtos = Produto.objects.filter(empresa=empresa, ativo=True).select_related("categoria")
    return [
        {
            "id": p.id,
            "nome": p.nome,
            "preco_venda": float(p.preco_venda),
            "preco_custo": float(p.preco_custo),
            "stock_atual": p.stock_atual,
            "stock_minimo": p.stock_minimo,
            "codigo_barras": p.codigo_barras,
            "categoria_id": p.categoria_id,
            "categoria_nome": p.categoria.nome if p.categoria else "Geral"
        }
        for p in produtos
    ]

@api.post("/produtos", tags=["Produtos"])
def criar_produto(request, data: CriarProdutoSchema):
    empresa, user = get_current_empresa_and_user()
    categoria = None
    if data.categoria_id:
        categoria = Categoria.objects.filter(id=data.categoria_id, empresa=empresa).first()

    with transaction.atomic():
        produto = Produto.objects.create(
            empresa=empresa,
            categoria=categoria,
            nome=data.nome.strip(),
            preco_venda=Decimal(str(data.preco_venda)),
            preco_custo=Decimal(str(data.preco_custo or 0)),
            stock_atual=data.stock_atual,
            stock_minimo=data.stock_minimo or 5,
            codigo_barras=data.codigo_barras.strip() if data.codigo_barras else None
        )

        if data.stock_atual > 0:
            MovimentoStock.objects.create(
                produto=produto,
                tipo="ENTRADA",
                quantidade=data.stock_atual,
                stock_anterior=0,
                stock_novo=data.stock_atual,
                motivo="Stock Inicial no Cadastro",
                usuario=user
            )

    return {
        "id": produto.id,
        "nome": produto.nome,
        "categoria_nome": produto.categoria.nome if produto.categoria else "Geral",
        "mensagem": f"Produto '{produto.nome}' registado com sucesso!"
    }

@api.post("/produtos/{produto_id}/ajustar-stock", tags=["Produtos"])
def ajustar_stock(request, produto_id: int, data: AjustarStockSchema):
    empresa, user = get_current_empresa_and_user()
    produto = get_object_or_404(Produto, id=produto_id, empresa=empresa)
    
    with transaction.atomic():
        stock_ant = produto.stock_atual
        if data.tipo == "ENTRADA":
            stock_novo = stock_ant + data.quantidade
        else:
            stock_novo = stock_ant - data.quantidade

        produto.stock_atual = max(0, stock_novo)
        produto.save()

        MovimentoStock.objects.create(
            produto=produto,
            tipo=data.tipo,
            quantidade=data.quantidade,
            stock_anterior=stock_ant,
            stock_novo=produto.stock_atual,
            motivo=data.motivo,
            usuario=user
        )

    return {"mensagem": f"Stock de '{produto.nome}' atualizado de {stock_ant} para {produto.stock_atual}."}

# -------------------------------------------------------------
# ROTAS: SESSÃO DE CAIXA, SANGRIA & FECHO CEGO
# -------------------------------------------------------------

@api.get("/caixa/atual", tags=["Caixa"])
def obter_caixa_atual(request):
    empresa, user = get_current_empresa_and_user()
    sessao = SessaoCaixa.objects.filter(empresa=empresa, status='ABERTO').first()
    if not sessao:
        return {"aberto": False, "sessao": None}
    
    total_sangrias = sum(s.valor for s in sessao.sangrias.all())

    return {
        "aberto": True,
        "sessao": {
            "id": sessao.id,
            "operador": sessao.operador.username,
            "data_abertura": sessao.data_abertura.isoformat(),
            "saldo_inicial": float(sessao.saldo_inicial),
            "total_sangrias": float(total_sangrias),
            "total_vendas_contagem": sessao.vendas.filter(status='CONCLUIDA').count()
        }
    }

@api.post("/caixa/abrir", tags=["Caixa"])
def abrir_caixa(request, data: AberturaCaixaSchema):
    empresa, user = get_current_empresa_and_user()
    caixa_aberto = SessaoCaixa.objects.filter(empresa=empresa, status='ABERTO').first()
    if caixa_aberto:
        return {"erro": "Já existe uma sessão de caixa aberta no momento.", "id": caixa_aberto.id}

    sessao = SessaoCaixa.objects.create(
        empresa=empresa,
        operador=user,
        saldo_inicial=Decimal(str(data.saldo_inicial)),
        status='ABERTO'
    )
    return {"mensagem": "Caixa aberto com sucesso!", "id": sessao.id, "saldo_inicial": float(sessao.saldo_inicial)}

@api.post("/caixa/sangria", tags=["Caixa"])
def registrar_sangria(request, data: RegistrarSangriaSchema):
    empresa, user = get_current_empresa_and_user()
    sessao = SessaoCaixa.objects.filter(empresa=empresa, status='ABERTO').first()
    if not sessao:
        return {"erro": "O Caixa está fechado! Abra o caixa antes de registar sangrias."}

    if data.valor <= 0:
        return {"erro": "O valor da sangria deve ser maior que zero."}

    with transaction.atomic():
        sangria = SangriaCaixa.objects.create(
            empresa=empresa,
            sessao_caixa=sessao,
            operador=user,
            valor=Decimal(str(data.valor)),
            motivo=data.motivo.strip()
        )

        sessao.total_sangrias = (sessao.total_sangrias or Decimal('0.00')) + sangria.valor
        sessao.save()

        # Disparar alerta imediato de sangria para o WhatsApp do Dono
        notificar_sangria(sangria)

    return {
        "sucesso": True,
        "sangria_id": sangria.id,
        "valor": float(sangria.valor),
        "motivo": sangria.motivo,
        "mensagem": f"Sangria de {float(sangria.valor):,.2f} Kz registada e notificada ao Dono!"
    }

@api.get("/caixa/sangrias", response=List[SangriaOut], tags=["Caixa"])
def listar_sangrias_caixa(request, sessao_id: Optional[int] = None):
    empresa, _ = get_current_empresa_and_user()
    qs = SangriaCaixa.objects.filter(empresa=empresa).select_related("operador")
    if sessao_id:
        qs = qs.filter(sessao_caixa_id=sessao_id)
    else:
        sessao_atual = SessaoCaixa.objects.filter(empresa=empresa, status='ABERTO').first()
        if sessao_atual:
            qs = qs.filter(sessao_caixa=sessao_atual)

    return [
        {
            "id": s.id,
            "sessao_id": s.sessao_caixa_id,
            "operador": s.operador.username,
            "valor": float(s.valor),
            "motivo": s.motivo,
            "data_hora": s.data_hora.strftime("%d/%m/%Y %H:%M:%S")
        }
        for s in qs[:50]
    ]

@api.post("/caixa/fecho-cego", tags=["Caixa"])
def fechar_caixa_cego(request, data: FechoCegoSchema):
    empresa, user = get_current_empresa_and_user()
    sessao = SessaoCaixa.objects.filter(empresa=empresa, status='ABERTO').first()
    if not sessao:
        return {"erro": "Não existe nenhuma sessão de caixa aberta para fechar."}

    with transaction.atomic():
        vendas = sessao.vendas.filter(status='CONCLUIDA')
        
        dinheiro_sis = sum(v.total for v in vendas if v.forma_pagamento == 'DINHEIRO')
        tpa_sis = sum(v.total for v in vendas if v.forma_pagamento in ['TPA', 'EXPRESS', 'TRANSFERENCIA'])
        total_sis = dinheiro_sis + tpa_sis

        # Somar todas as sangrias da sessão
        total_sangrias = sum(s.valor for s in sessao.sangrias.all())

        dinheiro_dec = Decimal(str(data.dinheiro_declarado))
        tpa_dec = Decimal(str(data.tpa_declarado))
        total_dec = dinheiro_dec + tpa_dec

        # O dinheiro esperado na gaveta = Vendas em Dinheiro + Fundo Inicial - Saídas/Sangrias
        dinheiro_esperado_com_fundo = dinheiro_sis + sessao.saldo_inicial - total_sangrias

        diff_dinheiro = dinheiro_dec - dinheiro_esperado_com_fundo
        diff_tpa = tpa_dec - tpa_sis
        diff_total = diff_dinheiro + diff_tpa

        sessao.dinheiro_sistema = dinheiro_sis
        sessao.tpa_sistema = tpa_sis
        sessao.total_sistema = total_sis
        sessao.total_sangrias = total_sangrias
        
        sessao.dinheiro_declarado = dinheiro_dec
        sessao.tpa_declarado = tpa_dec
        sessao.total_declarado = total_dec

        sessao.diferenca_dinheiro = diff_dinheiro
        sessao.diferenca_tpa = diff_tpa
        sessao.diferenca_total = diff_total
        
        sessao.observacoes = data.observacoes
        sessao.data_fecho = timezone.now()
        sessao.status = 'FECHADO'
        sessao.save()

        # Notificar o Dono no WhatsApp
        notificar_fecho_cego(sessao)
        sessao.notificacao_whatsapp_enviada = True
        sessao.save()

    return {
        "mensagem": "Caixa encerrado com sucesso. Relatório de conferência enviado ao Dono!",
        "resumo_auditoria": {
            "dinheiro_declarado": float(dinheiro_dec),
            "tpa_declarado": float(tpa_dec),
            "total_sangrias": float(total_sangrias),
            "diferenca_total": float(diff_total),
            "quebra_detectada": float(diff_total) < 0
        }
    }

# -------------------------------------------------------------
# ROTAS: VENDAS (HISTÓRICO, TICKET, CANCELAMENTO ATÓMICO)
# -------------------------------------------------------------

@api.get("/vendas", response=List[VendaOut], tags=["Vendas"])
def listar_vendas(request, sessao_id: Optional[int] = None, apenas_hoje: bool = False, limite: int = 50):
    empresa, _ = get_current_empresa_and_user()
    qs = Venda.objects.filter(empresa=empresa).select_related("operador", "sessao_caixa").prefetch_related("itens").order_by("-data_hora")

    if sessao_id:
        qs = qs.filter(sessao_caixa_id=sessao_id)
    elif apenas_hoje:
        hoje = timezone.now().date()
        qs = qs.filter(data_hora__date=hoje)

    vendas = qs[:limite]
    return [serializar_venda(v) for v in vendas]

@api.get("/vendas/{venda_id}", response=VendaOut, tags=["Vendas"])
def obter_venda_detalhes(request, venda_id: int):
    empresa, _ = get_current_empresa_and_user()
    venda = get_object_or_404(
        Venda.objects.select_related("operador", "sessao_caixa").prefetch_related("itens"),
        id=venda_id,
        empresa=empresa
    )
    return serializar_venda(venda)

@api.post("/vendas", tags=["Vendas"])
def realizar_venda(request, data: CriarVendaSchema):
    empresa, user = get_current_empresa_and_user()
    sessao = SessaoCaixa.objects.filter(empresa=empresa, status='ABERTO').first()
    if not sessao:
        return {"erro": "O Caixa está fechado! Abra o caixa antes de realizar vendas."}

    if not data.itens:
        return {"erro": "O carrinho está vazio."}

    with transaction.atomic():
        total_venda = Decimal('0.00')
        itens_para_criar = []

        # 1. Validar e deduzir stock
        for item_in in data.itens:
            produto = get_object_or_404(Produto, id=item_in.produto_id, empresa=empresa)
            if produto.stock_atual < item_in.quantidade:
                return {
                    "erro": f"Stock insuficiente para '{produto.nome}'. Disponível: {produto.stock_atual}, Solicitado: {item_in.quantidade}."
                }

            subtotal = produto.preco_venda * item_in.quantidade
            total_venda += subtotal

            stock_ant = produto.stock_atual
            produto.stock_atual -= item_in.quantidade
            produto.save()

            MovimentoStock.objects.create(
                produto=produto,
                tipo='SAIDA_VENDA',
                quantidade=item_in.quantidade,
                stock_anterior=stock_ant,
                stock_novo=produto.stock_atual,
                motivo=f"Venda no balcão (Caixa #{sessao.id})",
                usuario=user
            )

            itens_para_criar.append({
                "produto": produto,
                "nome_produto": produto.nome,
                "quantidade": item_in.quantidade,
                "preco_unitario": produto.preco_venda,
                "subtotal": subtotal
            })

        # 2. Criar a Venda
        venda = Venda.objects.create(
            empresa=empresa,
            sessao_caixa=sessao,
            operador=user,
            total=total_venda,
            forma_pagamento=data.forma_pagamento,
            cliente_nome=data.cliente_nome,
            cliente_telefone=data.cliente_telefone,
            status='CONCLUIDA'
        )

        # 3. Criar Itens da Venda
        for item in itens_para_criar:
            ItemVenda.objects.create(
                venda=venda,
                produto=item["produto"],
                nome_produto=item["nome_produto"],
                quantidade=item["quantidade"],
                preco_unitario=item["preco_unitario"],
                subtotal=item["subtotal"]
            )

    return {
        "sucesso": True,
        "venda_id": venda.id,
        "total": float(total_venda),
        "forma_pagamento": venda.forma_pagamento,
        "venda": serializar_venda(venda),
        "mensagem": "Venda concluída e stock atualizado com sucesso!"
    }

@api.post("/vendas/{venda_id}/cancelar", tags=["Vendas"])
def cancelar_venda(request, venda_id: int, data: CancelarVendaSchema):
    empresa, user = get_current_empresa_and_user()
    venda = get_object_or_404(Venda, id=venda_id, empresa=empresa)

    if venda.status == 'CANCELADA':
        return {"erro": "Esta venda já está cancelada."}

    motivo_limpo = data.motivo.strip()
    if not motivo_limpo:
        return {"erro": "Informe obrigatoriamente o motivo do cancelamento."}

    with transaction.atomic():
        venda.status = 'CANCELADA'
        venda.motivo_cancelamento = motivo_limpo
        venda.save()

        # Reverter stock
        for item in venda.itens.all():
            produto = item.produto
            stock_ant = produto.stock_atual
            produto.stock_atual += item.quantidade
            produto.save()

            MovimentoStock.objects.create(
                produto=produto,
                tipo='AJUSTE',
                quantidade=item.quantidade,
                stock_anterior=stock_ant,
                stock_novo=produto.stock_atual,
                motivo=f"Estorno de Venda Cancelada #{venda.id}: {motivo_limpo}",
                usuario=user
            )

        # Disparar alerta imediato de cancelamento no WhatsApp do dono
        notificar_venda_cancelada(venda, motivo_limpo)

    return {
        "sucesso": True,
        "venda_id": venda.id,
        "mensagem": f"Venda #{venda.id} cancelada com sucesso. Alerta de segurança enviado ao Dono!"
    }

# -------------------------------------------------------------
# ROTAS: DASHBOARD DO DONO ("O QUE SE VENDEU" & AUDITORIA)
# -------------------------------------------------------------

@api.get("/dashboard/resumo", tags=["Dashboard"])
def obter_resumo_dono(request):
    empresa, _ = get_current_empresa_and_user()
    hoje = timezone.now().date()

    vendas_hoje = Venda.objects.filter(empresa=empresa, data_hora__date=hoje).prefetch_related("itens__produto").order_by("-data_hora")
    vendas_concluidas = [v for v in vendas_hoje if v.status == 'CONCLUIDA']

    total_faturado_hoje = sum(v.total for v in vendas_concluidas)

    # Discriminação por forma de pagamento
    formas_resumo = {"DINHEIRO": 0.0, "TPA": 0.0, "EXPRESS": 0.0, "TRANSFERENCIA": 0.0}
    for v in vendas_concluidas:
        fp = v.forma_pagamento
        if fp in formas_resumo:
            formas_resumo[fp] += float(v.total)
        else:
            formas_resumo[fp] = float(v.total)

    # Calcular lucro bruto estimado e agrupar "O QUE SE VENDEU"
    lucro_estimado = Decimal('0.00')
    itens_vendidos_dict = defaultdict(lambda: {"nome": "", "quantidade": 0, "total_kz": 0.0, "categoria": "Geral"})

    for v in vendas_concluidas:
        for it in v.itens.all():
            lucro_estimado += (it.preco_unitario - it.produto.preco_custo) * it.quantidade
            dados = itens_vendidos_dict[it.nome_produto]
            dados["nome"] = it.nome_produto
            dados["quantidade"] += it.quantidade
            dados["total_kz"] += float(it.subtotal)
            if it.produto and it.produto.categoria:
                dados["categoria"] = it.produto.categoria.nome

    # Ranking de produtos mais vendidos hoje
    produtos_mais_vendidos = sorted(itens_vendidos_dict.values(), key=lambda x: x["quantidade"], reverse=True)

    # Sangrias de hoje
    sangrias_hoje = SangriaCaixa.objects.filter(empresa=empresa, data_hora__date=hoje)
    total_sangrias_hoje = sum(s.valor for s in sangrias_hoje)

    # Alertas de stock crítico
    produtos_criticos = Produto.objects.filter(
        empresa=empresa,
        ativo=True,
        stock_atual__lte=models.F('stock_minimo')
    )

    # Últimos 5 fechos de caixa para auditoria
    fechos_recentes = SessaoCaixa.objects.filter(
        empresa=empresa,
        status='FECHADO'
    ).order_by("-data_fecho")[:8]

    return {
        "empresa": empresa.nome,
        "telefone_dono": empresa.telefone_dono,
        "total_faturado_hoje": float(total_faturado_hoje),
        "total_vendas_hoje": len(vendas_concluidas),
        "total_vendas_canceladas_hoje": len([v for v in vendas_hoje if v.status == 'CANCELADA']),
        "lucro_estimado_hoje": float(lucro_estimado),
        "total_sangrias_hoje": float(total_sangrias_hoje),
        "formas_pagamento_hoje": formas_resumo,
        "produtos_mais_vendidos_hoje": produtos_mais_vendidos,
        "produtos_criticos": [
            {
                "id": p.id,
                "nome": p.nome,
                "stock_atual": p.stock_atual,
                "stock_minimo": p.stock_minimo,
                "categoria_nome": p.categoria.nome if p.categoria else "Geral"
            }
            for p in produtos_criticos
        ],
        "vendas_recentes": [serializar_venda(v) for v in vendas_hoje[:15]],
        "ultimas_quebras_caixa": [
            {
                "sessao_id": f.id,
                "operador": f.operador.username,
                "data": f.data_fecho.strftime("%d/%m/%Y %H:%M") if f.data_fecho else "",
                "total_declarado": float(f.total_declarado or 0),
                "total_sistema": float(f.total_sistema or 0),
                "diferenca_total": float(f.diferenca_total or 0),
                "quebra_detectada": float(f.diferenca_total or 0) < 0
            }
            for f in fechos_recentes
        ]
    }
