from django.contrib import admin
from .models import SessaoCaixa, Venda, ItemVenda, SangriaCaixa

class ItemVendaInline(admin.TabularInline):
    model = ItemVenda
    extra = 0
    readonly_fields = ('nome_produto', 'quantidade', 'preco_unitario', 'subtotal')

@admin.register(SessaoCaixa)
class SessaoCaixaAdmin(admin.ModelAdmin):
    list_display = ('id', 'empresa', 'operador', 'status', 'saldo_inicial', 'total_sangrias', 'total_sistema', 'total_declarado', 'diferenca_total', 'data_abertura', 'data_fecho')
    list_filter = ('status', 'empresa')
    readonly_fields = ('dinheiro_sistema', 'tpa_sistema', 'total_sistema', 'diferenca_dinheiro', 'diferenca_tpa', 'diferenca_total', 'data_abertura')

@admin.register(SangriaCaixa)
class SangriaCaixaAdmin(admin.ModelAdmin):
    list_display = ('id', 'empresa', 'sessao_caixa', 'operador', 'valor', 'motivo', 'data_hora')
    list_filter = ('empresa', 'data_hora')
    search_fields = ('motivo', 'operador__username')

@admin.register(Venda)
class VendaAdmin(admin.ModelAdmin):
    list_display = ('id', 'empresa', 'operador', 'total', 'forma_pagamento', 'status', 'data_hora')
    list_filter = ('forma_pagamento', 'status', 'empresa')
    search_fields = ('id', 'cliente_nome', 'cliente_telefone')
    inlines = [ItemVendaInline]
