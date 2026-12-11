import uuid
import jwt
from datetime import datetime, timedelta
from django.conf import settings
from django.contrib.auth.models import User
from django.utils import timezone
from ninja.security import HttpBearer
from apps.empresas.models import Empresa, PerfilUsuario

JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24 * 7  # 7 dias de sessão ativa

def gerar_token_jwt(user: User, empresa_override: Empresa = None, impersonated_by: str = None) -> str:
    perfil = PerfilUsuario.objects.filter(user=user).select_related('empresa').first()
    sid = None

    # Anti-Fraude (Sessão Única por Utilizador):
    # Login normal renova o session_token_id na BD, invalidando automaticamente qualquer sessão anterior noutro dispositivo!
    # Modo Suporte (impersonated_by) NÃO derruba o utilizador real da loja.
    if not impersonated_by and perfil:
        sid = uuid.uuid4().hex
        perfil.session_token_id = sid
        perfil.ultimo_acesso = timezone.now()
        perfil.save(update_fields=['session_token_id', 'ultimo_acesso'])

    empresa_id_final = empresa_override.id if empresa_override else (perfil.empresa_id if perfil else None)
    cargo_final = "DONO" if impersonated_by else (perfil.cargo if perfil else ("DONO" if user.is_superuser else "OPERADOR"))

    payload = {
        "user_id": user.id,
        "username": user.username,
        "is_superuser": bool(user.is_superuser and not impersonated_by),
        "cargo": cargo_final,
        "empresa_id": empresa_id_final,
        "sid": sid,
        "impersonated_by": impersonated_by,
        "exp": datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=JWT_ALGORITHM)


def decodificar_token_jwt(token: str):
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except Exception:
        return None


class AuthBearer(HttpBearer):
    def authenticate(self, request, token):
        payload = decodificar_token_jwt(token)
        if not payload:
            return None
        
        user_id = payload.get("user_id")
        impersonated_by = payload.get("impersonated_by")
        empresa_id_token = payload.get("empresa_id")
        sid_token = payload.get("sid")

        try:
            user = User.objects.select_related('perfil__empresa').get(id=user_id, is_active=True)
            perfil = getattr(user, 'perfil', None)

            # Modo Suporte do SuperAdmin ("Entrar como Loja")
            if impersonated_by and empresa_id_token:
                empresa_alvo = Empresa.objects.filter(id=empresa_id_token).first()
                if not empresa_alvo:
                    return None
                request.auth_user = user
                request.auth_empresa = empresa_alvo
                request.auth_perfil = perfil
                request.is_impersonating = True
                return user

            # Validação Anti-Fraude (Sessão Única por Utilizador)
            # SuperAdmin pode estar logado em PC + telemóvel ao mesmo tempo; utilizadores de lojas NÃO.
            if perfil and not user.is_superuser:
                if not perfil.empresa.ativo or perfil.empresa.teste_expirado:
                    return None
                if perfil.session_token_id and sid_token and perfil.session_token_id != sid_token:
                    # Sessão foi iniciada noutro dispositivo -> derruba o dispositivo antigo!
                    return None
                # Atualiza ultimo_acesso se passaram > 5 minutos
                agora = timezone.now()
                if not perfil.ultimo_acesso or (agora - perfil.ultimo_acesso) > timedelta(minutes=5):
                    perfil.ultimo_acesso = agora
                    perfil.save(update_fields=['ultimo_acesso'])
            
            request.auth_user = user
            request.auth_empresa = perfil.empresa if perfil else None
            request.auth_perfil = perfil
            request.is_impersonating = False
            return user
        except User.DoesNotExist:
            return None
