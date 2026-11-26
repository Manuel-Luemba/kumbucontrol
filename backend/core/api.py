import logging
from datetime import timedelta
from ninja import NinjaAPI, Schema
from typing import List, Optional
from decimal import Decimal
from django.utils import timezone
from django.db import transaction, models
from django.shortcuts import get_object_or_404
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from collections import defaultdict

logger = logging.getLogger("kumbucontrol.api")

from apps.empresas.models import Empresa, PerfilUsuario
from apps.inventario.models import Categoria, Produto, MovimentoStock
from apps.vendas.models import SessaoCaixa, Venda, ItemVenda, SangriaCaixa
from apps.notificacoes.whatsapp import notificar_fecho_cego, notificar_venda_cancelada, notificar_sangria, formatar_moeda
from core.auth import AuthBearer, gerar_token_jwt

auth_bearer = AuthBearer()

api = NinjaAPI(
    title="KumbuControl API",
    version="2.1.0",
    description="Sistema Multi-tenant de Controlo de Caixa, Anti-Roubo, Gestão de Stock e Social Commerce para Angola"
)

@api.get("/health", tags=["Sistema"])
def health_check(request):
    return {
        "status": "online",
        "versao": "2.1.0",
        "servidor_tempo": timezone.now().isoformat()
    }

# -------------------------------------------------------------
# SCHEMAS DE AUTENTICAÇÃO E GESTÃO DE EQUIPA
# -------------------------------------------------------------

class LoginSchema(Schema):
    username: str
    password: str

class PerfilOutSchema(Schema):
    id: int
    username: str
    first_name: str
    last_name: str
    cargo: str
    empresa_id: Optional[int] = None
    empresa_nome: Optional[str] = None
    telefone_dono: Optional[str] = None
    plano: Optional[str] = None
    max_usuarios: Optional[int] = None
    total_usuarios: Optional[int] = None

class LoginResponseSchema(Schema):
    token: str
    usuario: PerfilOutSchema

class CriarOperadorSchema(Schema):
    username: str
    password: str
    first_name: str
    last_name: Optional[str] = ""
    telefone: Optional[str] = None

class OperadorOutSchema(Schema):
    id: int
    username: str
    first_name: str
    last_name: str
    cargo: str
    telefone: Optional[str] = None

class RedefinirSenhaSchema(Schema):
    nova_senha: str

# -------------------------------------------------------------
# SCHEMAS DO NEGÓCIO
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

class EditarProdutoSchema(Schema):
    nome: Optional[str] = None
    preco_venda: Optional[float] = None
    preco_custo: Optional[float] = None
    stock_minimo: Optional[int] = None
    codigo_barras: Optional[str] = None
    categoria_id: Optional[int] = None
    ativo: Optional[bool] = None

class CriarVendaSchema(Schema):
    forma_pagamento: str  # DINHEIRO, TPA, EXPRESS, TRANSFERENCIA, MISTO
    itens: List[ItemVendaIn]
    valor_dinheiro: Optional[float] = 0.0
    valor_tpa: Optional[float] = 0.0
    valor_entregue: Optional[float] = 0.0
    troco: Optional[float] = 0.0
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
    valor_dinheiro: float = 0.0
    valor_tpa: float = 0.0
    valor_entregue: float = 0.0
    troco: float = 0.0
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
# AUXILIARES
# -------------------------------------------------------------

def get_empresa_and_user_from_request(request):
    """
    Recupera a empresa e o utilizador autenticado pelo token JWT.
    Caso não tenha token (ou esteja a rodar em fallback), obtém a empresa default.
    """
    user = getattr(request, 'auth_user', None) or getattr(request, 'user', None)
    empresa = getattr(request, 'auth_empresa', None)
    
    if not empresa and user and user.is_authenticated:
        perfil = PerfilUsuario.objects.filter(user=user).select_related('empresa').first()
        if perfil:
            empresa = perfil.empresa

    # Fallback seguro caso não autenticado
    if not empresa:
        empresa, _ = Empresa.objects.get_or_create(
            id=1,
            defaults={
                "nome": "Loja Principal (KumbuControl Demo)",
                "telefone_dono": "+244923000000",
                "endereco": "Talatona / Luanda",
                "ativo": True,
                "plano": "TESTE",
                "max_usuarios": 5
            }
        )
    if not user or not user.is_authenticated:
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
        "valor_dinheiro": float(v.valor_dinheiro or 0),
        "valor_tpa": float(v.valor_tpa or 0),
        "valor_entregue": float(v.valor_entregue or 0),
        "troco": float(v.troco or 0),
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
# ROTAS: AUTENTICAÇÃO E PERFIL DO UTILIZADOR
# -------------------------------------------------------------

@api.post("/auth/login", tags=["Autenticação"])
def login(request, data: LoginSchema):
    username_clean = data.username.strip()
    user = authenticate(username=username_clean, password=data.password)
    
    if not user:
        return api.create_response(request, {"erro": "Utilizador ou palavra-passe incorretos."}, status=401)
    
    if not user.is_active:
        return api.create_response(request, {"erro": "Este utilizador está desativado."}, status=403)
    
    perfil = PerfilUsuario.objects.filter(user=user).select_related('empresa').first()
    
    # Se for utilizador normal, validar empresa
    if perfil and not perfil.empresa.ativo:
        return api.create_response(
            request, 
            {"erro": f"A conta da loja '{perfil.empresa.nome}' está temporariamente suspensa. Contacte o suporte KumbuControl."}, 
            status=403
        )
    
    token = gerar_token_jwt(user)
    
    empresa = perfil.empresa if perfil else None
    return {
        "token": token,
        "usuario": {
            "id": user.id,
            "username": user.username,
            "first_name": user.first_name or user.username,
            "last_name": user.last_name or "",
            "is_superuser": bool(user.is_superuser),
            "cargo": perfil.cargo if perfil else ("DONO" if user.is_superuser else "OPERADOR"),
            "empresa_id": empresa.id if empresa else None,
            "empresa_nome": empresa.nome if empresa else "Administração Global",
            "telefone_dono": empresa.telefone_dono if empresa else None,
            "plano": (
                f"TESTE ({empresa.dias_restantes_teste} dias restantes)" if empresa.plano == 'TESTE' and empresa.data_expiracao_teste
                else (f"TESTE ({empresa.dias_teste} dias)" if empresa.plano == 'TESTE' else empresa.get_plano_display())
            ) if empresa else "SuperAdmin",
            "max_usuarios": empresa.max_usuarios if empresa else 999,
            "total_usuarios": empresa.usuarios.count() if empresa else 1
        }
    }

@api.get("/auth/me", auth=auth_bearer, tags=["Autenticação"])
def obter_meu_perfil(request):
    user = request.auth_user
    perfil = request.auth_perfil
    empresa = request.auth_empresa
    
    return {
        "id": user.id,
        "username": user.username,
        "first_name": user.first_name or user.username,
        "last_name": user.last_name or "",
        "is_superuser": bool(user.is_superuser),
        "cargo": perfil.cargo if perfil else ("DONO" if user.is_superuser else "OPERADOR"),
        "empresa_id": empresa.id if empresa else None,
        "empresa_nome": empresa.nome if empresa else "Administração Global",
        "telefone_dono": empresa.telefone_dono if empresa else None,
        "plano": (
            f"TESTE ({empresa.dias_restantes_teste} dias restantes)" if empresa.plano == 'TESTE' and empresa.data_expiracao_teste
            else (f"TESTE ({empresa.dias_teste} dias)" if empresa.plano == 'TESTE' else empresa.get_plano_display())
        ) if empresa else "SuperAdmin",
        "max_usuarios": empresa.max_usuarios if empresa else 999,
        "total_usuarios": empresa.usuarios.count() if empresa else 1
    }

# -------------------------------------------------------------
# ROTAS: GESTÃO DE EQUIPA / CONTROLO DE CAIXAS (Por Empresa)
# -------------------------------------------------------------

@api.get("/equipa", auth=auth_bearer, response=List[OperadorOutSchema], tags=["Equipa"])
def listar_equipa(request):
    empresa, user = get_empresa_and_user_from_request(request)
    perfis = PerfilUsuario.objects.filter(empresa=empresa).select_related('user').order_by('user__username')
    
    return [
        {
            "id": p.user.id,
            "username": p.user.username,
            "first_name": p.user.first_name,
            "last_name": p.user.last_name,
            "cargo": p.cargo,
            "telefone": p.telefone
        }
        for p in perfis
    ]

@api.post("/equipa", auth=auth_bearer, tags=["Equipa"])
def cadastrar_operador(request, data: CriarOperadorSchema):
    empresa, user = get_empresa_and_user_from_request(request)
    
    # 1. Apenas o DONO pode criar novos operadores
    perfil_logado = getattr(request, 'auth_perfil', None)
    if perfil_logado and perfil_logado.cargo != 'DONO' and not user.is_superuser:
        return api.create_response(request, {"erro": "Apenas o Dono/Administrador da loja pode cadastrar novos operadores."}, status=403)
    
    # 2. Validar Limite de Utilizadores do Plano contratado
    total_atuais = empresa.usuarios.count()
    if total_atuais >= empresa.max_usuarios:
        return api.create_response(
            request,
            {
                "erro": f"Limite do plano atingido ({total_atuais}/{empresa.max_usuarios} utilizadores). Contacte a KumbuControl para fazer upgrade de plano e adicionar mais caixas."
            },
            status=400
        )
    
    username_clean = data.username.strip().lower()
    if User.objects.filter(username=username_clean).exists():
        return api.create_response(request, {"erro": f"O nome de utilizador '{username_clean}' já está em uso."}, status=400)
    
    with transaction.atomic():
        novo_user = User.objects.create_user(
            username=username_clean,
            password=data.password,
            first_name=data.first_name.strip(),
            last_name=data.last_name.strip() if data.last_name else ""
        )
        
        PerfilUsuario.objects.create(
            user=novo_user,
            empresa=empresa,
            cargo="OPERADOR",
            telefone=data.telefone.strip() if data.telefone else None
        )

    return {
        "sucesso": True,
        "mensagem": f"Operador '{novo_user.username}' cadastrado com sucesso! ({total_atuais + 1}/{empresa.max_usuarios} caixas em uso)"
    }

@api.post("/equipa/{user_id}/redefinir-senha", auth=auth_bearer, tags=["Equipa"])
def redefinir_senha_operador(request, user_id: int, data: RedefinirSenhaSchema):
    empresa, user = get_empresa_and_user_from_request(request)
    
    # Apenas o DONO ou SuperAdmin pode alterar a senha
    perfil_logado = getattr(request, 'auth_perfil', None)
    if perfil_logado and perfil_logado.cargo != 'DONO' and not user.is_superuser:
        return api.create_response(request, {"erro": "Apenas o Dono da loja pode redefinir palavras-passe de operadores."}, status=403)
        
    if not data.nova_senha or len(data.nova_senha.strip()) < 4:
        return api.create_response(request, {"erro": "A nova palavra-passe deve ter pelo menos 4 caracteres."}, status=400)
        
    alvo_user = get_object_or_404(User, id=user_id)
    # Validar se o alvo pertence à mesma empresa (a menos que seja superuser)
    if not user.is_superuser:
        alvo_perfil = getattr(alvo_user, 'perfil', None)
        if not alvo_perfil or alvo_perfil.empresa_id != empresa.id:
            return api.create_response(request, {"erro": "Utilizador não pertence a esta empresa."}, status=404)
            
    alvo_user.set_password(data.nova_senha.strip())
    alvo_user.save()
    
    return {
        "sucesso": True,
        "mensagem": f"Palavra-passe de '{alvo_user.username}' redefinida com sucesso!"
    }

# -------------------------------------------------------------
# ROTAS: CATEGORIAS & PRODUTOS (Isolados por Empresa)
# -------------------------------------------------------------

@api.get("/categorias", auth=auth_bearer, response=List[CategoriaSchema], tags=["Categorias"])
def listar_categorias(request):
    empresa, _ = get_empresa_and_user_from_request(request)
    categorias = Categoria.objects.filter(empresa=empresa).order_by("nome")
    return [
        {
            "id": c.id,
            "nome": c.nome,
            "total_produtos": c.produtos.filter(ativo=True).count()
        }
        for c in categorias
    ]

@api.post("/categorias", auth=auth_bearer, tags=["Categorias"])
def criar_categoria(request, data: CriarCategoriaSchema):
    empresa, _ = get_empresa_and_user_from_request(request)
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

@api.get("/produtos", auth=auth_bearer, response=List[ProdutoSchema], tags=["Produtos"])
def listar_produtos(request):
    empresa, _ = get_empresa_and_user_from_request(request)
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

@api.post("/produtos", auth=auth_bearer, tags=["Produtos"])
def criar_produto(request, data: CriarProdutoSchema):
    empresa, user = get_empresa_and_user_from_request(request)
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

@api.post("/produtos/{produto_id}/ajustar-stock", auth=auth_bearer, tags=["Produtos"])
def ajustar_stock(request, produto_id: int, data: AjustarStockSchema):
    empresa, user = get_empresa_and_user_from_request(request)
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

@api.put("/produtos/{produto_id}", auth=auth_bearer, tags=["Produtos"])
def editar_produto(request, produto_id: int, data: EditarProdutoSchema):
    empresa, user = get_empresa_and_user_from_request(request)
    
    # Apenas o DONO ou SuperAdmin pode alterar preços e dados do produto
    perfil = getattr(request, 'auth_perfil', None)
    if perfil and perfil.cargo != 'DONO' and not user.is_superuser:
        return api.create_response(request, {"erro": "Apenas o Dono/Gerente da loja pode alterar preços de produtos."}, status=403)
        
    produto = get_object_or_404(Produto, id=produto_id, empresa=empresa)
    
    if data.nome is not None and data.nome.strip():
        produto.nome = data.nome.strip()
    if data.preco_venda is not None and data.preco_venda > 0:
        produto.preco_venda = Decimal(str(data.preco_venda))
    if data.preco_custo is not None:
        produto.preco_custo = Decimal(str(data.preco_custo))
    if data.stock_minimo is not None:
        produto.stock_minimo = data.stock_minimo
    if data.codigo_barras is not None:
        produto.codigo_barras = data.codigo_barras.strip() or None
    if data.categoria_id is not None:
        cat = Categoria.objects.filter(id=data.categoria_id, empresa=empresa).first()
        produto.categoria = cat
    if data.ativo is not None:
        produto.ativo = data.ativo

    produto.save()
    return {"sucesso": True, "mensagem": f"Produto '{produto.nome}' atualizado com sucesso!"}

# -------------------------------------------------------------
# ROTAS: SESSÃO DE CAIXA, SANGRIA & FECHO CEGO (Por Empresa)
# -------------------------------------------------------------

@api.get("/caixa/atual", auth=auth_bearer, tags=["Caixa"])
def obter_caixa_atual(request):
    empresa, user = get_empresa_and_user_from_request(request)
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

@api.post("/caixa/abrir", auth=auth_bearer, tags=["Caixa"])
def abrir_caixa(request, data: AberturaCaixaSchema):
    empresa, user = get_empresa_and_user_from_request(request)
    caixa_aberto = SessaoCaixa.objects.filter(empresa=empresa, status='ABERTO').first()
    if caixa_aberto:
        return {"erro": "Já existe uma sessão de caixa aberta no momento nesta loja.", "id": caixa_aberto.id}

    sessao = SessaoCaixa.objects.create(
        empresa=empresa,
        operador=user,
        saldo_inicial=Decimal(str(data.saldo_inicial)),
        status='ABERTO'
    )
    return {"mensagem": "Caixa aberto com sucesso!", "id": sessao.id, "saldo_inicial": float(sessao.saldo_inicial)}

@api.post("/caixa/sangria", auth=auth_bearer, tags=["Caixa"])
def registrar_sangria(request, data: RegistrarSangriaSchema):
    empresa, user = get_empresa_and_user_from_request(request)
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

        # Disparar alerta de sangria para o WhatsApp do Dono
        notificar_sangria(sangria)

    return {
        "sucesso": True,
        "sangria_id": sangria.id,
        "valor": float(sangria.valor),
        "motivo": sangria.motivo,
        "mensagem": f"Sangria de {float(sangria.valor):,.2f} Kz registada e notificada ao Dono!"
    }

@api.get("/caixa/sangrias", auth=auth_bearer, response=List[SangriaOut], tags=["Caixa"])
def listar_sangrias_caixa(request, sessao_id: Optional[int] = None):
    empresa, _ = get_empresa_and_user_from_request(request)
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

@api.post("/caixa/fecho-cego", auth=auth_bearer, tags=["Caixa"])
def fechar_caixa_cego(request, data: FechoCegoSchema):
    empresa, user = get_empresa_and_user_from_request(request)
    sessao = SessaoCaixa.objects.filter(empresa=empresa, status='ABERTO').first()
    if not sessao:
        return {"erro": "Não existe nenhuma sessão de caixa aberta para fechar."}

    with transaction.atomic():
        vendas = sessao.vendas.filter(status='CONCLUIDA')
        
        # Cálculo do dinheiro e TPA considerando vendas normais e pagamentos mistos
        dinheiro_sis = Decimal('0.00')
        tpa_sis = Decimal('0.00')

        for v in vendas:
            if v.forma_pagamento == 'DINHEIRO':
                dinheiro_sis += v.total
            elif v.forma_pagamento in ['TPA', 'EXPRESS', 'TRANSFERENCIA']:
                tpa_sis += v.total
            elif v.forma_pagamento == 'MISTO':
                dinheiro_sis += (v.valor_dinheiro or Decimal('0.00'))
                tpa_sis += (v.valor_tpa or Decimal('0.00'))

        total_sis = dinheiro_sis + tpa_sis

        # Somar todas as sangrias da sessão
        total_sangrias = sum(s.valor for s in sessao.sangrias.all())

        dinheiro_dec = Decimal(str(data.dinheiro_declarado))
        tpa_dec = Decimal(str(data.tpa_declarado))
        total_dec = dinheiro_dec + tpa_dec

        # Dinheiro físico esperado na gaveta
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
# ROTAS: VENDAS (Por Empresa)
# -------------------------------------------------------------

@api.get("/vendas", auth=auth_bearer, response=List[VendaOut], tags=["Vendas"])
def listar_vendas(request, sessao_id: Optional[int] = None, apenas_hoje: bool = False, limite: int = 50):
    empresa, _ = get_empresa_and_user_from_request(request)
    qs = Venda.objects.filter(empresa=empresa).select_related("operador", "sessao_caixa").prefetch_related("itens").order_by("-data_hora")

    if sessao_id:
        qs = qs.filter(sessao_caixa_id=sessao_id)
    elif apenas_hoje:
        hoje = timezone.now().date()
        qs = qs.filter(data_hora__date=hoje)

    vendas = qs[:limite]
    return [serializar_venda(v) for v in vendas]

@api.get("/vendas/{venda_id}", auth=auth_bearer, response=VendaOut, tags=["Vendas"])
def obter_venda_detalhes(request, venda_id: int):
    empresa, _ = get_empresa_and_user_from_request(request)
    venda = get_object_or_404(
        Venda.objects.select_related("operador", "sessao_caixa").prefetch_related("itens"),
        id=venda_id,
        empresa=empresa
    )
    return serializar_venda(venda)

@api.post("/vendas", auth=auth_bearer, tags=["Vendas"])
def realizar_venda(request, data: CriarVendaSchema):
    empresa, user = get_empresa_and_user_from_request(request)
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

        # 2. Criar a Venda com Suporte a Pagamento Misto e Troco
        v_dinheiro = Decimal(str(data.valor_dinheiro or 0))
        v_tpa = Decimal(str(data.valor_tpa or 0))
        v_entregue = Decimal(str(data.valor_entregue or 0))
        v_troco = Decimal(str(data.troco or 0))

        if data.forma_pagamento == 'DINHEIRO':
            v_dinheiro = total_venda
            v_tpa = Decimal('0.00')
            if v_entregue < total_venda:
                v_entregue = total_venda
            v_troco = max(Decimal('0.00'), v_entregue - total_venda)
        elif data.forma_pagamento in ['TPA', 'EXPRESS', 'TRANSFERENCIA']:
            v_tpa = total_venda
            v_dinheiro = Decimal('0.00')
            v_entregue = total_venda
            v_troco = Decimal('0.00')
        elif data.forma_pagamento == 'MISTO':
            # Validação estrita: DINHEIRO + TPA tem de ser rigorosamente igual ao total da venda
            if (v_dinheiro + v_tpa) != total_venda:
                return {"erro": f"No pagamento misto, a soma de Dinheiro ({v_dinheiro} Kz) e TPA ({v_tpa} Kz) tem de ser exatamente igual ao total da venda ({total_venda} Kz)."}
            if v_entregue > total_venda:
                v_troco = v_entregue - total_venda
            else:
                v_entregue = total_venda
                v_troco = Decimal('0.00')

        venda = Venda.objects.create(
            empresa=empresa,
            sessao_caixa=sessao,
            operador=user,
            total=total_venda,
            forma_pagamento=data.forma_pagamento,
            valor_dinheiro=v_dinheiro,
            valor_tpa=v_tpa,
            valor_entregue=v_entregue,
            troco=v_troco,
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

@api.post("/vendas/{venda_id}/cancelar", auth=auth_bearer, tags=["Vendas"])
def cancelar_venda(request, venda_id: int, data: CancelarVendaSchema):
    empresa, user = get_empresa_and_user_from_request(request)
    
    # REGRA ANTI-ROUBO: Apenas o DONO ou SuperAdmin pode autorizar o cancelamento de uma venda
    perfil = getattr(request, 'auth_perfil', None)
    if perfil and perfil.cargo != 'DONO' and not user.is_superuser:
        return api.create_response(
            request, 
            {"erro": "Ação Bloqueada: Operadores de caixa não têm permissão para cancelar vendas. Apenas o Dono/Gerente da loja pode cancelar vendas para segurança do caixa."}, 
            status=403
        )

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

        # Alerta de cancelamento no WhatsApp
        notificar_venda_cancelada(venda, motivo_limpo)

    return {
        "sucesso": True,
        "venda_id": venda.id,
        "mensagem": f"Venda #{venda.id} cancelada com sucesso. Alerta de segurança enviado ao Dono!"
    }

# -------------------------------------------------------------
# ROTAS: DASHBOARD DO DONO (Isolado por Empresa)
# -------------------------------------------------------------

@api.get("/dashboard/resumo", auth=auth_bearer, tags=["Dashboard"])
def obter_resumo_dono(request):
    empresa, user = get_empresa_and_user_from_request(request)
    
    # Apenas Donos ou SuperAdmin podem ver lucros e resumos financeiros
    perfil = getattr(request, 'auth_perfil', None)
    if perfil and perfil.cargo == 'OPERADOR' and not user.is_superuser:
        return api.create_response(request, {"erro": "Acesso restrito ao Dono da loja."}, status=403)

    hoje = timezone.now().date()

    vendas_hoje = Venda.objects.filter(empresa=empresa, data_hora__date=hoje).prefetch_related("itens__produto").order_by("-data_hora")
    vendas_concluidas = [v for v in vendas_hoje if v.status == 'CONCLUIDA']

    total_faturado_hoje = sum(v.total for v in vendas_concluidas)

    # Discriminação por forma de pagamento considerando vendas mistas
    formas_resumo = {"DINHEIRO": 0.0, "TPA": 0.0, "EXPRESS": 0.0, "TRANSFERENCIA": 0.0, "MISTO": 0.0}
    for v in vendas_concluidas:
        fp = v.forma_pagamento
        if fp == 'MISTO':
            formas_resumo["DINHEIRO"] += float(v.valor_dinheiro or 0)
            formas_resumo["TPA"] += float(v.valor_tpa or 0)
            formas_resumo["MISTO"] += float(v.total)
        elif fp in formas_resumo:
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

    produtos_mais_vendidos = sorted(itens_vendidos_dict.values(), key=lambda x: x["quantidade"], reverse=True)

    sangrias_hoje = SangriaCaixa.objects.filter(empresa=empresa, data_hora__date=hoje)
    total_sangrias_hoje = sum(s.valor for s in sangrias_hoje)

    produtos_criticos = Produto.objects.filter(
        empresa=empresa,
        ativo=True,
        stock_atual__lte=models.F('stock_minimo')
    )

    fechos_recentes = SessaoCaixa.objects.filter(
        empresa=empresa,
        status='FECHADO'
    ).order_by("-data_fecho")[:8]

    return {
        "empresa": empresa.nome,
        "telefone_dono": empresa.telefone_dono,
        "plano": empresa.get_plano_display(),
        "max_usuarios": empresa.max_usuarios,
        "total_usuarios": empresa.usuarios.count(),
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

# -------------------------------------------------------------
# ROTAS: ADMINISTRAÇÃO SAAS MASTER (Apenas SuperAdmin / Manuel)
# -------------------------------------------------------------

def is_usuario_superadmin(user) -> bool:
    if not user:
        return False
    return bool(user.is_superuser or user.is_staff or getattr(user, 'username', '').lower() == 'manuel')

class CriarEmpresaSaaSSchema(Schema):
    nome_empresa: str
    telefone_dono: Optional[str] = ""
    endereco: Optional[str] = ""
    plano: str = "TESTE"  # TESTE, BASICO, PRO, ILIMITADO
    dias_teste: Optional[int] = 14
    max_usuarios: int = 2
    username_dono: str
    nome_dono: Optional[str] = ""
    password_dono: str

class EditarEmpresaSaaSSchema(Schema):
    nome_empresa: Optional[str] = None
    telefone_dono: Optional[str] = None
    endereco: Optional[str] = None
    plano: Optional[str] = None
    dias_teste: Optional[int] = None
    adicionar_dias_teste: Optional[int] = None
    max_usuarios: Optional[int] = None
    ativo: Optional[bool] = None

@api.get("/saas/empresas", auth=auth_bearer, tags=["SaaS Admin"])
def listar_empresas_saas(request):
    user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not is_usuario_superadmin(user):
        return api.create_response(request, {"erro": "Acesso negado: apenas o Administrador Global (SuperAdmin) tem acesso a esta área."}, status=403)
    
    empresas = Empresa.objects.prefetch_related('usuarios__user', 'vendas').all().order_by('-id')
    resultado = []
    
    for emp in empresas:
        dono_perfil = emp.usuarios.filter(cargo='DONO').select_related('user').first()
        vendas_concluidas = emp.vendas.filter(status='CONCLUIDA')
        faturado_total = sum(v.total for v in vendas_concluidas)
        
        resultado.append({
            "id": emp.id,
            "nome": emp.nome,
            "telefone_dono": emp.telefone_dono,
            "endereco": emp.endereco or "",
            "plano": emp.plano,
            "plano_display": emp.get_plano_display(),
            "dias_teste": emp.dias_teste,
            "data_expiracao_teste": emp.data_expiracao_teste.strftime("%d/%m/%Y") if emp.data_expiracao_teste else None,
            "dias_restantes_teste": emp.dias_restantes_teste,
            "teste_expirado": emp.teste_expirado,
            "max_usuarios": emp.max_usuarios,
            "total_usuarios": emp.usuarios.count(),
            "ativo": emp.ativo,
            "created_at": emp.created_at.strftime("%d/%m/%Y"),
            "dono_username": dono_perfil.user.username if dono_perfil else "Sem dono",
            "dono_nome": (dono_perfil.user.first_name or dono_perfil.user.username) if dono_perfil else "",
            "total_vendas": vendas_concluidas.count(),
            "faturado_total": float(faturado_total)
        })
        
    return resultado

@api.post("/saas/empresas", auth=auth_bearer, tags=["SaaS Admin"])
def criar_empresa_saas(request, data: CriarEmpresaSaaSSchema):
    user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not is_usuario_superadmin(user):
        return api.create_response(request, {"erro": "Acesso negado: apenas o SuperAdmin pode cadastrar novas empresas."}, status=403)
    
    try:
        nome_emp = (data.nome_empresa or "").strip()
        username_dono = (data.username_dono or "").strip().lower()
        password_dono = (data.password_dono or "").strip()
        
        if not nome_emp:
            return api.create_response(request, {"erro": "O nome da empresa/loja é obrigatório."}, status=400)
        if not username_dono:
            return api.create_response(request, {"erro": "O nome de utilizador do Dono é obrigatório."}, status=400)
        if len(password_dono) < 4:
            return api.create_response(request, {"erro": "A palavra-passe deve ter pelo menos 4 caracteres."}, status=400)
            
        if User.objects.filter(username=username_dono).exists():
            return api.create_response(request, {"erro": f"O utilizador '{username_dono}' já se encontra registado. Escolha outro username."}, status=400)
            
        dias_teste_val = max(1, int(data.dias_teste or 14))
        hoje = timezone.now().date()
        data_exp = hoje + timedelta(days=dias_teste_val) if (data.plano == 'TESTE') else None

        with transaction.atomic():
            # 1. Criar Empresa
            empresa = Empresa.objects.create(
                nome=nome_emp,
                telefone_dono=(data.telefone_dono or "").strip(),
                endereco=(data.endereco or "").strip(),
                plano=data.plano or "TESTE",
                dias_teste=dias_teste_val,
                data_expiracao_teste=data_exp,
                max_usuarios=max(1, int(data.max_usuarios or 2)),
                ativo=True
            )
            
            # 2. Criar Utilizador Dono
            user_dono = User.objects.create_user(
                username=username_dono,
                first_name=(data.nome_dono or username_dono).strip(),
                password=password_dono
            )
            
            # 3. Criar Perfil de Dono
            PerfilUsuario.objects.create(
                user=user_dono,
                empresa=empresa,
                cargo='DONO',
                telefone=(data.telefone_dono or "").strip()
            )
            
            # 4. Criar Categorias Iniciais Padrão
            Categoria.objects.get_or_create(empresa=empresa, nome="Bebidas")
            Categoria.objects.get_or_create(empresa=empresa, nome="Alimentação Básica")
            Categoria.objects.get_or_create(empresa=empresa, nome="Higiene e Limpeza")
            
        return {
            "sucesso": True,
            "mensagem": f"Empresa '{empresa.nome}' registada com sucesso! O dono '{user_dono.username}' já pode aceder ao sistema com {dias_teste_val} dias de teste.",
            "empresa_id": empresa.id
        }
    except Exception as e:
        logger.error(f"Erro ao criar empresa SaaS: {e}", exc_info=True)
        return api.create_response(request, {"erro": f"Erro interno ao criar empresa: {str(e)}"}, status=500)

@api.post("/saas/empresas/{empresa_id}/toggle-status", auth=auth_bearer, tags=["SaaS Admin"])
def toggle_status_empresa(request, empresa_id: int):
    user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not is_usuario_superadmin(user):
        return api.create_response(request, {"erro": "Acesso negado: apenas o SuperAdmin pode alterar status de empresas."}, status=403)
        
    empresa = get_object_or_404(Empresa, id=empresa_id)
    empresa.ativo = not empresa.ativo
    empresa.save()
    
    estado = "ativada" if empresa.ativo else "suspensa/bloqueada"
    return {
        "sucesso": True,
        "ativo": empresa.ativo,
        "mensagem": f"A loja '{empresa.nome}' foi {estado} com sucesso!"
    }

@api.put("/saas/empresas/{empresa_id}", auth=auth_bearer, tags=["SaaS Admin"])
def editar_empresa_saas(request, empresa_id: int, data: EditarEmpresaSaaSSchema):
    user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not is_usuario_superadmin(user):
        return api.create_response(request, {"erro": "Acesso negado: apenas o SuperAdmin pode editar empresas."}, status=403)
        
    try:
        empresa = get_object_or_404(Empresa, id=empresa_id)
        
        if data.nome_empresa is not None and data.nome_empresa.strip():
            empresa.nome = data.nome_empresa.strip()
        if data.telefone_dono is not None and data.telefone_dono.strip():
            empresa.telefone_dono = data.telefone_dono.strip()
        if data.endereco is not None:
            empresa.endereco = data.endereco.strip()
        if data.plano is not None:
            empresa.plano = data.plano
        if data.max_usuarios is not None and data.max_usuarios > 0:
            empresa.max_usuarios = data.max_usuarios
        if data.ativo is not None:
            empresa.ativo = data.ativo
            
        # Extensão ou Definição do período de teste
        if data.dias_teste is not None and data.dias_teste > 0:
            empresa.dias_teste = int(data.dias_teste)
            empresa.data_expiracao_teste = timezone.now().date() + timedelta(days=int(data.dias_teste))
            empresa.plano = 'TESTE'
            empresa.ativo = True
        elif data.adicionar_dias_teste is not None and data.adicionar_dias_teste > 0:
            hoje = timezone.now().date()
            base = empresa.data_expiracao_teste or hoje
            if base < hoje:
                base = hoje
            empresa.data_expiracao_teste = base + timedelta(days=int(data.adicionar_dias_teste))
            empresa.dias_teste = (empresa.dias_teste or 0) + int(data.adicionar_dias_teste)
            empresa.plano = 'TESTE'
            empresa.ativo = True

        empresa.save()
        return {
            "sucesso": True,
            "mensagem": f"Dados da loja '{empresa.nome}' atualizados com sucesso (prazo de teste: {empresa.dias_teste} dias até {empresa.data_expiracao_teste.strftime('%d/%m/%Y') if empresa.data_expiracao_teste else 'indefinido'})!"
        }
    except Exception as e:
        logger.error(f"Erro ao editar empresa SaaS {empresa_id}: {e}", exc_info=True)
        return api.create_response(request, {"erro": f"Erro interno ao atualizar loja: {str(e)}"}, status=500)

# -------------------------------------------------------------
# ROTAS: INSTAGRAM & SOCIAL COMMERCE (Meta Messaging API)
# -------------------------------------------------------------

class InstagramConfigSchema(Schema):
    instagram_ativo: bool = False
    instagram_username: Optional[str] = ""
    instagram_page_id: Optional[str] = ""
    instagram_access_token: Optional[str] = ""
    instagram_webhook_verify_token: Optional[str] = "kumbu_insta_verify_2026"
    instagram_saudacao: Optional[str] = ""
    instagram_instrucoes_pagamento: Optional[str] = ""

class InstagramSimulacaoSchema(Schema):
    mensagem: str

def processar_mensagem_instagram(empresa: Empresa, texto: str) -> str:
    texto_raw = (texto or "").strip()
    texto_clean = texto_raw.lower()

    # 1. Saudação genérica
    palavras_saudacao = ['ola', 'olá', 'oi', 'boa tarde', 'bom dia', 'boa noite', 'opa', 'hey', 'tudo bem', 'ola boa tarde', 'ola bom dia']
    eh_saudacao = any(texto_clean == s or texto_clean.startswith(s + " ") for s in palavras_saudacao) and len(texto_clean.split()) <= 4

    if eh_saudacao:
        saudacao = empresa.instagram_saudacao or f"Olá! Bem-vindo(a) à {empresa.nome}."
        return (
            f"✨ {saudacao}\n\n"
            f"🛍️ *Consulta Rápida de Catálogo & Stock:*\n"
            f"Diga o nome do artigo que procura (ex: *'quanto custa o brinco'*, *'tem anel dourado?'* ou *'preço'*).\n\n"
            f"💳 {empresa.instagram_instrucoes_pagamento or 'Aceitamos pagamentos por Multicaixa Express.'}"
        )

    # 2. Informações de pagamento / Express / IBAN
    palavras_pagamento = ['express', 'pagamento', 'iban', 'como pagar', 'conta', 'coordenadas', 'dados bancarios', 'comprovativo', 'talao', 'talão']
    if any(p in texto_clean for p in palavras_pagamento):
        return (
            f"💳 *PAGAMENTO & RESERVA - {empresa.nome}*\n\n"
            f"{empresa.instagram_instrucoes_pagamento or 'Envie o valor por Multicaixa Express e anexe o talão aqui no Direct.'}\n\n"
            f"📱 WhatsApp da Loja: {empresa.telefone_dono}\n"
            f"📦 Assim que enviar o comprovativo, reservamos de imediato o seu produto no balcão!"
        )

    # 3. Limpeza de termos para identificar artigos
    stopwords = [
        'quanto custa', 'qual o preco', 'qual o preço', 'qual o valor', 'preco', 'preço',
        'valor', 'tem', 'ainda tem', 'ha', 'há', 'esta disponivel', 'está disponível',
        'disponivel', 'voces tem', 'vcs tem', 'queria saber', 'pf', 'por favor', 'gostaria de',
        'brinco de', 'colar de', 'anel de', 'o', 'a', 'os', 'as', 'um', 'uma', 'uns', 'umas', 'de', 'do', 'da'
    ]
    termo_busca = texto_clean
    for sw in stopwords:
        termo_busca = termo_busca.replace(sw, ' ')
    termo_busca = ' '.join(termo_busca.split())

    # Se a pergunta era genérica como "preço" ou "catálogo"
    if not termo_busca:
        produtos_destaque = Produto.objects.filter(empresa=empresa, ativo=True).order_by('-stock_atual')[:4]
        if not produtos_destaque.exists():
            return f"Olá! Ainda não temos artigos disponíveis de momento na loja {empresa.nome}. Para falar com a equipa: {empresa.telefone_dono}."
        
        lista = "\n".join([f"• *{p.nome}* — {formatar_moeda(p.preco_venda)} ({p.stock_atual} un em stock)" for p in produtos_destaque])
        return (
            f"✨ *Artigos em Destaque no Balcão:*\n\n"
            f"{lista}\n\n"
            f"Qual deles gostaria de reservar? {empresa.instagram_instrucoes_pagamento or ''}"
        )

    # 4. Pesquisar produtos na base da empresa
    palavras = [p for p in termo_busca.split() if len(p) >= 2]
    q_filter = models.Q()
    for pal in palavras:
        q_filter |= models.Q(nome__icontains=pal) | models.Q(categoria__nome__icontains=pal)
    
    produtos = Produto.objects.filter(models.Q(empresa=empresa, ativo=True) & q_filter).distinct()[:5]

    if not produtos.exists():
        produtos_populares = Produto.objects.filter(empresa=empresa, ativo=True).order_by('-stock_atual')[:3]
        sugestoes = "\n".join([f"• {p.nome} ({formatar_moeda(p.preco_venda)})" for p in produtos_populares])
        return (
            f"🔍 Não encontramos artigos correspondentes a *'{termo_busca}'* no nosso stock atual.\n\n"
            f"💡 *Sugestões disponíveis na loja:*\n{sugestoes}\n\n"
            f"Deseja falar diretamente com a nossa equipa? WhatsApp: {empresa.telefone_dono}"
        )

    # 5. Formatar resposta de sucesso com preço em Kwanzas e stock atual
    respostas = []
    for prod in produtos:
        if prod.stock_atual > 0:
            status_stock = f"✅ *Disponível em Loja!* ({prod.stock_atual} un restantes)"
        else:
            status_stock = "⚠️ *Esgotado de momento no balcão*"
            
        respostas.append(
            f"💍 *{prod.nome}*\n"
            f"💵 Preço: *{formatar_moeda(prod.preco_venda)}*\n"
            f"📦 Stock: {status_stock}"
        )

    produtos_texto = "\n\n".join(respostas)
    return (
        f"{produtos_texto}\n\n"
        f"💳 *Para Encomendar / Reservar:*\n"
        f"{empresa.instagram_instrucoes_pagamento or 'Pagamento por Multicaixa Express. Envie o comprovativo aqui.'}\n"
        f"📍 Loja: {empresa.endereco or 'Luanda, Angola'}"
    )

@api.get("/instagram/config", auth=auth_bearer, tags=["Instagram / Social Commerce"])
def obter_config_instagram(request):
    empresa, user = get_empresa_and_user_from_request(request)
    perfil = getattr(request, 'auth_perfil', None)
    if perfil and perfil.cargo != 'DONO' and not user.is_superuser:
        return api.create_response(request, {"erro": "Apenas o dono da loja tem acesso à configuração do Instagram."}, status=403)
        
    return {
        "instagram_ativo": bool(empresa.instagram_ativo),
        "instagram_username": empresa.instagram_username or "",
        "instagram_page_id": empresa.instagram_page_id or "",
        "instagram_access_token": empresa.instagram_access_token or "",
        "instagram_webhook_verify_token": empresa.instagram_webhook_verify_token or "kumbu_insta_verify_2026",
        "instagram_saudacao": empresa.instagram_saudacao or f"Olá! Bem-vindo(a) à {empresa.nome}. Como posso ajudar?",
        "instagram_instrucoes_pagamento": empresa.instagram_instrucoes_pagamento or f"Para reservar o seu artigo, faça pagamento por Multicaixa Express para o contacto {empresa.telefone_dono} e envie o comprovativo aqui.",
        "webhook_url": "https://kumbucontrol-api.onrender.com/api/webhooks/instagram",
        "total_produtos_conectados": Produto.objects.filter(empresa=empresa, ativo=True).count()
    }

@api.post("/instagram/config", auth=auth_bearer, tags=["Instagram / Social Commerce"])
def salvar_config_instagram(request, data: InstagramConfigSchema):
    empresa, user = get_empresa_and_user_from_request(request)
    perfil = getattr(request, 'auth_perfil', None)
    if perfil and perfil.cargo != 'DONO' and not user.is_superuser:
        return api.create_response(request, {"erro": "Apenas o dono da loja pode alterar configurações do Instagram."}, status=403)
    
    empresa.instagram_ativo = data.instagram_ativo
    if data.instagram_username is not None:
        empresa.instagram_username = data.instagram_username.strip()
    if data.instagram_page_id is not None:
        empresa.instagram_page_id = data.instagram_page_id.strip()
    if data.instagram_access_token is not None:
        empresa.instagram_access_token = data.instagram_access_token.strip()
    if data.instagram_webhook_verify_token is not None and data.instagram_webhook_verify_token.strip():
        empresa.instagram_webhook_verify_token = data.instagram_webhook_verify_token.strip()
    if data.instagram_saudacao is not None:
        empresa.instagram_saudacao = data.instagram_saudacao.strip()
    if data.instagram_instrucoes_pagamento is not None:
        empresa.instagram_instrucoes_pagamento = data.instagram_instrucoes_pagamento.strip()
        
    empresa.save()
    return {
        "sucesso": True,
        "mensagem": "Configurações do Instagram & Vendas Online salvas com sucesso!"
    }

@api.post("/instagram/simular", auth=auth_bearer, tags=["Instagram / Social Commerce"])
def simular_atendimento_instagram(request, data: InstagramSimulacaoSchema):
    empresa, user = get_empresa_and_user_from_request(request)
    resposta = processar_mensagem_instagram(empresa, data.mensagem)
    return {
        "sucesso": True,
        "pergunta_cliente": data.mensagem,
        "resposta_bot": resposta,
        "empresa_nome": empresa.nome
    }

@api.get("/webhooks/instagram", tags=["Instagram / Social Commerce"])
def meta_webhook_verification(request):
    """Handshake da Meta para validação do Webhook"""
    hub_mode = request.GET.get('hub.mode')
    hub_token = request.GET.get('hub.verify_token')
    hub_challenge = request.GET.get('hub.challenge')
    
    tokens_aceitos = ['kumbu_insta_verify_2026', 'kumbucontrol_webhook_2026']
    from django.http import HttpResponse
    if hub_mode == 'subscribe' and hub_token in tokens_aceitos:
        return HttpResponse(hub_challenge, content_type="text/plain", status=200)
    
    if hub_mode == 'subscribe' and Empresa.objects.filter(instagram_webhook_verify_token=hub_token).exists():
        return HttpResponse(hub_challenge, content_type="text/plain", status=200)
        
    return api.create_response(request, {"erro": "Token de verificação inválido."}, status=403)

@api.post("/webhooks/instagram", tags=["Instagram / Social Commerce"])
def meta_webhook_receiver(request):
    """Recepção de eventos de mensagens do Instagram Direct"""
    try:
        import json
        payload = json.loads(request.body.decode('utf-8'))
        
        for entry in payload.get('entry', []):
            page_id = str(entry.get('id', ''))
            empresa = Empresa.objects.filter(instagram_page_id=page_id, instagram_ativo=True).first()
            if not empresa:
                empresa = Empresa.objects.filter(instagram_ativo=True).first()
            if not empresa:
                continue

            for messaging_event in entry.get('messaging', []):
                sender_id = messaging_event.get('sender', {}).get('id')
                message = messaging_event.get('message', {})
                text = message.get('text')
                
                if message.get('is_echo'):
                    continue
                    
                if sender_id and text:
                    resposta_texto = processar_mensagem_instagram(empresa, text)
                    
                    if empresa.instagram_access_token:
                        try:
                            import requests
                            meta_url = "https://graph.facebook.com/v19.0/me/messages"
                            headers = {"Authorization": f"Bearer {empresa.instagram_access_token}"}
                            body = {
                                "recipient": {"id": sender_id},
                                "message": {"text": resposta_texto}
                            }
                            requests.post(meta_url, json=body, headers=headers, timeout=5)
                        except Exception as meta_err:
                            logger.error(f"Erro ao enviar resposta via Meta Graph API: {meta_err}")
                            
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"Erro no webhook do Instagram: {e}", exc_info=True)
        return {"status": "error", "detalhe": str(e)}
