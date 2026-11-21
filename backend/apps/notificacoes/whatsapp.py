import logging
import os
import httpx

logger = logging.getLogger("kumbucontrol.whatsapp")

def formatar_moeda(valor):
    """Formata valor em Kwanzas: ex: 150.000,00 Kz"""
    try:
        val_float = float(valor)
        return f"{val_float:,.2f} Kz".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return f"{valor} Kz"

def enviar_alerta_whatsapp(telefone_destinatario: str, mensagem: str):
    """
    Envia alerta formatado via WhatsApp.
    Se WHATSAPP_API_URL e WHATSAPP_API_TOKEN estiverem definidos, faz o POST HTTP.
    Caso contrário, registra no console com visualização limpa.
    """
    api_url = os.getenv("WHATSAPP_API_URL")
    api_token = os.getenv("WHATSAPP_API_TOKEN")

    try:
        print("\n" + "="*50)
        print(f"[DISPARO WHATSAPP PARA: {telefone_destinatario}]")
        print(mensagem.encode('ascii', errors='replace').decode('ascii'))
        print("="*50 + "\n")
    except Exception as e:
        logger.info(f"WhatsApp para {telefone_destinatario}: mensagem gerada.")

    if api_url and api_token:
        try:
            payload = {
                "number": telefone_destinatario.replace("+", "").replace(" ", ""),
                "text": mensagem
            }
            headers = {"Authorization": f"Bearer {api_token}"}
            with httpx.Client(timeout=10) as client:
                response = client.post(api_url, json=payload, headers=headers)
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Erro ao disparar WhatsApp real: {e}")
            return False
    return True


def notificar_fecho_cego(sessao_caixa):
    """Dispara o relatório de auditoria de fecho cego para o WhatsApp do Dono com produtos vendidos e sangrias"""
    empresa = sessao_caixa.empresa
    telefone_dono = empresa.telefone_dono
    
    status_emoji = "✅ CAIXA BATEU CERTO!"
    aviso_diferenca = ""
    
    diff_total = float(sessao_caixa.diferenca_total)
    diff_dinheiro = float(sessao_caixa.diferenca_dinheiro)
    
    if diff_total < 0:
        status_emoji = "🚨 ATENÇÃO: QUEBRA DE CAIXA (FALTA DINHEIRO)"
        aviso_diferenca = f"\n⚠️ *FALTA NO CAIXA:* {formatar_moeda(abs(diff_total))}\n   - Em Dinheiro Vivo: {formatar_moeda(diff_dinheiro)}"
    elif diff_total > 0:
        status_emoji = "⚠️ SOBRA NO CAIXA (VALOR EXTRA DECLARADO)"
        aviso_diferenca = f"\n⚠️ *SOBROU:* +{formatar_moeda(diff_total)}"

    data_str = sessao_caixa.data_fecho.strftime("%d/%m/%Y às %H:%M") if sessao_caixa.data_fecho else "Agora"

    # Resumo dos produtos vendidos nesta sessão
    from collections import defaultdict
    itens_agrupados = defaultdict(lambda: {"qtd": 0, "total": 0.0})
    for v in sessao_caixa.vendas.filter(status='CONCLUIDA'):
        for it in v.itens.all():
            itens_agrupados[it.nome_produto]["qtd"] += it.quantidade
            itens_agrupados[it.nome_produto]["total"] += float(it.subtotal)

    top_produtos_str = ""
    if itens_agrupados:
        top_produtos = sorted(itens_agrupados.items(), key=lambda x: x[1]["qtd"], reverse=True)[:5]
        top_produtos_str = "\n📦 *Top Produtos Vendidos no Turno:*\n"
        for nome, dados in top_produtos:
            top_produtos_str += f"  • {dados['qtd']}x {nome} ({formatar_moeda(dados['total'])})\n"

    total_sangrias_val = float(sessao_caixa.total_sangrias or 0)
    sangria_str = f"• (-) Saídas / Sangrias de Caixa: {formatar_moeda(total_sangrias_val)}\n" if total_sangrias_val > 0 else ""

    dinheiro_esperado = float(sessao_caixa.dinheiro_sistema) + float(sessao_caixa.saldo_inicial) - total_sangrias_val

    msg = f"""📊 *KumbuControl - Relatório de Fecho de Caixa*
🏪 *Loja:* {empresa.nome}
👤 *Operador:* {sessao_caixa.operador.username}
🕒 *Fechado em:* {data_str}

━━━━━━━━━━━━━━━━━━━━
{status_emoji}
{aviso_diferenca}
━━━━━━━━━━━━━━━━━━━━
💰 *Valores Registados no Sistema:*
• Vendas em Dinheiro: {formatar_moeda(sessao_caixa.dinheiro_sistema)}
• Vendas em TPA/Express: {formatar_moeda(sessao_caixa.tpa_sistema)}
• Fundo de Maneio Inicial: {formatar_moeda(sessao_caixa.saldo_inicial)}
{sangria_str}• *Dinheiro Físico Esperado na Gaveta:* {formatar_moeda(dinheiro_esperado)}
• *TPA/Express Esperado:* {formatar_moeda(sessao_caixa.tpa_sistema)}

📥 *Valores Declarados pelo Operador (Cego):*
• Dinheiro Físico Contado: {formatar_moeda(sessao_caixa.dinheiro_declarado or 0)}
• Comprovativos TPA: {formatar_moeda(sessao_caixa.tpa_declarado or 0)}
• *Total Entregue:* {formatar_moeda(sessao_caixa.total_declarado or 0)}
{top_produtos_str}
📝 *Observação:* {sessao_caixa.observacoes or 'Nenhuma observação registada.'}
"""
    return enviar_alerta_whatsapp(telefone_dono, msg)


def notificar_sangria(sangria):
    """Dispara alerta imediato se houver uma sangria / retirada de dinheiro do caixa"""
    empresa = sangria.empresa
    telefone_dono = empresa.telefone_dono
    
    msg = f"""💸 *ALERTA KUMBUCONTROL: SAÍDA / SANGRIA DE CAIXA*
🏪 *Loja:* {empresa.nome}
👤 *Operador:* {sangria.operador.username}
🕒 *Hora:* {sangria.data_hora.strftime("%H:%M:%S")}

💵 *Valor Retirado:* {formatar_moeda(sangria.valor)}
📝 *Motivo Declarado:* {sangria.motivo}
📂 *Caixa:* #{sangria.sessao_caixa.id}

ℹ️ Este valor foi abatido automaticamente do dinheiro físico esperado no fecho cego.
"""
    return enviar_alerta_whatsapp(telefone_dono, msg)


def notificar_venda_cancelada(venda, motivo):
    """Dispara alerta imediato se uma venda for cancelada"""
    empresa = venda.empresa
    telefone_dono = empresa.telefone_dono
    
    msg = f"""🚨 *ALERTA KUMBUCONTROL: VENDA CANCELADA!*
🏪 *Loja:* {empresa.nome}
👤 *Operador:* {venda.operador.username}
🕒 *Hora:* {venda.data_hora.strftime("%H:%M:%S")}

❌ *Venda #{venda.id} de {formatar_moeda(venda.total)} foi cancelada.*
📝 *Motivo alegado:* {motivo or 'Sem motivo informado.'}

⚠️ Verifique com o funcionário para garantir que o produto não saiu da loja!
"""
    return enviar_alerta_whatsapp(telefone_dono, msg)
