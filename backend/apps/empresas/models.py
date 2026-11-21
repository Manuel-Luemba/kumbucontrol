from django.db import models
from django.contrib.auth.models import User

class Empresa(models.Model):
    nome = models.CharField(max_length=150, verbose_name="Nome da Loja")
    telefone_dono = models.CharField(max_length=30, verbose_name="WhatsApp do Dono (com código +244)")
    endereco = models.CharField(max_length=255, blank=True, null=True, verbose_name="Endereço / Bairro")
    notificacoes_whatsapp_ativas = models.BooleanField(default=True, verbose_name="Notificações WhatsApp Ativas")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Empresa / Loja"
        verbose_name_plural = "Empresas / Lojas"

    def __str__(self):
        return self.nome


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
