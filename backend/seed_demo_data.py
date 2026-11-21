import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from decimal import Decimal
from django.contrib.auth.models import User
from apps.empresas.models import Empresa, PerfilUsuario
from apps.inventario.models import Categoria, Produto, MovimentoStock
from apps.vendas.models import SessaoCaixa

def seed():
    print("A criar dados de demonstração angolanos para o KumbuControl...")
    
    empresa, _ = Empresa.objects.get_or_create(
        id=1,
        defaults={
            "nome": "Comercial & Depósito Luanda Sul",
            "telefone_dono": "+244923123456",
            "endereco": "Estrada de Camama, Viana, Luanda",
            "notificacoes_whatsapp_ativas": True
        }
    )

    dono, _ = User.objects.get_or_create(
        username="manuel",
        defaults={"first_name": "Manuel", "email": "dono@kumbucontrol.ao", "is_staff": True, "is_superuser": True}
    )
    dono.set_password("admin123")
    dono.save()

    PerfilUsuario.objects.get_or_create(
        user=dono,
        defaults={"empresa": empresa, "cargo": "DONO", "telefone": "+244923123456"}
    )

    operador, _ = User.objects.get_or_create(
        username="operador_caixa",
        defaults={"first_name": "Nzuzi", "last_name": "Vendedor"}
    )
    operador.set_password("caixa123")
    operador.save()

    PerfilUsuario.objects.get_or_create(
        user=operador,
        defaults={"empresa": empresa, "cargo": "OPERADOR"}
    )

    cat_bebidas, _ = Categoria.objects.get_or_create(empresa=empresa, nome="Bebidas")
    cat_alimentar, _ = Categoria.objects.get_or_create(empresa=empresa, nome="Alimentação Básica")
    cat_higiene, _ = Categoria.objects.get_or_create(empresa=empresa, nome="Higiene e Limpeza")

    produtos_demo = [
        ("Cerveja Cuca Lata 33cl", cat_bebidas, 380, 500, 48, 12, "CUCA33"),
        ("Cerveja Nocal Lata 33cl", cat_bebidas, 380, 500, 36, 12, "NOC33"),
        ("Água Mineral Chela 1.5L", cat_bebidas, 220, 350, 60, 10, "CHELA15"),
        ("Gasosa Blue Polpa de Laranja", cat_bebidas, 280, 400, 24, 6, "BLUE-OR"),
        ("Arroz Tio Lucas 1kg", cat_alimentar, 900, 1200, 30, 8, "ARROZ-TL"),
        ("Óleo Alimentar Soberano 1L", cat_alimentar, 1350, 1800, 18, 5, "OLEO-SOB"),
        ("Massa Esparguete 500g", cat_alimentar, 450, 650, 50, 10, "MASSA-ESP"),
        ("Leite Nido 400g", cat_alimentar, 2900, 3800, 15, 4, "LEITE-NID"),
        ("Sabão em Barra Luanda", cat_higiene, 250, 400, 40, 10, "SABAO-LU"),
    ]

    for nome, cat, pcusto, pvenda, stock, stock_min, sku in produtos_demo:
        p, created = Produto.objects.get_or_create(
            empresa=empresa,
            nome=nome,
            defaults={
                "categoria": cat,
                "preco_custo": Decimal(str(pcusto)),
                "preco_venda": Decimal(str(pvenda)),
                "stock_atual": stock,
                "stock_minimo": stock_min,
                "codigo_barras": sku,
                "ativo": True
            }
        )
        if created:
            MovimentoStock.objects.create(
                produto=p,
                tipo="ENTRADA",
                quantidade=stock,
                stock_anterior=0,
                stock_novo=stock,
                motivo="Inventário Inicial Demo",
                usuario=dono
            )

    # Abrir uma sessão de caixa inicial para o operador com 25.000 Kz de troco
    if not SessaoCaixa.objects.filter(empresa=empresa, status='ABERTO').exists():
        SessaoCaixa.objects.create(
            empresa=empresa,
            operador=operador,
            saldo_inicial=Decimal("25000.00"),
            status='ABERTO'
        )
        print("Sessão de caixa aberta com sucesso com 25.000 Kz de troco inicial!")

    print(f"Sucesso! {Produto.objects.count()} produtos cadastrados na loja '{empresa.nome}'.")

if __name__ == "__main__":
    seed()
