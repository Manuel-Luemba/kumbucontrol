from django.db import models
from django.contrib.auth.models import User

class Empresa(models.Model):
    PLANO_CHOICES = [
        ('TESTE', 'Teste Gratuito'),
        ('BASICO', 'Plano Básico (1 Caixa)'),
        ('PRO', 'Plano Pro (até 3 Caixas)'),
        ('ILIMITADO', 'Plano Ilimitado'),
    ]

    nome = models.CharField(max_length=150, verbose_name="Nome da Loja")
    telefone_dono = models.CharField(max_length=30, verbose_name="WhatsApp do Dono (com código +244)")
    endereco = models.CharField(max_length=255, blank=True, null=True, verbose_name="Endereço / Bairro")
    notificacoes_whatsapp_ativas = models.BooleanField(default=True, verbose_name="Notificações WhatsApp Ativas")
    
    plano = models.CharField(max_length=20, choices=PLANO_CHOICES, default='TESTE', verbose_name="Plano da Loja")
    dias_teste = models.PositiveIntegerField(default=14, verbose_name="Duração do Período de Teste (em dias)")
    data_expiracao_teste = models.DateField(null=True, blank=True, verbose_name="Data de Expiração do Teste")
    max_usuarios = models.PositiveIntegerField(default=2, verbose_name="Limite de Utilizadores / Caixas")
    ativo = models.BooleanField(default=True, verbose_name="Conta Ativa (Acesso Liberado)")
    
    # Integração Instagram & Social Commerce
    instagram_ativo = models.BooleanField(default=False, verbose_name="Integração Instagram Ativa")
    instagram_username = models.CharField(max_length=100, blank=True, null=True, verbose_name="Utilizador Instagram (@da_loja)")
    instagram_page_id = models.CharField(max_length=100, blank=True, null=True, verbose_name="ID da Página Facebook / Meta")
    instagram_access_token = models.TextField(blank=True, null=True, verbose_name="Token de Acesso Meta")
    instagram_webhook_verify_token = models.CharField(max_length=100, default="kumbu_insta_verify_2026", verbose_name="Token de Verificação Webhook")
    instagram_saudacao = models.TextField(
        blank=True,
        null=True,
        default="Olá! Bem-vindo à nossa loja. Sou o assistente automático KumbuControl. Como posso ajudar?",
        verbose_name="Mensagem de Saudação Automática"
    )
    instagram_instrucoes_pagamento = models.TextField(
        blank=True,
        null=True,
        default="Para encomendar e reservar o seu artigo, envie pagamento por Multicaixa Express e anexe o comprovativo aqui.",
        verbose_name="Instruções de Pagamento Multicaixa Express"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Empresa / Loja"
        verbose_name_plural = "Empresas / Lojas"

    @property
    def dias_restantes_teste(self):
        if self.plano != 'TESTE' or not self.data_expiracao_teste:
            return None
        from django.utils import timezone
        hoje = timezone.now().date()
        diff = (self.data_expiracao_teste - hoje).days
        return max(0, diff)

    @property
    def teste_expirado(self):
        if self.plano != 'TESTE' or not self.data_expiracao_teste:
            return False
        from django.utils import timezone
        return timezone.now().date() > self.data_expiracao_teste

    def __str__(self):
        status = "Ativa" if self.ativo else "Bloqueada"
        return f"{self.nome} ({status} - Plano {self.get_plano_display()})"


class PerfilUsuario(models.Model):
    CARGO_CHOICES = [
        ('DONO', 'Dono / Administrador'),
        ('OPERADOR', 'Operador de Caixa / Vendedor'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='usuarios')
    cargo = models.CharField(max_length=20, choices=CARGO_CHOICES, default='OPERADOR')
    telefone = models.CharField(max_length=30, blank=True, null=True)

    class Meta:
        verbose_name = "Perfil de Utilizador"
        verbose_name_plural = "Perfis de Utilizadores"

    def __str__(self):
        return f"{self.user.username} ({self.get_cargo_display()}) - {self.empresa.nome}"
