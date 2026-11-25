#!/usr/bin/env bash
# Script de build automatico para Render.com
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput

# Popula dados de demonstracao na primeira execucao caso a base esteja vazia
python -c "import os, django; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings'); django.setup(); from apps.inventario.models import Produto; import seed_demo_data; seed_demo_data.seed() if Produto.objects.count() == 0 else print('Base de dados ja contem produtos.')"

# Garante que o utilizador manuel e sempre SuperAdmin e Staff
python -c "import os, django; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings'); django.setup(); from django.contrib.auth.models import User; u = User.objects.filter(username='manuel').first(); (setattr(u, 'is_superuser', True), setattr(u, 'is_staff', True), u.save()) if u else None; print('Superuser manuel verificado e ativo.')"
