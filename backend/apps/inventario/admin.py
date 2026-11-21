from django.contrib import admin
from .models import Categoria, Produto, MovimentoStock

@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('nome', 'empresa')
    list_filter = ('empresa',)

@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ('nome', 'empresa', 'categoria', 'preco_venda', 'preco_custo', 'stock_atual', 'stock_minimo', 'ativo')
    list_filter = ('empresa', 'categoria', 'ativo')
    search_fields = ('nome', 'codigo_barras')

@admin.register(MovimentoStock)
class MovimentoStockAdmin(admin.ModelAdmin):
    list_display = ('produto', 'tipo', 'quantidade', 'stock_anterior', 'stock_novo', 'usuario', 'data_hora')
    list_filter = ('tipo', 'data_hora')
