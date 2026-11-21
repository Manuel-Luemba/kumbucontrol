from django.contrib import admin
from .models import Empresa, PerfilUsuario

class PerfilUsuarioInline(admin.TabularInline):
    model = PerfilUsuario
    extra = 0
    fields = ('user', 'cargo', 'telefone')

@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'telefone_dono', 'plano', 'max_usuarios', 'total_usuarios', 'ativo', 'created_at')
    list_filter = ('ativo', 'plano', 'created_at')
    search_fields = ('nome', 'telefone_dono', 'endereco')
    inlines = [PerfilUsuarioInline]

    def total_usuarios(self, obj):
        return obj.usuarios.count()
    total_usuarios.short_description = "Utilizadores Atuais"

@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'empresa', 'cargo', 'telefone')
    list_filter = ('cargo', 'empresa')
    search_fields = ('user__username', 'user__first_name', 'telefone', 'empresa__nome')
