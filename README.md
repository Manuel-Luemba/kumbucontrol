# 💰 KumbuControl — Sistema de Ponto de Venda (POS), Controlo de Caixa Anti-Roubo & Multi-Tenant SaaS

<div align="center">

![KumbuControl Logo](https://img.shields.io/badge/KumbuControl-Angola-10B981?style=for-the-badge&logo=cashapp&logoColor=white)
[![Frontend](https://img.shields.io/badge/Frontend-Vue%203%20%7C%20Vite%20%7C%20TailwindCSS-42B883?style=flat-square&logo=vuedotjs)](https://kumbucontrol.vercel.app)
[![Backend](https://img.shields.io/badge/Backend-Django%205.1%20%7C%20Django%20Ninja-092E20?style=flat-square&logo=django)](https://kumbucontrol-api.onrender.com/api/docs)
[![Database](https://img.shields.io/badge/Database-PostgreSQL%20(Neon)-336791?style=flat-square&logo=postgresql)](https://neon.tech)
[![Deploy Vercel](https://img.shields.io/badge/Deploy-Vercel-black?style=flat-square&logo=vercel)](https://kumbucontrol.vercel.app)
[![Deploy Render](https://img.shields.io/badge/Deploy-Render-46E3B7?style=flat-square&logo=render)](https://kumbucontrol-api.onrender.com)

**Solução completa de POS comercial, auditoria cega de caixa, controlo de stock em tempo real e arquitetura Multi-Tenant SaaS desenhada à medida da realidade do comércio a retalho em Angola.**

[Aceder à Aplicação Web](https://kumbucontrol.vercel.app) • [Documentação da API Swagger](https://kumbucontrol-api.onrender.com/api/docs)

</div>

---

## 📌 Visão Geral

O **KumbuControl** nasceu para eliminar as principais dores dos comerciantes em Angola (armazéns, cantinas, minimercados, depósitos de bebidas e farmácias):
1. **Quebras de caixa e furtos internos:** Através do mecanismo de **Fecho Cego de Caixa**, o operador faz a contagem física sem saber quanto o sistema calculou, prevenindo ajustes e desvios.
2. **Erros no troco e reconciliação financeira:** Suporte a pagamentos mistos (Dinheiro + TPA/Multicaixa) com validações matemáticas automáticas em Kwanzas (`Kz`), cálculo de troco exato e botão de auto-ajuste de TPA.
3. **Plataforma SaaS Escalável:** Permite ao administrador do sistema cadastrar novas lojas clientes, atribuir limites de operadores por plano e suspender/reativar acessos em 1 clique com base nas mensalidades.

---

## 🏗️ Arquitetura do Sistema

```mermaid
graph TD
    subgraph Clientes_Web ["Clientes & Dispositivos"]
        POS["Balcão / POS (Touch & Leitor de Código de Barras)"]
        Dono["Painel do Dono (Auditoria & Relatórios)"]
        SaasAdmin["Painel SuperAdmin (Gestão de Lojas)"]
    end

    subgraph Frontend_App ["Frontend (Vercel)"]
        VueApp["Vue 3 + Vite + Tailwind CSS"]
        State["Pinia / Reactive State"]
        AxiosClient["Axios HTTP + JWT Bearer"]
    end

    subgraph Backend_API ["Backend (Render)"]
        DjangoNinja["Django Ninja REST API"]
        JWTAuth["Autenticação JWT Multi-Tenant"]
        CoreEngine["Motor de Vendas, Fecho Cego & Stock"]
    end

    subgraph Storage ["Persistência de Dados"]
        PostgresDB[("PostgreSQL Serverless (Neon)")]
    end

    POS --> VueApp
    Dono --> VueApp
    SaasAdmin --> VueApp
    VueApp --> State
    State --> AxiosClient
    AxiosClient -->|"HTTPS / REST"| DjangoNinja
    DjangoNinja --> JWTAuth
    JWTAuth --> CoreEngine
    CoreEngine --> PostgresDB
```

---

## ✨ Principais Funcionalidades

### 1. 🛒 Balcão / POS de Alta Performance
* **Atalhos Rápidos e Leitor:** Pesquisa instantânea por nome ou leitura contínua com scanner de código de barras (com submissão automática por tecla `Enter`).
* **Multi-Pagamento em Kwanzas (`Kz`):**
  * Dinheiro vivo.
  * TPA / Multicaixa.
  * Multicaixa Express (MCX).
  * Transferência Bancária.
  * **Pagamento Misto (Dinheiro + TPA):** Com botão `[⚡ Auto-Ajustar TPA]`, conferência de nota entregue e cálculo de troco automático.
* **Talão Térmico de Venda (58mm / 80mm):** Geração imediata de comprovativo limpo com cabeçalho da loja, operador, artigos e detalhe de troco.
* **Limpeza Automática:** Esvaziamento instantâneo do carrinho e reposição dos meios de pagamento ao concluir a venda.

### 2. 🛡️ Segurança de Caixa & Auditoria Anti-Roubo
* **Controlo de Sessão por Turno:** Cada operador abre a sua sessão antes de poder emitir vendas.
* **Sangrias de Caixa:** Registo de saídas extraordinárias de dinheiro durante o turno, com justificação obrigatória.
* **Fecho Cego de Caixa:**
  * O operador conta fisicamente o dinheiro na gaveta e introduz os valores sem ter acesso prévio ao faturado.
  * O sistema compara automaticamente o valor físico vs. esperado, gravando relatórios de quebra ou excedente com auditoria indelével.
* **Cancelamentos Auditados:** Apenas utilizadores com permissão de `DONO` podem anular vendas, exigindo motivo documentado e devolvendo os artigos ao stock automaticamente.

### 3. 📊 Dashboard do Proprietário
* **Métricas em Tempo Real:** Faturação diária, ticket médio, histórico por forma de pagamento e alertas de stock baixo.
* **Gestão de Catálogo:** Cadastro e edição rápida de artigos, preços, stocks mínimos e categorias personalizadas.
* **Gestão de Operadores:** Criação de contas de caixa respeitando a quota de utilizadores do plano contratado.

### 4. 🏢 Painel SuperAdmin SaaS (Gestão Global da Plataforma)
* **Visualização Centralizada:** Acesso exclusivo para o administrador da plataforma (`is_superuser=True`).
* **Cadastro de Novas Lojas em 1 Minuto:** Criação atómica da empresa, utilizador proprietário, plano inicial e categorias base.
* **Gestão de Subscrições:** Botão de **Ativação / Suspensão Imediata** da loja com bloqueio de login para clientes em atraso.
* **Integração WhatsApp:** Acesso direto ao WhatsApp do proprietário para suporte e envio de faturas.

---

## 🛠️ Tecnologias Utilizadas

| Camada | Tecnologia | Detalhes |
|---|---|---|
| **Frontend** | Vue 3 (Composition API) | Aplicação SPA reativa com `<script setup>` |
| **Build & Tooling** | Vite 8 + Tailwind CSS v4 | Compilação ultra-rápida e estilos utilitários responsivos |
| **Ícones & UI** | Lucide Vue Next | Ícones modernos e consistentes |
| **Backend** | Python 3.13 + Django 5.1 | Framework robusto e seguro com ORM transacional |
| **API REST** | Django Ninja + Pydantic v2 | Endpoints tipados de alta velocidade com OpenAPI/Swagger |
| **Segurança & Auth** | PyJWT + Bcrypt | Tokens JWT com contexto multi-tenant e RBAC |
| **Base de Dados** | PostgreSQL 16 (Neon.tech) | Base de dados relacional em nuvem com SSL |
| **Servidor WSGI** | Gunicorn + WhiteNoise | Servidor de produção com gestão de ficheiros estáticos |
| **Hospedagem** | Vercel (Front) + Render (Back) | Infraestrutura em nuvem com CI/CD automático |

---

## 📁 Estrutura de Pastas

```text
kumbucontrol/
├── backend/                        # API Django Ninja
│   ├── core/                       # App principal do sistema
│   │   ├── api.py                  # Endpoints REST (POS, Vendas, Caixa, Dono, SaaS)
│   │   ├── auth.py                 # Lógica de emissão e validação JWT
│   │   ├── models.py               # Modelos relacionais (Empresa, Produto, Venda, etc.)
│   │   ├── settings.py             # Configurações do Django (Neon/Postgres/CORS)
│   │   └── wsgi.py                 # Ponto de entrada Gunicorn
│   ├── .env.example                # Modelo de variáveis de ambiente
│   ├── build.sh                    # Script de build para o Render
│   ├── manage.py                   # CLI do Django
│   └── requirements.txt            # Dependências Python
│
├── frontend/                       # Aplicação Vue 3 SPA
│   ├── src/
│   │   ├── components/             # Componentes modulares
│   │   │   ├── PosView.vue         # Ecrã de vendas, catálogo e pagamentos
│   │   │   ├── DonoDashboard.vue   # Relatórios, catálogo e equipa
│   │   │   ├── SaasAdminView.vue   # Painel SuperAdmin de empresas clientes
│   │   │   ├── FechoCaixaModal.vue # Modal de Fecho Cego
│   │   │   ├── ReciboModal.vue     # Impressão de talão térmico
│   │   │   └── ...
│   │   ├── App.vue                 # Orquestrador principal de estado
│   │   └── main.js                 # Inicialização Vue e plugins
│   ├── package.json                # Dependências Node.js
│   └── vite.config.js              # Configuração Vite e Tailwind
│
├── iniciar_kumbucontrol.bat        # Script 1-clique para iniciar servidores locais
├── parar_kumbucontrol.bat          # Script para encerrar processos
├── render.yaml                     # Configuração de Infraestrutura como Código (Render)
└── README.md                       # Documentação do projeto
```

---

## 🚀 Como Executar Localmente

### Pré-requisitos
* **Python 3.11+** instalado.
* **Node.js 18+** e **npm** instalados.
* Git instalado.

### Opção A: Início Rápido no Windows (Recomendado)
Basta dar duplo clique no ficheiro:
```cmd
iniciar_kumbucontrol.bat
```
O script verifica os ambientes virtuais, liberta as portas `8005` e `5173`, inicializa o backend e o frontend, e abre o navegador automaticamente.

---

### Opção B: Manual (Passo a Passo)

#### 1. Clonar o repositório
```bash
git clone https://github.com/Manuel-Luemba/kumbucontrol.git
cd kumbucontrol
```

#### 2. Configurar e Iniciar o Backend
```bash
cd backend
python -m venv venv

# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8005
```
* API Swagger acessível em: `http://127.0.0.1:8005/api/docs`

#### 3. Configurar e Iniciar o Frontend
Num novo terminal:
```bash
cd frontend
npm install
npm run dev
```
* Aplicação acessível em: `http://localhost:5173`

---

## ⚙️ Variáveis de Ambiente

Crie um ficheiro `backend/.env` baseado em `backend/.env.example`:

```env
SECRET_KEY=sua-chave-secreta-longa-e-aleatoria
DEBUG=False
ALLOWED_HOSTS=*
CSRF_TRUSTED_ORIGINS=https://*.onrender.com,https://*.vercel.app

# Ligação à Base de Dados (Neon PostgreSQL ou Supabase)
DATABASE_URL=postgresql://usuario:senha@ep-seu-host.neon.tech/neondb?sslmode=require

# Integração WhatsApp (Opcional)
WHATSAPP_API_URL=
WHATSAPP_API_TOKEN=
```

---

## 🔒 Controlo de Acesso e Permissões (RBAC)

O KumbuControl opera com três níveis hierárquicos rígidos:

1. **`OPERADOR`**:
   * Abertura de sessão, registo de vendas, aplicação de descontos autorizados, consulta de stock e fecho cego.
   * Não visualiza margens de lucro, totais pré-fecho nem configurações.
2. **`DONO`**:
   * Auditoria completa da loja, reconciliação de quebras de fecho cego, cancelamento de vendas, entrada de stock e gestão da equipa de operadores.
3. **`SUPERADMIN` (Administrador da Plataforma)**:
   * Criação, monitorização, alteração de planos e bloqueio/reativação de lojas clientes em toda a rede.

---

## 📄 Licença e Direitos

Desenvolvido com excelência por **Manuel Luemba**.
Todos os direitos reservados © 2026 KumbuControl Angola.
