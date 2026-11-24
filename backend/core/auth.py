import jwt
from datetime import datetime, timedelta
from django.conf import settings
from django.contrib.auth.models import User
from ninja.security import HttpBearer
from apps.empresas.models import PerfilUsuario

JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24 * 7  # 7 dias de sessão ativa

def gerar_token_jwt(user: User) -> str:
    perfil = PerfilUsuario.objects.filter(user=user).select_related('empresa').first()
    payload = {
        "user_id": user.id,
        "username": user.username,
        "is_superuser": user.is_superuser,
        "cargo": perfil.cargo if perfil else ("DONO" if user.is_superuser else "OPERADOR"),
        "empresa_id": perfil.empresa_id if perfil else None,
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
        try:
            user = User.objects.select_related('perfil__empresa').get(id=user_id, is_active=True)
            perfil = getattr(user, 'perfil', None)
            
            # Se for utilizador vinculado a uma loja, validar se a loja está ativa
            if perfil and not perfil.empresa.ativo:
                return None
            
            # Injetar no request para os endpoints consumirem diretamente
            request.auth_user = user
            request.auth_empresa = perfil.empresa if perfil else None
            request.auth_perfil = perfil
            return user
        except User.DoesNotExist:
            return None
