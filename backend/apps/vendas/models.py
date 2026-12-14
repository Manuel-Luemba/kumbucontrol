from django.db import models
from django.contrib.auth.models import User
from apps.empresas.models import Empresa
from apps.inventario.models import Produto

class SessaoCaixa(models.Model):
    STATUS_CHOICES = [
        ('ABERTO', 'Caixa Aberto'),
        ('FECHADO', 'Caixa Fechado'),
    ]

    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='sessoes_caixa')
    operador = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sessoes_caixa')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ABERTO')
    
    saldo_inicial = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Fundo de Maneio / Troco Inicial (Kz)")
    
    data_abertura = models.DateTimeField(auto_now_add=True)
    data_fecho = models.DateTimeField(null=True, blank=True)

    # Valores Calculados Automaticamente pelo Sistema
    dinheiro_sistema = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Total Dinheiro (Sistema)")
    tpa_sistema = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Total TPA/Express (Sistema)")
    total_sistema = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Total Global (Sistema)")

    # Valores do FECHO CEGO (Digitados pelo Funcionário sem ver o esperado)
    dinheiro_declarado = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Dinheiro Contado pelo Operador")
    tpa_declarado = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="TPA Contado pelo Operador")
    total_declarado = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Total Contado pelo Operador")

    # Auditoria de Discrepância / Quebra de Caixa
    total_sangrias = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Total Sangrias / Saídas (Kz)")
    diferenca_dinheiro = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Diferença Dinheiro (Declarado - Sistema)")
    diferenca_tpa = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Diferença TPA (Declarado - Sistema)")
    diferenca_total = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Diferença Geral")

    observacoes = models.TextField(blank=True, null=True, verbose_name="Observações do Operador")
    notificacao_whatsapp_enviada = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Sessão de Caixa"
        verbose_name_plural = "Sessões de Caixa"
        ordering = ['-data_abertura']

    def __str__(self):
        return f"Caixa #{self.id} - {self.operador.username} ({self.status}) - {self.data_abertura.strftime('%d/%m/%Y %H:%M')}"


class Venda(models.Model):
    FORMA_PAGAMENTO_CHOICES = [
        ('DINHEIRO', 'Dinheiro Vivo'),
        ('TPA', 'Multicaixa TPA'),
        ('EXPRESS', 'Multicaixa Express'),
        ('TRANSFERENCIA', 'Transferência Bancária'),
        ('MISTO', 'Pagamento Misto (Dinheiro + TPA/Outro)'),
    ]

    STATUS_CHOICES = [
        ('CONCLUIDA', 'Concluída'),
        ('CANCELADA', 'Cancelada'),
    ]

    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='vendas')
    sessao_caixa = models.ForeignKey(SessaoCaixa, on_delete=models.CASCADE, related_name='vendas')
    operador = models.ForeignKey(User, on_delete=models.CASCADE, related_name='vendas')
    
    total = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Total da Venda (Kz)")
    desconto = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Desconto Aplicado (Kz)")
    forma_pagamento = models.CharField(max_length=20, choices=FORMA_PAGAMENTO_CHOICES, default='DINHEIRO')
    
    # Detalhes para Pagamento Misto ou Troco
    valor_dinheiro = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Parte em Dinheiro (Kz)")
    valor_tpa = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Parte em TPA / Digital (Kz)")
    valor_entregue = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Valor Entregue pelo Cliente")
    troco = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Troco Devolvido")
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='CONCLUIDA')
    
    motivo_cancelamento = models.CharField(max_length=255, blank=True, null=True)
    cliente_nome = models.CharField(max_length=150, blank=True, null=True, verbose_name="Nome do Cliente (Opcional)")
    cliente_telefone = models.CharField(max_length=30, blank=True, null=True, verbose_name="WhatsApp do Cliente (Opcional)")

    # Social Commerce & Delivery
    CANAL_CHOICES = [
        ('BALCAO', 'Balcão Físico'),
        ('INSTAGRAM', 'Instagram Direct'),
        ('WHATSAPP', 'WhatsApp'),
        ('CATALOGO', 'Catálogo Online'),
    ]
    TIPO_ENTREGA_CHOICES = [
        ('BALCAO', 'Levantamento na Loja'),
        ('DELIVERY', 'Entrega / Motoqueiro'),
    ]
    ESTADO_ENTREGA_CHOICES = [
        ('NAO_APLICAVEL', 'Não Aplicável'),
        ('PENDENTE', 'Aguardando Motoqueiro'),
        ('EM_ENTREGA', 'Em Entrega'),
        ('ENTREGUE', 'Entregue'),
    ]
    canal_venda = models.CharField(max_length=20, choices=CANAL_CHOICES, default='BALCAO')
    tipo_entrega = models.CharField(max_length=20, choices=TIPO_ENTREGA_CHOICES, default='BALCAO')
    taxa_entrega = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Taxa de Entrega (Kz)")
    endereco_entrega = models.CharField(max_length=255, blank=True, null=True, verbose_name="Bairro / Morada de Entrega")
    estado_entrega = models.CharField(max_length=20, choices=ESTADO_ENTREGA_CHOICES, default='NAO_APLICAVEL')
    
    data_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Venda"
        verbose_name_plural = "Vendas"
        ordering = ['-data_hora']

    def __str__(self):
        return f"Venda #{self.id} - {self.total} Kz ({self.forma_pagamento})"


class ItemVenda(models.Model):
    venda = models.ForeignKey(Venda, on_delete=models.CASCADE, related_name='itens')
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE)
    nome_produto = models.CharField(max_length=200) # Snapshot do nome no momento da venda
    quantidade = models.IntegerField(default=1)
    preco_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = "Item de Venda"
        verbose_name_plural = "Itens de Venda"

    def __str__(self):
        return f"{self.quantidade}x {self.nome_produto} ({self.subtotal} Kz)"


class SangriaCaixa(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='sangrias')
    sessao_caixa = models.ForeignKey(SessaoCaixa, on_delete=models.CASCADE, related_name='sangrias')
    operador = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sangrias')
    valor = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Valor da Sangria (Kz)")
    motivo = models.CharField(max_length=255, verbose_name="Motivo / Justificativo da Saída")
    data_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Sangria / Saída de Caixa"
        verbose_name_plural = "Sangrias / Saídas de Caixa"
        ordering = ['-data_hora']

    def __str__(self):
        return f"Sangria #{self.id} - {self.valor} Kz ({self.motivo})"


class ContaFiado(models.Model):
    STATUS_CHOICES = [
        ('ABERTO', 'Em Aberto / Pendente'),
        ('PAGO', 'Liquidado / Pago'),
        ('CANCELADO', 'Cancelado'),
    ]

    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='contas_fiado')
    operador = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    cliente_nome = models.CharField(max_length=150, verbose_name="Nome do Cliente")
    cliente_telefone = models.CharField(max_length=30, blank=True, null=True, verbose_name="WhatsApp do Cliente")
    descricao_itens = models.TextField(verbose_name="Artigos / Descrição da Reserva ou Dívida")
    valor_total = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Valor Total (Kz)")
    valor_pago = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Sinal / Valor Já Pago (Kz)")
    data_limite = models.DateField(null=True, blank=True, verbose_name="Data Prevista de Pagamento")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ABERTO')
    observacao = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Conta Fiado / Sinal"
        verbose_name_plural = "Contas Fiado / Sinais"
        ordering = ['-created_at']

    @property
    def valor_restante(self):
        rest = self.valor_total - self.valor_pago
        return rest if rest > 0 else 0

    def __str__(self):
        return f"{self.cliente_nome} - Resta {self.valor_restante} Kz ({self.status})"


class DespesaFixa(models.Model):
    CATEGORIA_CHOICES = [
        ('RENDA', 'Renda / Aluguer'),
        ('ENERGIA', 'Energia / Gerador / Combustível'),
        ('AGUA', 'Água'),
        ('INTERNET', 'Internet / Telefone'),
        ('SALARIOS', 'Salários / Equipa'),
        ('FORNECEDOR', 'Fornecedor / Transporte'),
        ('OUTROS', 'Outras Despesas'),
    ]

    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='despesas_fixas')
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    categoria = models.CharField(max_length=30, choices=CATEGORIA_CHOICES, default='OUTROS')
    descricao = models.CharField(max_length=200, verbose_name="Descrição da Despesa")
    valor = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Valor (Kz)")
    data_despesa = models.DateField(verbose_name="Data da Despesa")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Despesa Fixa"
        verbose_name_plural = "Despesas Fixas"
        ordering = ['-data_despesa', '-created_at']

    def __str__(self):
        return f"{self.descricao} - {self.valor} Kz ({self.data_despesa})"

