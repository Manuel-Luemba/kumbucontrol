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

from apps.empresas.models import Empresa, PerfilUsuario, PagamentoMensalidade
from apps.inventario.models import Categoria, Produto, MovimentoStock
from apps.vendas.models import SessaoCaixa, Venda, ItemVenda, SangriaCaixa, ContaFiado, DespesaFixa
from apps.notificacoes.whatsapp import notificar_fecho_cego, notificar_venda_cancelada, notificar_sangria, formatar_moeda
from core.auth import AuthBearer, gerar_token_jwt

auth_bearer = AuthBearer()

api = NinjaAPI(
    title="KumbuControl API",
    version="3.3.0",
    description="Sistema Multi-tenant de Controlo de Caixa, Anti-Roubo, Gestão de Stock e Social Commerce para Angola"
)

@api.get("/health", tags=["Sistema"])
def health_check(request):
    return {
        "status": "online",
        "versao": "3.3.0",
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
    preco_promocional: Optional[float] = None
    preco_custo: float
    stock_atual: int
    stock_minimo: int
    codigo_barras: Optional[str] = None
    imagem_url: Optional[str] = None
    video_url: Optional[str] = None
    destaque_vitrine: bool = False
    categoria_id: Optional[int] = None
    categoria_nome: Optional[str] = None

class CriarProdutoSchema(Schema):
    nome: str
    preco_venda: float
    preco_promocional: Optional[float] = None
    preco_custo: Optional[float] = 0.0
    stock_atual: int
    stock_minimo: Optional[int] = 5
    codigo_barras: Optional[str] = None
    imagem_url: Optional[str] = None
    video_url: Optional[str] = None
    destaque_vitrine: Optional[bool] = False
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
    preco_promocional: Optional[float] = None
    preco_custo: Optional[float] = None
    stock_minimo: Optional[int] = None
    codigo_barras: Optional[str] = None
    imagem_url: Optional[str] = None
    video_url: Optional[str] = None
    destaque_vitrine: Optional[bool] = None
    categoria_id: Optional[int] = None
    ativo: Optional[bool] = None

class CriarVendaSchema(Schema):
    forma_pagamento: str  # DINHEIRO, TPA, EXPRESS, TRANSFERENCIA, MISTO
    itens: List[ItemVendaIn]
    desconto: Optional[float] = 0.0
    valor_dinheiro: Optional[float] = 0.0
    valor_tpa: Optional[float] = 0.0
    valor_entregue: Optional[float] = 0.0
    troco: Optional[float] = 0.0
    cliente_nome: Optional[str] = None
    cliente_telefone: Optional[str] = None
    canal_venda: Optional[str] = "BALCAO"
    tipo_entrega: Optional[str] = "BALCAO"
    taxa_entrega: Optional[float] = 0.0
    endereco_entrega: Optional[str] = None

class CancelarVendaSchema(Schema):
    motivo: str

class VendaOut(Schema):
    id: int
    sessao_id: int
    operador: str
    total: float
    desconto: float = 0.0
    forma_pagamento: str
    valor_dinheiro: float = 0.0
    valor_tpa: float = 0.0
    valor_entregue: float = 0.0
    troco: float = 0.0
    status: str
    motivo_cancelamento: Optional[str] = None
    cliente_nome: Optional[str] = None
    cliente_telefone: Optional[str] = None
    canal_venda: str = "BALCAO"
    tipo_entrega: str = "BALCAO"
    taxa_entrega: float = 0.0
    endereco_entrega: Optional[str] = None
    estado_entrega: str = "NAO_APLICAVEL"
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
        "desconto": float(getattr(v, 'desconto', 0) or 0),
        "forma_pagamento": v.forma_pagamento,
        "valor_dinheiro": float(v.valor_dinheiro or 0),
        "valor_tpa": float(v.valor_tpa or 0),
        "valor_entregue": float(v.valor_entregue or 0),
        "troco": float(v.troco or 0),
        "status": v.status,
        "motivo_cancelamento": v.motivo_cancelamento,
        "cliente_nome": v.cliente_nome,
        "cliente_telefone": v.cliente_telefone,
        "canal_venda": getattr(v, 'canal_venda', 'BALCAO') or 'BALCAO',
        "tipo_entrega": getattr(v, 'tipo_entrega', 'BALCAO') or 'BALCAO',
        "taxa_entrega": float(getattr(v, 'taxa_entrega', 0) or 0),
        "endereco_entrega": getattr(v, 'endereco_entrega', None),
        "estado_entrega": getattr(v, 'estado_entrega', 'NAO_APLICAVEL') or 'NAO_APLICAVEL',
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
    
    # Se for utilizador normal, validar empresa (suspensão ou teste expirado)
    if perfil and not user.is_superuser:
        if not perfil.empresa.ativo:
            return api.create_response(
                request, 
                {
                    "erro": f"A conta da loja '{perfil.empresa.nome}' está temporariamente suspensa. Contacte o suporte KumbuControl para reativar.",
                    "codigo": "CONTA_SUSPENSA",
                    "empresa_nome": perfil.empresa.nome
                }, 
                status=403
            )
        if perfil.empresa.teste_expirado:
            return api.create_response(
                request,
                {
                    "erro": f"O período de teste gratuito da loja '{perfil.empresa.nome}' expirou em {perfil.empresa.data_expiracao_teste.strftime('%d/%m/%Y')}. Renove o seu plano para continuar a vender.",
                    "codigo": "CONTA_EXPIRADA",
                    "empresa_nome": perfil.empresa.nome
                },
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

class RegistarLojaPublicaSchema(Schema):
    nome_empresa: str
    nome_dono: str
    telefone_dono: str
    endereco: Optional[str] = "Luanda, Angola"
    instagram_username: Optional[str] = ""
    username_dono: str
    password_dono: str

@api.post("/auth/registar-loja", tags=["Autenticação"])
def registar_loja_publica(request, data: RegistarLojaPublicaSchema):
    """Auto-registo público (Self-Service): o comerciante cria a sua loja com 14 dias grátis e entra de imediato"""
    try:
        nome_emp = (data.nome_empresa or "").strip()
        nome_dono = (data.nome_dono or "").strip()
        tel_dono = (data.telefone_dono or "").strip()
        username_clean = (data.username_dono or "").strip().lower()
        password_clean = (data.password_dono or "").strip()

        if len(nome_emp) < 2:
            return api.create_response(request, {"erro": "Informe o nome da sua loja ou negócio."}, status=400)
        if len(tel_dono) < 6:
            return api.create_response(request, {"erro": "Informe o seu número de WhatsApp válido."}, status=400)
        if len(username_clean) < 3 or " " in username_clean:
            return api.create_response(request, {"erro": "O nome de utilizador deve ter pelo menos 3 caracteres e sem espaços."}, status=400)
        if len(password_clean) < 4:
            return api.create_response(request, {"erro": "A palavra-passe deve ter pelo menos 4 caracteres."}, status=400)
        if User.objects.filter(username__iexact=username_clean).exists():
            return api.create_response(request, {"erro": f"O utilizador '{username_clean}' já está em uso. Escolha outro."}, status=400)

        hoje = timezone.now().date()
        dias_teste_padrao = 14
        insta_limpo = (data.instagram_username or "").strip().lstrip("@")

        with transaction.atomic():
            empresa = Empresa.objects.create(
                nome=nome_emp,
                telefone_dono=tel_dono,
                endereco=(data.endereco or "Luanda, Angola").strip(),
                instagram_username=insta_limpo or None,
                plano="TESTE",
                dias_teste=dias_teste_padrao,
                data_expiracao_teste=hoje + timedelta(days=dias_teste_padrao),
                max_usuarios=2,
                ativo=True,
                catalogo_publico_ativo=True
            )
            user_dono = User.objects.create_user(
                username=username_clean,
                first_name=nome_dono or username_clean,
                password=password_clean
            )
            PerfilUsuario.objects.create(
                user=user_dono,
                empresa=empresa,
                cargo="DONO",
                telefone=tel_dono
            )
            for cat_nome in ["Destaques", "Geral", "Promoções"]:
                Categoria.objects.get_or_create(empresa=empresa, nome=cat_nome)

        token = gerar_token_jwt(user_dono)
        logger.info(f"[SELF-SERVICE] Nova loja registada: {empresa.nome} (@{user_dono.username} - {tel_dono})")

        return {
            "sucesso": True,
            "token": token,
            "mensagem": f"Bem-vindo ao KumbuControl! A loja '{empresa.nome}' foi criada com {dias_teste_padrao} dias de teste grátis!",
            "usuario": {
                "id": user_dono.id,
                "username": user_dono.username,
                "first_name": user_dono.first_name,
                "last_name": "",
                "is_superuser": False,
                "cargo": "DONO",
                "empresa_id": empresa.id,
                "empresa_nome": empresa.nome,
                "telefone_dono": empresa.telefone_dono,
                "plano": f"TESTE ({dias_teste_padrao} dias restantes)",
                "max_usuarios": empresa.max_usuarios,
                "total_usuarios": 1
            }
        }
    except Exception as e:
        logger.error(f"Erro no auto-registo de loja: {e}", exc_info=True)
        return api.create_response(request, {"erro": "Não foi possível criar a conta neste momento. Tente novamente."}, status=500)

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
            "preco_promocional": float(p.preco_promocional) if p.preco_promocional else None,
            "preco_custo": float(p.preco_custo),
            "stock_atual": p.stock_atual,
            "stock_minimo": p.stock_minimo,
            "codigo_barras": p.codigo_barras,
            "imagem_url": p.imagem_url,
            "video_url": p.video_url,
            "destaque_vitrine": bool(p.destaque_vitrine),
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
            preco_promocional=Decimal(str(data.preco_promocional)) if (data.preco_promocional and data.preco_promocional > 0) else None,
            preco_custo=Decimal(str(data.preco_custo or 0)),
            stock_atual=data.stock_atual,
            stock_minimo=data.stock_minimo or 5,
            codigo_barras=data.codigo_barras.strip() if data.codigo_barras else None,
            imagem_url=data.imagem_url.strip() if data.imagem_url else None,
            video_url=data.video_url.strip() if data.video_url else None,
            destaque_vitrine=bool(data.destaque_vitrine)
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
    if data.preco_promocional is not None:
        produto.preco_promocional = Decimal(str(data.preco_promocional)) if data.preco_promocional > 0 else None
    if data.preco_custo is not None:
        produto.preco_custo = Decimal(str(data.preco_custo))
    if data.stock_minimo is not None:
        produto.stock_minimo = data.stock_minimo
    if data.codigo_barras is not None:
        produto.codigo_barras = data.codigo_barras.strip() or None
    if data.imagem_url is not None:
        produto.imagem_url = data.imagem_url.strip() or None
    if data.video_url is not None:
        produto.video_url = data.video_url.strip() or None
    if data.destaque_vitrine is not None:
        produto.destaque_vitrine = bool(data.destaque_vitrine)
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

            preco_efetivo = (
                produto.preco_promocional
                if (produto.preco_promocional and produto.preco_promocional > 0 and produto.preco_promocional < produto.preco_venda)
                else produto.preco_venda
            )
            subtotal = preco_efetivo * item_in.quantidade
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
                "preco_unitario": preco_efetivo,
                "subtotal": subtotal
            })

        # 2. Aplicar desconto global (se informado) e somar taxa de entrega (se Delivery)
        desconto_val = max(Decimal('0.00'), Decimal(str(data.desconto or 0)))
        if desconto_val > total_venda:
            desconto_val = total_venda
        total_venda = max(Decimal('0.00'), total_venda - desconto_val)

        tipo_entrega_val = (data.tipo_entrega or "BALCAO").upper()
        taxa_entrega_val = Decimal(str(data.taxa_entrega or 0)) if tipo_entrega_val == "DELIVERY" else Decimal('0.00')
        if taxa_entrega_val > 0:
            total_venda += taxa_entrega_val

        # 3. Criar a Venda com Suporte a Pagamento Misto e Troco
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
            desconto=desconto_val,
            forma_pagamento=data.forma_pagamento,
            valor_dinheiro=v_dinheiro,
            valor_tpa=v_tpa,
            valor_entregue=v_entregue,
            troco=v_troco,
            cliente_nome=data.cliente_nome,
            cliente_telefone=data.cliente_telefone,
            canal_venda=(data.canal_venda or "BALCAO").upper(),
            tipo_entrega=tipo_entrega_val,
            taxa_entrega=taxa_entrega_val,
            endereco_entrega=(data.endereco_entrega or "").strip() or None,
            estado_entrega="PENDENTE" if tipo_entrega_val == "DELIVERY" else "NAO_APLICAVEL",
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
def obter_resumo_dono(request, periodo: str = "hoje"):
    empresa, user = get_empresa_and_user_from_request(request)
    
    # Apenas Donos ou SuperAdmin podem ver lucros e resumos financeiros
    perfil = getattr(request, 'auth_perfil', None)
    if perfil and perfil.cargo == 'OPERADOR' and not user.is_superuser:
        return api.create_response(request, {"erro": "Acesso restrito ao Dono da loja."}, status=403)

    # Garantir que a empresa tenha slug gerado para o Catálogo Online
    if not empresa.slug:
        empresa.save()

    hoje = timezone.now().date()
    periodo_clean = (periodo or "hoje").lower()
    if periodo_clean == "ontem":
        data_inicio = hoje - timedelta(days=1)
        data_fim = hoje - timedelta(days=1)
        dias_grafico = 7
    elif periodo_clean == "7dias":
        data_inicio = hoje - timedelta(days=6)
        data_fim = hoje
        dias_grafico = 7
    elif periodo_clean == "30dias":
        data_inicio = hoje - timedelta(days=29)
        data_fim = hoje
        dias_grafico = 14
    elif periodo_clean == "mes":
        data_inicio = hoje.replace(day=1)
        data_fim = hoje
        dias_grafico = min(14, max(7, hoje.day))
    else:
        periodo_clean = "hoje"
        data_inicio = hoje
        data_fim = hoje
        dias_grafico = 7

    vendas_periodo = Venda.objects.filter(
        empresa=empresa,
        data_hora__date__gte=data_inicio,
        data_hora__date__lte=data_fim
    ).prefetch_related("itens__produto").order_by("-data_hora")
    vendas_concluidas = [v for v in vendas_periodo if v.status == 'CONCLUIDA']

    total_faturado_hoje = sum(v.total for v in vendas_concluidas)

    # Discriminação por forma de pagamento e canal de venda
    formas_resumo = {"DINHEIRO": 0.0, "TPA": 0.0, "EXPRESS": 0.0, "TRANSFERENCIA": 0.0, "MISTO": 0.0}
    canais_resumo = {"BALCAO": 0.0, "INSTAGRAM": 0.0, "WHATSAPP": 0.0, "CATALOGO": 0.0}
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
        
        canal = getattr(v, 'canal_venda', 'BALCAO') or 'BALCAO'
        canais_resumo[canal] = canais_resumo.get(canal, 0.0) + float(v.total)

    # Calcular lucro bruto estimado e agrupar "O QUE SE VENDEU"
    lucro_estimado = Decimal('0.00')
    itens_vendidos_dict = defaultdict(lambda: {"nome": "", "quantidade": 0, "total_kz": 0.0, "categoria": "Geral"})

    for v in vendas_concluidas:
        for it in v.itens.all():
            custo_unit = it.produto.preco_custo if it.produto else Decimal('0.00')
            lucro_estimado += (it.preco_unitario - custo_unit) * it.quantidade
            dados = itens_vendidos_dict[it.nome_produto]
            dados["nome"] = it.nome_produto
            dados["quantidade"] += it.quantidade
            dados["total_kz"] += float(it.subtotal)
            if it.produto and it.produto.categoria:
                dados["categoria"] = it.produto.categoria.nome

    produtos_mais_vendidos = sorted(itens_vendidos_dict.values(), key=lambda x: x["quantidade"], reverse=True)

    sangrias_periodo = SangriaCaixa.objects.filter(
        empresa=empresa,
        data_hora__date__gte=data_inicio,
        data_hora__date__lte=data_fim
    )
    total_sangrias_hoje = sum(s.valor for s in sangrias_periodo)

    despesas_periodo = DespesaFixa.objects.filter(
        empresa=empresa,
        data_despesa__gte=data_inicio,
        data_despesa__lte=data_fim
    )
    total_despesas_fixas = sum(d.valor for d in despesas_periodo)
    lucro_liquido = lucro_estimado - total_despesas_fixas

    # Fiados em aberto
    fiados_abertos = ContaFiado.objects.filter(empresa=empresa, status='ABERTO')
    total_fiado_aberto = sum(f.valor_restante for f in fiados_abertos)

    # Série diária para o gráfico de barras
    inicio_graf = hoje - timedelta(days=dias_grafico - 1)
    vendas_graf = Venda.objects.filter(
        empresa=empresa,
        status='CONCLUIDA',
        data_hora__date__gte=inicio_graf,
        data_hora__date__lte=hoje
    ).prefetch_related("itens__produto")

    mapa_dias = {}
    for i in range(dias_grafico):
        dia = inicio_graf + timedelta(days=i)
        mapa_dias[dia] = {"data": dia.strftime("%d/%m"), "total": 0.0, "lucro": 0.0, "vendas": 0}

    for v in vendas_graf:
        d = v.data_hora.date()
        if d in mapa_dias:
            mapa_dias[d]["total"] += float(v.total)
            mapa_dias[d]["vendas"] += 1
            for it in v.itens.all():
                custo_u = it.produto.preco_custo if it.produto else Decimal('0.00')
                mapa_dias[d]["lucro"] += float((it.preco_unitario - custo_u) * it.quantidade)

    serie_diaria = list(mapa_dias.values())

    # Produtos com stock parado (sem vendas nos últimos 30 dias e stock > 0)
    ha_30_dias = hoje - timedelta(days=30)
    ids_vendidos_30d = set(
        ItemVenda.objects.filter(
            venda__empresa=empresa,
            venda__status='CONCLUIDA',
            venda__data_hora__date__gte=ha_30_dias
        ).values_list('produto_id', flat=True)
    )
    produtos_parados = Produto.objects.filter(
        empresa=empresa,
        ativo=True,
        stock_atual__gt=0
    ).exclude(id__in=ids_vendidos_30d).select_related("categoria")[:8]

    produtos_criticos = Produto.objects.filter(
        empresa=empresa,
        ativo=True,
        stock_atual__lte=models.F('stock_minimo')
    )

    fechos_recentes = SessaoCaixa.objects.filter(
        empresa=empresa,
        status='FECHADO'
    ).order_by("-data_fecho")[:8]

    entregas_pendentes = Venda.objects.filter(
        empresa=empresa,
        status='CONCLUIDA',
        tipo_entrega='DELIVERY'
    ).exclude(estado_entrega='ENTREGUE').count()

    return {
        "empresa": empresa.nome,
        "empresa_slug": empresa.slug,
        "catalogo_publico_ativo": bool(empresa.catalogo_publico_ativo),
        "telefone_dono": empresa.telefone_dono,
        "plano": empresa.get_plano_display(),
        "periodo": periodo_clean,
        "max_usuarios": empresa.max_usuarios,
        "total_usuarios": empresa.usuarios.count(),
        "total_faturado_hoje": float(total_faturado_hoje),
        "total_vendas_hoje": len(vendas_concluidas),
        "total_vendas_canceladas_hoje": len([v for v in vendas_periodo if v.status == 'CANCELADA']),
        "lucro_estimado_hoje": float(lucro_estimado),
        "total_despesas_fixas": float(total_despesas_fixas),
        "lucro_liquido": float(lucro_liquido),
        "total_fiado_aberto": float(total_fiado_aberto),
        "entregas_pendentes": entregas_pendentes,
        "total_sangrias_hoje": float(total_sangrias_hoje),
        "formas_pagamento_hoje": formas_resumo,
        "canais_venda": canais_resumo,
        "serie_diaria": serie_diaria,
        "produtos_mais_vendidos_hoje": produtos_mais_vendidos,
        "produtos_parados": [
            {
                "id": p.id,
                "nome": p.nome,
                "stock_atual": p.stock_atual,
                "capital_empatado": float(p.preco_custo * p.stock_atual),
                "categoria_nome": p.categoria.nome if p.categoria else "Geral"
            }
            for p in produtos_parados
        ],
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
        "vendas_recentes": [serializar_venda(v) for v in vendas_periodo[:20]],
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
    instagram_username: Optional[str] = ""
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
    instagram_username: Optional[str] = None
    slug: Optional[str] = None
    valor_mensalidade: Optional[float] = None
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
    
    empresas = Empresa.objects.prefetch_related('usuarios__user', 'vendas', 'pagamentos_saas').all().order_by('-id')
    resultado = []
    hoje = timezone.now().date()
    
    for emp in empresas:
        if not emp.slug:
            emp.save()
        dono_perfil = emp.usuarios.filter(cargo='DONO').select_related('user').first()
        vendas_concluidas = emp.vendas.filter(status='CONCLUIDA')
        faturado_total = sum(v.total for v in vendas_concluidas)
        total_pago_saas = sum(p.valor for p in emp.pagamentos_saas.all())

        # Último acesso mais recente entre todos os utilizadores da loja
        acessos = [u.ultimo_acesso for u in emp.usuarios.all() if u.ultimo_acesso]
        ultimo_acesso_dt = max(acessos) if acessos else None

        # Calcular dias para vencer (teste ou renovação)
        data_ref = emp.data_expiracao_teste if emp.plano == 'TESTE' else emp.data_proxima_renovacao
        dias_para_vencer = (data_ref - hoje).days if data_ref else None
        vence_em_breve = dias_para_vencer is not None and dias_para_vencer <= 5
        
        resultado.append({
            "id": emp.id,
            "nome": emp.nome,
            "slug": emp.slug,
            "instagram_username": emp.instagram_username or "",
            "telefone_dono": emp.telefone_dono,
            "endereco": emp.endereco or "",
            "plano": emp.plano,
            "plano_display": emp.get_plano_display(),
            "valor_mensalidade": float(emp.valor_mensalidade or 15000),
            "data_proxima_renovacao": emp.data_proxima_renovacao.strftime("%d/%m/%Y") if emp.data_proxima_renovacao else None,
            "total_pago_saas": float(total_pago_saas),
            "dias_teste": emp.dias_teste,
            "data_expiracao_teste": emp.data_expiracao_teste.strftime("%d/%m/%Y") if emp.data_expiracao_teste else None,
            "dias_restantes_teste": emp.dias_restantes_teste,
            "teste_expirado": emp.teste_expirado,
            "dias_para_vencer": dias_para_vencer,
            "vence_em_breve": vence_em_breve,
            "ultimo_acesso": ultimo_acesso_dt.strftime("%d/%m/%Y %H:%M") if ultimo_acesso_dt else None,
            "max_usuarios": emp.max_usuarios,
            "total_usuarios": emp.usuarios.count(),
            "ativo": emp.ativo,
            "created_at": emp.created_at.strftime("%d/%m/%Y"),
            "dono_user_id": dono_perfil.user.id if dono_perfil else None,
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
            insta_limpo = (data.instagram_username or "").strip().lstrip("@")
            empresa = Empresa.objects.create(
                nome=nome_emp,
                telefone_dono=(data.telefone_dono or "").strip(),
                endereco=(data.endereco or "").strip(),
                instagram_username=insta_limpo or None,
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
        if data.instagram_username is not None:
            empresa.instagram_username = data.instagram_username.strip().lstrip("@") or None
        if data.slug is not None and data.slug.strip():
            from django.utils.text import slugify
            novo_slug = slugify(data.slug.strip())
            if novo_slug and not Empresa.objects.filter(slug=novo_slug).exclude(id=empresa.id).exists():
                empresa.slug = novo_slug
        if data.valor_mensalidade is not None and data.valor_mensalidade > 0:
            empresa.valor_mensalidade = Decimal(str(data.valor_mensalidade))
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


# -------------------------------------------------------------
# ROTAS: CATÁLOGO ONLINE PÚBLICO (LINK NA BIO - SEM AUTH)
# -------------------------------------------------------------

@api.get("/marketplace", tags=["Catálogo Público"])
def listar_marketplace_publico(request):
    """Vitrine pública da página inicial: lista APENAS produtos explicitamente marcados com destaque_vitrine=True"""
    empresas = Empresa.objects.filter(ativo=True, catalogo_publico_ativo=True).order_by("-id")
    lojas_out = []
    empresas_ids = []

    for emp in empresas:
        if not emp.slug:
            emp.save()
        total_destaques = Produto.objects.filter(
            empresa=emp,
            ativo=True,
            stock_atual__gt=0,
            destaque_vitrine=True
        ).count()
        if total_destaques > 0:
            empresas_ids.append(emp.id)
            lojas_out.append({
                "id": emp.id,
                "nome": emp.nome,
                "slug": emp.slug,
                "endereco": emp.endereco or "Luanda, Angola",
                "instagram_username": emp.instagram_username or "",
                "telefone_whatsapp": emp.telefone_dono or "",
                "total_produtos": total_destaques
            })

    # Apenas produtos explicitamente anunciados para a vitrine principal (opt-in)
    produtos_qs = Produto.objects.filter(
        empresa_id__in=empresas_ids,
        ativo=True,
        stock_atual__gt=0,
        destaque_vitrine=True
    ).select_related("empresa", "categoria").order_by("-id")[:60]

    # Ordenar colocando produtos com foto ou vídeo primeiro para a vitrine ficar linda
    produtos_ordenados = sorted(
        list(produtos_qs),
        key=lambda p: (1 if (p.video_url or p.imagem_url) else 0, p.id),
        reverse=True
    )[:24]

    return {
        "lojas": lojas_out,
        "produtos": [
            {
                "id": p.id,
                "nome": p.nome,
                "preco_venda": float(p.preco_venda),
                "preco_promocional": float(p.preco_promocional) if (p.preco_promocional and p.preco_promocional > 0 and p.preco_promocional < p.preco_venda) else None,
                "stock_atual": p.stock_atual,
                "imagem_url": p.imagem_url,
                "video_url": p.video_url,
                "categoria_nome": p.categoria.nome if p.categoria else "Geral",
                "loja_id": p.empresa.id,
                "loja_nome": p.empresa.nome,
                "loja_slug": p.empresa.slug,
                "loja_whatsapp": p.empresa.telefone_dono or "",
                "loja_endereco": p.empresa.endereco or "Luanda"
            }
            for p in produtos_ordenados
        ]
    }

@api.get("/catalogo/{slug}", tags=["Catálogo Público"])
def obter_catalogo_publico(request, slug: str):
    """Montra online pública da loja para partilhar na Bio do Instagram / WhatsApp"""
    slug_clean = (slug or "").strip().lower()
    empresa = Empresa.objects.filter(slug__iexact=slug_clean, ativo=True).first()
    if not empresa and slug_clean.isdigit():
        empresa = Empresa.objects.filter(id=int(slug_clean), ativo=True).first()
    if not empresa:
        return api.create_response(request, {"erro": "Loja não encontrada ou temporariamente indisponível."}, status=404)
    if not empresa.catalogo_publico_ativo:
        return api.create_response(request, {"erro": "O catálogo online desta loja está pausado no momento."}, status=403)

    produtos = Produto.objects.filter(empresa=empresa, ativo=True).select_related("categoria").order_by("-stock_atual", "nome")
    categorias = sorted(list(set(p.categoria.nome if p.categoria else "Geral" for p in produtos)))

    return {
        "loja": {
            "id": empresa.id,
            "nome": empresa.nome,
            "slug": empresa.slug,
            "telefone_whatsapp": empresa.telefone_dono,
            "endereco": empresa.endereco or "Luanda, Angola",
            "instagram_username": empresa.instagram_username or "",
            "saudacao": empresa.instagram_saudacao or f"Bem-vindo(a) ao catálogo oficial da {empresa.nome}!",
            "instrucoes_pagamento": empresa.instagram_instrucoes_pagamento or "Aceitamos Multicaixa Express, Transferência e pagamento na entrega."
        },
        "categorias": categorias,
        "produtos": [
            {
                "id": p.id,
                "nome": p.nome,
                "preco_venda": float(p.preco_venda),
                "preco_promocional": float(p.preco_promocional) if (p.preco_promocional and p.preco_promocional > 0 and p.preco_promocional < p.preco_venda) else None,
                "stock_atual": p.stock_atual,
                "disponivel": p.stock_atual > 0,
                "imagem_url": p.imagem_url,
                "video_url": p.video_url,
                "categoria_nome": p.categoria.nome if p.categoria else "Geral"
            }
            for p in produtos
        ]
    }


# -------------------------------------------------------------
# ROTAS: FIADO, SINAIS & RESERVAS (CONTA CORRENTE CLIENTES)
# -------------------------------------------------------------

class CriarFiadoSchema(Schema):
    cliente_nome: str
    cliente_telefone: Optional[str] = ""
    descricao_itens: str
    valor_total: float
    valor_pago: Optional[float] = 0.0
    data_limite: Optional[str] = None  # YYYY-MM-DD
    observacao: Optional[str] = ""

class PagarFiadoSchema(Schema):
    valor_recebido: float

@api.get("/fiados", auth=auth_bearer, tags=["Fiado / Sinais"])
def listar_fiados(request, status: Optional[str] = None):
    empresa, _ = get_empresa_and_user_from_request(request)
    qs = ContaFiado.objects.filter(empresa=empresa).select_related("operador")
    if status and status.upper() in ["ABERTO", "PAGO", "CANCELADO"]:
        qs = qs.filter(status=status.upper())

    return [
        {
            "id": f.id,
            "cliente_nome": f.cliente_nome,
            "cliente_telefone": f.cliente_telefone or "",
            "descricao_itens": f.descricao_itens,
            "valor_total": float(f.valor_total),
            "valor_pago": float(f.valor_pago),
            "valor_restante": float(f.valor_restante),
            "data_limite": f.data_limite.strftime("%d/%m/%Y") if f.data_limite else None,
            "status": f.status,
            "observacao": f.observacao or "",
            "operador": f.operador.username if f.operador else "Sistema",
            "created_at": f.created_at.strftime("%d/%m/%Y %H:%M")
        }
        for f in qs[:100]
    ]

@api.post("/fiados", auth=auth_bearer, tags=["Fiado / Sinais"])
def criar_fiado(request, data: CriarFiadoSchema):
    empresa, user = get_empresa_and_user_from_request(request)
    if not data.cliente_nome.strip() or not data.descricao_itens.strip():
        return api.create_response(request, {"erro": "Informe o nome do cliente e a descrição dos artigos."}, status=400)
    if data.valor_total <= 0:
        return api.create_response(request, {"erro": "O valor total deve ser maior que 0 Kz."}, status=400)

    v_total = Decimal(str(data.valor_total))
    v_pago = Decimal(str(data.valor_pago or 0))
    status_inicial = "PAGO" if v_pago >= v_total else "ABERTO"

    data_lim = None
    if data.data_limite:
        from datetime import date
        try:
            data_lim = date.fromisoformat(data.data_limite)
        except ValueError:
            data_lim = None

    fiado = ContaFiado.objects.create(
        empresa=empresa,
        operador=user,
        cliente_nome=data.cliente_nome.strip(),
        cliente_telefone=(data.cliente_telefone or "").strip(),
        descricao_itens=data.descricao_itens.strip(),
        valor_total=v_total,
        valor_pago=min(v_pago, v_total),
        data_limite=data_lim,
        status=status_inicial,
        observacao=(data.observacao or "").strip()
    )
    return {"sucesso": True, "id": fiado.id, "mensagem": f"Registo de '{fiado.cliente_nome}' salvo com sucesso!"}

@api.post("/fiados/{fiado_id}/pagar", auth=auth_bearer, tags=["Fiado / Sinais"])
def pagar_fiado(request, fiado_id: int, data: PagarFiadoSchema):
    empresa, _ = get_empresa_and_user_from_request(request)
    fiado = get_object_or_404(ContaFiado, id=fiado_id, empresa=empresa)
    if data.valor_recebido <= 0:
        return api.create_response(request, {"erro": "Informe um valor maior que 0 Kz."}, status=400)

    fiado.valor_pago += Decimal(str(data.valor_recebido))
    if fiado.valor_pago >= fiado.valor_total:
        fiado.valor_pago = fiado.valor_total
        fiado.status = "PAGO"
    fiado.save()
    return {
        "sucesso": True,
        "status": fiado.status,
        "valor_restante": float(fiado.valor_restante),
        "mensagem": f"Pagamento de {formatar_moeda(data.valor_recebido)} registado para {fiado.cliente_nome}!"
    }

@api.delete("/fiados/{fiado_id}", auth=auth_bearer, tags=["Fiado / Sinais"])
def eliminar_fiado(request, fiado_id: int):
    empresa, user = get_empresa_and_user_from_request(request)
    perfil = getattr(request, 'auth_perfil', None)
    if perfil and perfil.cargo != 'DONO' and not user.is_superuser:
        return api.create_response(request, {"erro": "Apenas o Dono pode remover registos de fiado."}, status=403)
    fiado = get_object_or_404(ContaFiado, id=fiado_id, empresa=empresa)
    fiado.delete()
    return {"sucesso": True, "mensagem": "Registo removido com sucesso."}


# -------------------------------------------------------------
# ROTAS: DESPESAS FIXAS DA LOJA (LUCRO LÍQUIDO REAL)
# -------------------------------------------------------------

class CriarDespesaSchema(Schema):
    categoria: str = "OUTROS"
    descricao: str
    valor: float
    data_despesa: Optional[str] = None  # YYYY-MM-DD

@api.get("/despesas", auth=auth_bearer, tags=["Despesas Fixas"])
def listar_despesas(request):
    empresa, user = get_empresa_and_user_from_request(request)
    perfil = getattr(request, 'auth_perfil', None)
    if perfil and perfil.cargo == 'OPERADOR' and not user.is_superuser:
        return api.create_response(request, {"erro": "Acesso restrito ao Dono da loja."}, status=403)

    despesas = DespesaFixa.objects.filter(empresa=empresa)[:80]
    return [
        {
            "id": d.id,
            "categoria": d.categoria,
            "categoria_display": d.get_categoria_display(),
            "descricao": d.descricao,
            "valor": float(d.valor),
            "data_despesa": d.data_despesa.strftime("%d/%m/%Y"),
            "data_iso": d.data_despesa.isoformat()
        }
        for d in despesas
    ]

@api.post("/despesas", auth=auth_bearer, tags=["Despesas Fixas"])
def criar_despesa(request, data: CriarDespesaSchema):
    empresa, user = get_empresa_and_user_from_request(request)
    perfil = getattr(request, 'auth_perfil', None)
    if perfil and perfil.cargo == 'OPERADOR' and not user.is_superuser:
        return api.create_response(request, {"erro": "Apenas o Dono pode registar despesas fixas."}, status=403)
    if not data.descricao.strip() or data.valor <= 0:
        return api.create_response(request, {"erro": "Informe a descrição e um valor maior que 0 Kz."}, status=400)

    from datetime import date
    dt = timezone.now().date()
    if data.data_despesa:
        try:
            dt = date.fromisoformat(data.data_despesa)
        except ValueError:
            pass

    d = DespesaFixa.objects.create(
        empresa=empresa,
        usuario=user,
        categoria=data.categoria or "OUTROS",
        descricao=data.descricao.strip(),
        valor=Decimal(str(data.valor)),
        data_despesa=dt
    )
    return {"sucesso": True, "id": d.id, "mensagem": f"Despesa '{d.descricao}' de {formatar_moeda(d.valor)} registada!"}

@api.delete("/despesas/{despesa_id}", auth=auth_bearer, tags=["Despesas Fixas"])
def eliminar_despesa(request, despesa_id: int):
    empresa, user = get_empresa_and_user_from_request(request)
    perfil = getattr(request, 'auth_perfil', None)
    if perfil and perfil.cargo == 'OPERADOR' and not user.is_superuser:
        return api.create_response(request, {"erro": "Apenas o Dono pode eliminar despesas."}, status=403)
    d = get_object_or_404(DespesaFixa, id=despesa_id, empresa=empresa)
    d.delete()
    return {"sucesso": True, "mensagem": "Despesa eliminada."}


# -------------------------------------------------------------
# ROTAS: GESTÃO DE ENTREGAS / DELIVERY (MOTOQUEIROS)
# -------------------------------------------------------------

class AtualizarEntregaSchema(Schema):
    estado_entrega: str  # PENDENTE, EM_ENTREGA, ENTREGUE

@api.get("/entregas", auth=auth_bearer, tags=["Entregas / Delivery"])
def listar_entregas(request):
    empresa, _ = get_empresa_and_user_from_request(request)
    vendas_del = Venda.objects.filter(
        empresa=empresa,
        status='CONCLUIDA',
        tipo_entrega='DELIVERY'
    ).select_related("operador", "sessao_caixa").prefetch_related("itens").order_by("-data_hora")[:50]
    return [serializar_venda(v) for v in vendas_del]

@api.post("/entregas/{venda_id}/estado", auth=auth_bearer, tags=["Entregas / Delivery"])
def atualizar_estado_entrega(request, venda_id: int, data: AtualizarEntregaSchema):
    empresa, _ = get_empresa_and_user_from_request(request)
    venda = get_object_or_404(Venda, id=venda_id, empresa=empresa)
    novo_estado = (data.estado_entrega or "").upper()
    if novo_estado not in ["PENDENTE", "EM_ENTREGA", "ENTREGUE"]:
        return api.create_response(request, {"erro": "Estado de entrega inválido."}, status=400)
    venda.estado_entrega = novo_estado
    venda.save()
    return {"sucesso": True, "estado_entrega": venda.estado_entrega, "mensagem": f"Entrega da Venda #{venda.id} marcada como {novo_estado}!"}


# -------------------------------------------------------------
# ROTAS: SAAS MENSALIDADES & RENOVAÇÃO (SUPERADMIN)
# -------------------------------------------------------------

class RenovarEmpresaSchema(Schema):
    valor: float = 15000.0
    dias: int = 30
    plano: Optional[str] = "BASICO"
    metodo: Optional[str] = "Multicaixa Express"
    observacao: Optional[str] = ""

@api.post("/saas/empresas/{empresa_id}/renovar", auth=auth_bearer, tags=["SaaS Admin"])
def renovar_mensalidade_empresa(request, empresa_id: int, data: RenovarEmpresaSchema):
    user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not is_usuario_superadmin(user):
        return api.create_response(request, {"erro": "Acesso negado."}, status=403)

    empresa = get_object_or_404(Empresa, id=empresa_id)
    hoje = timezone.now().date()
    base = empresa.data_proxima_renovacao or hoje
    if base < hoje:
        base = hoje

    with transaction.atomic():
        empresa.data_proxima_renovacao = base + timedelta(days=max(1, int(data.dias or 30)))
        empresa.valor_mensalidade = Decimal(str(data.valor or 15000))
        if data.plano:
            empresa.plano = data.plano
        empresa.ativo = True
        empresa.save()

        PagamentoMensalidade.objects.create(
            empresa=empresa,
            valor=Decimal(str(data.valor or 15000)),
            dias_adicionados=max(1, int(data.dias or 30)),
            metodo=(data.metodo or "Multicaixa Express").strip(),
            observacao=(data.observacao or "").strip()
        )

    return {
        "sucesso": True,
        "mensagem": f"Mensalidade de {formatar_moeda(data.valor)} confirmada para '{empresa.nome}'! Renovado até {empresa.data_proxima_renovacao.strftime('%d/%m/%Y')}."
    }

@api.get("/saas/pagamentos", auth=auth_bearer, tags=["SaaS Admin"])
def listar_pagamentos_saas(request):
    user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not is_usuario_superadmin(user):
        return api.create_response(request, {"erro": "Acesso negado."}, status=403)

    pags = PagamentoMensalidade.objects.select_related("empresa").all()[:50]
    total_recebido = sum(p.valor for p in pags)
    return {
        "total_recebido": float(total_recebido),
        "pagamentos": [
            {
                "id": p.id,
                "empresa_nome": p.empresa.nome,
                "valor": float(p.valor),
                "dias_adicionados": p.dias_adicionados,
                "metodo": p.metodo,
                "observacao": p.observacao or "",
                "data_pagamento": p.data_pagamento.strftime("%d/%m/%Y %H:%M")
            }
            for p in pags
        ]
    }


# -------------------------------------------------------------
# ROTAS: GESTÃO AVANÇADA DE CONTAS, RESET SENHA & MODO SUPORTE
# -------------------------------------------------------------

class AlterarMinhaSenhaSchema(Schema):
    senha_atual: str
    nova_senha: str

@api.post("/auth/alterar-minha-senha", auth=auth_bearer, tags=["Autenticação"])
def alterar_minha_senha(request, data: AlterarMinhaSenhaSchema):
    user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not user or not user.check_password(data.senha_atual):
        return api.create_response(request, {"erro": "A palavra-passe atual está incorreta."}, status=400)
    if not data.nova_senha or len(data.nova_senha.strip()) < 4:
        return api.create_response(request, {"erro": "A nova palavra-passe deve ter pelo menos 4 caracteres."}, status=400)
    user.set_password(data.nova_senha.strip())
    user.save()
    return {"sucesso": True, "mensagem": "A sua palavra-passe foi atualizada com sucesso!"}

@api.get("/saas/empresas/{empresa_id}/usuarios", auth=auth_bearer, tags=["SaaS Admin"])
def listar_usuarios_empresa_saas(request, empresa_id: int):
    user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not is_usuario_superadmin(user):
        return api.create_response(request, {"erro": "Acesso negado."}, status=403)

    empresa = get_object_or_404(Empresa, id=empresa_id)
    perfis = PerfilUsuario.objects.filter(empresa=empresa).select_related('user').order_by('cargo', 'id')
    return [
        {
            "id": p.user.id,
            "username": p.user.username,
            "nome": (p.user.first_name or p.user.username),
            "cargo": p.cargo,
            "ativo": bool(p.user.is_active),
            "telefone": p.telefone or "",
            "sessao_ativa": bool(p.session_token_id),
            "ultimo_acesso": p.ultimo_acesso.strftime("%d/%m/%Y %H:%M") if p.ultimo_acesso else "Nunca entrou"
        }
        for p in perfis
    ]

@api.post("/saas/usuarios/{user_id}/redefinir-senha", auth=auth_bearer, tags=["SaaS Admin"])
def saas_redefinir_senha_usuario(request, user_id: int, data: RedefinirSenhaSchema):
    admin_user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not is_usuario_superadmin(admin_user):
        return api.create_response(request, {"erro": "Acesso negado: apenas SuperAdmin."}, status=403)

    nova_senha = (data.nova_senha or "").strip()
    if len(nova_senha) < 4:
        return api.create_response(request, {"erro": "A nova palavra-passe deve ter pelo menos 4 caracteres."}, status=400)

    alvo = get_object_or_404(User, id=user_id)
    alvo.set_password(nova_senha)
    alvo.save()
    # Derrubar sessão antiga por segurança
    perfil = getattr(alvo, 'perfil', None)
    if perfil:
        perfil.session_token_id = None
        perfil.save(update_fields=['session_token_id'])

    return {
        "sucesso": True,
        "username": alvo.username,
        "mensagem": f"Palavra-passe do utilizador '@{alvo.username}' redefinida com sucesso!"
    }

@api.post("/saas/usuarios/{user_id}/toggle-ativo", auth=auth_bearer, tags=["SaaS Admin"])
def saas_toggle_usuario_ativo(request, user_id: int):
    admin_user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not is_usuario_superadmin(admin_user):
        return api.create_response(request, {"erro": "Acesso negado."}, status=403)

    alvo = get_object_or_404(User, id=user_id)
    if alvo.id == admin_user.id:
        return api.create_response(request, {"erro": "Não pode desativar a sua própria conta SuperAdmin."}, status=400)

    alvo.is_active = not alvo.is_active
    alvo.save()
    perfil = getattr(alvo, 'perfil', None)
    if perfil and not alvo.is_active:
        perfil.session_token_id = None
        perfil.save(update_fields=['session_token_id'])

    estado = "ativado" if alvo.is_active else "bloqueado"
    return {"sucesso": True, "ativo": alvo.is_active, "mensagem": f"Utilizador '@{alvo.username}' {estado}!"}

@api.post("/saas/empresas/{empresa_id}/impersonate", auth=auth_bearer, tags=["SaaS Admin"])
def saas_entrar_como_loja(request, empresa_id: int):
    """Modo Suporte: SuperAdmin entra como Dono da loja cliente sem alterar a senha nem derrubar a sessão dela"""
    admin_user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not is_usuario_superadmin(admin_user):
        return api.create_response(request, {"erro": "Acesso negado."}, status=403)

    empresa = get_object_or_404(Empresa, id=empresa_id)
    token_suporte = gerar_token_jwt(admin_user, empresa_override=empresa, impersonated_by=admin_user.username)
    return {
        "sucesso": True,
        "token": token_suporte,
        "usuario": {
            "id": admin_user.id,
            "username": admin_user.username,
            "first_name": f"Suporte ({empresa.nome})",
            "last_name": "",
            "is_superuser": False,
            "is_impersonating": True,
            "cargo": "DONO",
            "empresa_id": empresa.id,
            "empresa_nome": empresa.nome,
            "telefone_dono": empresa.telefone_dono,
            "plano": empresa.get_plano_display(),
            "max_usuarios": empresa.max_usuarios,
            "total_usuarios": empresa.usuarios.count()
        }
    }

@api.delete("/saas/empresas/{empresa_id}", auth=auth_bearer, tags=["SaaS Admin"])
def eliminar_empresa_saas(request, empresa_id: int):
    admin_user = getattr(request, 'auth_user', None) or getattr(request, 'auth', None)
    if not is_usuario_superadmin(admin_user):
        return api.create_response(request, {"erro": "Acesso negado."}, status=403)

    if empresa_id == 1:
        return api.create_response(request, {"erro": "A loja principal do sistema (#1) não pode ser eliminada."}, status=400)

    empresa = get_object_or_404(Empresa, id=empresa_id)
    nome = empresa.nome
    # Remover utilizadores exclusivos desta empresa (não superusers)
    with transaction.atomic():
        for perfil in list(empresa.usuarios.select_related('user').all()):
            if not perfil.user.is_superuser:
                perfil.user.delete()
        empresa.delete()

    return {"sucesso": True, "mensagem": f"Loja '{nome}' eliminada permanentemente."}
