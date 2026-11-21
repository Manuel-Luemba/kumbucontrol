from django.contrib import admin
from .models import Empresa, PerfilUsuario

@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    list_display = ('nome', 'telefone_dono', 'notificacoes_whatsapp_ativas', 'created_at')
    search_fields = ('nome', 'telefone_dono')

@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ('user', 'empresa', 'cargo', 'telefone')
    list_filter = ('cargo', 'empresa')
    search_fields = ('user__username', 'empresa__nome')
