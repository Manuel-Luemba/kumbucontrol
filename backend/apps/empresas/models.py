from django.db import models
from django.contrib.auth.models import User

class Empresa(models.Model):
    PLANO_CHOICES = [
        ('TESTE', 'Teste Gratuito (14 dias)'),
        ('BASICO', 'Plano Básico (1 Caixa)'),
        ('PRO', 'Plano Pro (até 3 Caixas)'),
        ('ILIMITADO', 'Plano Ilimitado'),
    ]

    nome = models.CharField(max_length=150, verbose_name="Nome da Loja")
    telefone_dono = models.CharField(max_length=30, verbose_name="WhatsApp do Dono (com código +244)")
    endereco = models.CharField(max_length=255, blank=True, null=True, verbose_name="Endereço / Bairro")
    notificacoes_whatsapp_ativas = models.BooleanField(default=True, verbose_name="Notificações WhatsApp Ativas")
    
    plano = models.CharField(max_length=20, choices=PLANO_CHOICES, default='TESTE', verbose_name="Plano da Loja")
    max_usuarios = models.PositiveIntegerField(default=2, verbose_name="Limite de Utilizadores / Caixas")
    ativo = models.BooleanField(default=True, verbose_name="Conta Ativa (Acesso Liberado)")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Empresa / Loja"
        verbose_name_plural = "Empresas / Lojas"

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
