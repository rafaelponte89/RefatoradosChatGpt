
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image,
    Frame,
    PageTemplate,
    TableStyle, 
    Table
)
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib import colors
import io
from django.http import HttpResponse
from datetime import datetime
from functools import partial
from .configuracoes import retornarNomeMes
from .calculos import calcular_data_pedido
from rh.models.registro_falta import RegistroFalta
from datetime import datetime
from aluno.utils.obter_cabecalho import obter_caminho_imagem_cabecalho
 # -----------------------------------------------------
    # CABEÇALHO COM IMAGEM (FORMA CORRETA)
    # -----------------------------------------------------


HEADER_IMG = Image(
        obter_caminho_imagem_cabecalho(),
        width=500,
        height=120,
    )

STR_TO_BOOL = {
        'sim': True,
        'nao': False
}

def gerar_relatorio_faltas_descritivo(
    data_inicial,
    data_final,
    efetivo,
    publico
):
    registros = (
        RegistroFalta.objects
        .filter(data__range=(data_inicial, data_final))
        .select_related('pessoa', 'falta')
        .order_by('pessoa__nome', 'falta__descricao', 'data')
    )

    if efetivo in ('sim', 'nao'):
        registros = registros.filter(pessoa__efetivo=(efetivo == 'sim'))

    if publico in ('sim', 'nao'):
        registros = registros.filter(pessoa__func_publico=(publico == 'sim'))
    
    dados_agrupados = {}

    for registro in registros:
        pessoa = registro.pessoa

        dados_agrupados.setdefault(pessoa.id, {
            'matricula': pessoa.id,
            'nome': pessoa.nome,
            'faltas': []
        })

        dados_agrupados[pessoa.id]['faltas'].append({
            'data': registro.data,
            'tipo': registro.falta.descricao,
            'qtd_dias': registro.qtd_dias
        })

    total_funcionarios = len(dados_agrupados)

    return dados_agrupados, total_funcionarios

       
    
def requerimento_abonada(servidor_nome, servidor_matricula, setor_lotacao, data_formatada, data_falta):
    
    data_pedido = calcular_data_pedido(data_falta)
    
    buffer = io.BytesIO()
    # -----------------------------------------------------
    # ESTILOS
    # -----------------------------------------------------
    # Mantendo apenas os estilos necessários e adaptando o alinhamento
    corpo = ParagraphStyle(
        name="Corpo",
        fontSize=14,
        alignment=4,  # Justificado
        firstLineIndent=1.5 * cm, # Remove o recuo da primeira linha
        spaceBefore=15,
        leading=24,
    )
    
    titulo = ParagraphStyle(
        name="Titulo",
        fontSize=18,
        alignment=1,  # Centralizado
        spaceAfter=40,
        
    )

    style_direita = ParagraphStyle(
        name="Direita",
        fontSize=14,
        alignment=2,  # Direita
        spaceBefore=1,
        spaceAfter=1,
    )

    style_assinatura = ParagraphStyle(
        name="Assinatura",
        fontSize=12,
        alignment=1, # Centralizado
        spaceBefore=10,
        spaceAfter=5,
    )
    
    style_autorizacao = ParagraphStyle(
        name="Autorizacao",
        fontSize=12,
        alignment=0, # Esquerda
        spaceBefore=15,
        spaceAfter=25,
        leftIndent=1.5*cm,
    )

    # -----------------------------------------------------
    # DOCUMENTO BASE
    # -----------------------------------------------------
    pdf = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin= 6 * cm,
        bottomMargin=2 * cm,
    )
    
    frame = Frame(
        pdf.leftMargin,
        pdf.bottomMargin,
        pdf.width,
        pdf.height,
        id="normal",
    )

    # Não incluiremos o cabeçalho de imagem para simplificar, 
    # -----------------------------------------------------

   

    def header(canvas, doc, img):
        canvas.saveState()
        img.drawOn(canvas, doc.leftMargin, A4[1] - 150)
        canvas.restoreState()

    template = PageTemplate(
        id="template",
        frames=frame,
        onPage=partial(header, img=HEADER_IMG),
    )

    pdf.addPageTemplates([template])

    # -----------------------------------------------------
    # CONTEÚDO DO PDF
    # -----------------------------------------------------
    story = []

    # Título
    story.append(Paragraph("<b><u>REQUERIMENTO DE FALTA ABONADA</u></b>", titulo))

    # Corpo do Requerimento
    texto_requerimento = f"""
    Eu, <b>{servidor_nome}</b>, matrícula nº.: <b>{servidor_matricula}</b>, lotado(a) 
     {setor_lotacao}, venho através deste, nos devidos termos da Lei nº. 
    3.841 de 06 de Dezembro de 2011, solicitar autorização para gozo de 
    uma falta abonada, na data de <b>{data_formatada}</b>.
    """
    story.append(Paragraph(texto_requerimento, corpo))
    
    story.append(Spacer(1, 10))

    # [cite_start]Termos em que, pede deferimento [cite: 7]
    story.append(Paragraph("Termos em que, pede deferimento.", corpo))

    story.append(Spacer(1, 40))

    # [cite_start]Data do Pedido (Orlândia, [cite: 8])
    data_emissao = Paragraph(
        f"Orlândia, {data_pedido.day} de {retornarNomeMes(data_pedido.month)} de {data_pedido.year}.",
        style_direita,
    )
    story.append(data_emissao)

    story.append(Spacer(1, 50))
    
    # [cite_start]Assinatura do Funcionário 
    story.append(
        Paragraph(
            f"""____________________________________________<br/>
            (ASSINATURA DO FUNCIONÁRIO/SERVIDOR)""",
            style_assinatura,
        )
    )
    
    story.append(Spacer(1, 50))

    # [cite_start]Autorização/Deferimento [cite: 11]
    # Usando uma tabela ou combinação de parágrafos para simular os campos de deferimento/assinatura
    # Aqui optamos por parágrafos para manter a simplicidade com reportlab's flowables
    
    # Campo Deferido/Indeferido (Opcional)
    story.append(
        Paragraph(
            "Deferido (  ) &nbsp; &nbsp; &nbsp; &nbsp; Indeferido (  )",
            style_autorizacao,
        )
    )

    # Assinatura do Superior Imediato
    story.append(
        Paragraph(
            """__________________________________<br/>
            Superior Imediato/Diretor(a)""",
            style_autorizacao,
        )
    )
    
    # [cite_start]Data da Autorização [cite: 12]
    story.append(
        Paragraph(
            "<br/><br/><br/><br/>Orlândia, ____ de ________________ de ______.",
            style_autorizacao,
        )
    )

    # -----------------------------------------------------
    # GERAR PDF
    # -----------------------------------------------------
    pdf.build(story)

   
    return buffer

def _agrupar_faltas_por_pessoa(faltas_qs):
    pessoas_com_falta = {}

    for falta in faltas_qs:
        pessoa = falta.pessoa
        pessoa_id = pessoa.id

        if pessoa_id not in pessoas_com_falta:
            pessoas_com_falta[pessoa_id] = {
                'matricula': pessoa.id,
                'nome': pessoa.nome,
                'cargo': pessoa.cargo,
                'efetivo': "Efetivo" if pessoa.efetivo else "Contratado",
                'faltas': [],
            }

        pessoas_com_falta[pessoa_id]['faltas'].append(falta)

    return pessoas_com_falta


def _desenhar_cabecalho_relatorio(pdf_canvas, largura, y, titulo, data_inicio, data_fim):
    pdf_canvas.setFont("Helvetica-Bold", 14)
    pdf_canvas.drawCentredString(
        largura / 2, y, f"Relatório de Faltas - {titulo}"
    )

    y_texto = y - 1 * cm
    pdf_canvas.setFont("Helvetica", 10)
    periodo = (
        f"Período: {data_inicio.strftime('%d/%m/%Y')} até "
        f"{data_fim.strftime('%d/%m/%Y')}"
    )
    pdf_canvas.drawCentredString(largura / 2, y_texto, periodo)
    return y_texto - 1 * cm


def _nova_pagina_relatorio(pdf_canvas, altura, largura, titulo, data_inicio, data_fim):
    pdf_canvas.showPage()
    y = altura - 2 * cm
    return _desenhar_cabecalho_relatorio(
        pdf_canvas, largura, y, titulo, data_inicio, data_fim
    )


def _texto_identificacao_pessoa(pessoa_data):
    return (
        f"{pessoa_data['matricula']} - {pessoa_data['nome']} "
        f"({pessoa_data['cargo']} : {pessoa_data['efetivo']})"
    )


def _desenhar_identificacao_pessoa(pdf_canvas, pessoa_data, margem_x, y):
    pdf_canvas.setFont("Helvetica-Bold", 10)
    pdf_canvas.setFillColor(colors.darkblue)
    pdf_canvas.drawString(
        margem_x, y, _texto_identificacao_pessoa(pessoa_data)
    )
    pdf_canvas.setFillColor(colors.black)
    return y - 0.8 * cm


def _desenhar_cabecalho_tabela_faltas(pdf_canvas, margem_x, y, col_widths):
    pdf_canvas.setFont("Helvetica", 9)
    pdf_canvas.setFillColor(colors.grey)
    pdf_canvas.rect(
        margem_x, y, sum(col_widths), 0.5 * cm, fill=True, stroke=False
    )
    pdf_canvas.setFillColor(colors.white)

    cabecalhos = ("Data", "Tipo", "Dias")
    posicoes = (
        margem_x + 0.2 * cm,
        margem_x + col_widths[0] + 0.2 * cm,
        margem_x + col_widths[0] + col_widths[1] + 0.2 * cm,
    )

    for posicao, texto in zip(posicoes, cabecalhos):
        pdf_canvas.drawString(posicao, y + 0.15 * cm, texto)

    return y - 0.5 * cm


def _desenhar_linha_falta(pdf_canvas, falta, margem_x, y, col_widths, alternar):
    cor_fundo = colors.whitesmoke if alternar else colors.lightgrey
    pdf_canvas.setFillColor(cor_fundo)
    pdf_canvas.rect(
        margem_x, y, sum(col_widths), 0.4 * cm, fill=True, stroke=False
    )

    pdf_canvas.setFillColor(colors.black)
    pdf_canvas.setFont("Helvetica", 9)
    valores = (
        falta.data.strftime('%d/%m/%Y'),
        falta.falta.descricao,
        str(falta.qtd_dias),
    )
    posicoes = (
        margem_x + 0.2 * cm,
        margem_x + col_widths[0] + 0.2 * cm,
        margem_x + col_widths[0] + col_widths[1] + 0.2 * cm,
    )

    for posicao, valor in zip(posicoes, valores):
        pdf_canvas.drawString(posicao, y + 0.1 * cm, valor)

    return y - 0.4 * cm


def _desenhar_faltas_pessoa(
    pdf_canvas, pessoa_data, margem_x, y, col_widths,
    altura, largura, titulo, data_inicio, data_fim
):
    y = _desenhar_identificacao_pessoa(
        pdf_canvas, pessoa_data, margem_x, y
    )
    y = _desenhar_cabecalho_tabela_faltas(
        pdf_canvas, margem_x, y, col_widths
    )

    alternar = False
    for falta in pessoa_data['faltas']:
        if y <= 3 * cm:
            y = _nova_pagina_relatorio(
                pdf_canvas, altura, largura, titulo, data_inicio, data_fim
            )
            y = _desenhar_identificacao_pessoa(
                pdf_canvas, pessoa_data, margem_x, y
            )
            y = _desenhar_cabecalho_tabela_faltas(
                pdf_canvas, margem_x, y, col_widths
            )

        y = _desenhar_linha_falta(
            pdf_canvas, falta, margem_x, y, col_widths, alternar
        )
        alternar = not alternar

    return y - 0.4 * cm


def _obter_filtros_relatorio(efetivo, publico):
    if efetivo == 'sim':
        efetivo = True
        titulo = "Efetivos"
    elif efetivo == 'nao':
        efetivo = False
        titulo = "Contratados"
    else:
        titulo = "Outros Funcionários"

    if publico == 'sim':
        publico = True
    else:
        publico = False
        titulo = "Outros Funcionários"

    # No fluxo original, a condição "ambos" define o título depois
    # da conversão do filtro de funcionário público.
    if efetivo == 'ambos':
        titulo = "Efetivos e Contratados"

    return efetivo, publico, titulo


def _consultar_faltas_relatorio(data_inicio, data_fim, efetivo, publico):
    faltas_qs = (
        RegistroFalta.objects
        .filter(data__range=(data_inicio, data_fim))
        .select_related('pessoa', 'falta')
        .filter(pessoa__func_publico=publico)
    )

    if efetivo != 'ambos':
        faltas_qs = faltas_qs.filter(pessoa__efetivo=efetivo)

    return faltas_qs.order_by(
        'pessoa__nome', 'falta__descricao', 'data'
    )


def gerar_relatorio_faltas_descritivo_pdf(data_inicio_str, data_fim_str, efetivo, publico):
    if not data_inicio_str or not data_fim_str:
        return HttpResponse("Informe a data inicial e final.", status=400)

    try:
        data_inicio = datetime.strptime(data_inicio_str, '%Y-%m-%d')
        data_fim = datetime.strptime(data_fim_str, '%Y-%m-%d')
    except ValueError:
        return HttpResponse("Formato de data inválido. Use YYYY-MM-DD.", status=400)

    efetivo, publico, titulo = _obter_filtros_relatorio(efetivo, publico)
    faltas_qs = _consultar_faltas_relatorio(
        data_inicio, data_fim, efetivo, publico
    )
    pessoas_com_falta = _agrupar_faltas_por_pessoa(faltas_qs)

    buffer = io.BytesIO()
    pdf_canvas = canvas.Canvas(buffer, pagesize=A4)
    largura, altura = A4
    margem_x = 2 * cm
    y = _desenhar_cabecalho_relatorio(
        pdf_canvas, largura, altura - 2 * cm,
        titulo, data_inicio, data_fim
    )

    col_widths = [3.5 * cm, 8 * cm, 2 * cm]

    for pessoa_data in pessoas_com_falta.values():
        if y <= 3 * cm:
            y = _nova_pagina_relatorio(
                pdf_canvas, altura, largura, titulo, data_inicio, data_fim
            )

        y = _desenhar_faltas_pessoa(
            pdf_canvas, pessoa_data, margem_x, y, col_widths,
            altura, largura, titulo, data_inicio, data_fim
        )

    if y <= 3 * cm:
        y = _nova_pagina_relatorio(
            pdf_canvas, altura, largura, titulo, data_inicio, data_fim
        )

    pdf_canvas.setFont("Helvetica-Bold", 11)
    pdf_canvas.drawString(
        margem_x, y,
        f"Total de funcionários com faltas: {len(pessoas_com_falta)}"
    )

    pdf_canvas.save()
    buffer.seek(0)
    return buffer


def buscar_faltas_geral(
    data_inicio,
    data_fim,
    faltas_selecionadas=None,
    cargos_selecionados=None,
    efetivo=None,
    ativo=None,
):
    qs = (
        RegistroFalta.objects
        .select_related('pessoa', 'falta')
        .filter(data__range=(data_inicio, data_fim))
    )

    if faltas_selecionadas:
        qs = qs.filter(falta__in=faltas_selecionadas)

    if cargos_selecionados:
        qs = qs.filter(pessoa__cargo__in=cargos_selecionados)

    if efetivo in STR_TO_BOOL:
        qs = qs.filter(pessoa__efetivo=STR_TO_BOOL[efetivo])

    if ativo in STR_TO_BOOL:
        qs = qs.filter(pessoa__ativo=STR_TO_BOOL[ativo])

    return qs

def gerar_relatorio_abono(servidor, ano):
    pass
    