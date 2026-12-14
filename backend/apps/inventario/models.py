from django.db import models
from django.contrib.auth.models import User
from apps.empresas.models import Empresa

class Categoria(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='categorias')
    nome = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"
        unique_together = ('empresa', 'nome')

    def __str__(self):
        return f"{self.nome} ({self.empresa.nome})"


class Produto(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='produtos')
    categoria = models.ForeignKey(Categoria, on_delete=models.SET_NULL, null=True, blank=True, related_name='produtos')
    nome = models.CharField(max_length=200, verbose_name="Nome do Produto")
    codigo_barras = models.CharField(max_length=100, blank=True, null=True, verbose_name="Código de Barras / SKU")
    imagem_url = models.TextField(blank=True, null=True, verbose_name="Foto do Produto (URL ou Base64)")
    video_url = models.TextField(blank=True, null=True, verbose_name="Vídeo do Produto (Link Reels/TikTok/YouTube/MP4 ou Upload curto)")
    preco_custo = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Preço de Custo (Kz)")
    preco_venda = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Preço de Venda (Kz)")
    preco_promocional = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Preço Promocional (Kz - Opcional)")
    stock_atual = models.IntegerField(default=0, verbose_name="Stock Atual")
    stock_minimo = models.IntegerField(default=5, verbose_name="Stock Mínimo de Alerta")
    destaque_vitrine = models.BooleanField(default=False, verbose_name="Anunciar na Vitrine Principal do KumbuControl")
    ativo = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Produto"
        verbose_name_plural = "Produtos"

    def __str__(self):
        return f"{self.nome} - {self.preco_venda} Kz"


class MovimentoStock(models.Model):
    TIPO_CHOICES = [
        ('ENTRADA', 'Entrada de Mercadoria'),
        ('SAIDA_VENDA', 'Saída por Venda'),
        ('AJUSTE', 'Ajuste Manual / Quebra'),
    ]

    produto = models.ForeignKey(Produto, on_delete=models.CASCADE, related_name='movimentos')
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    quantidade = models.IntegerField()
    stock_anterior = models.IntegerField()
    stock_novo = models.IntegerField()
    motivo = models.CharField(max_length=255, blank=True, null=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    data_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Movimento de Stock"
        verbose_name_plural = "Movimentos de Stock"
        ordering = ['-data_hora']
