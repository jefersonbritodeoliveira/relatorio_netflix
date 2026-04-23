import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from fpdf import FPDF
import re
import os

# --- Configuração de Dados ---
ARQUIVO_CSV = 'NetflixViewingHistory.csv'

def extrair_info(titulo):
    match = re.search(r'(.+?): (Temporada|Parte|Volume|Minissérie|Coleção|Livro)', titulo, re.IGNORECASE)
    if match:
        return match.group(1), f"{match.group(2)}", 1
    else:
        partes = titulo.split(': ')
        if len(partes) > 1:
             return partes[0], "Filme/Único", 1
        return titulo, "Filme/Únicoo", 1

def limpar_texto(txt):
    return str(txt).encode('latin-1', 'replace').decode('latin-1')

try:
    # CORREÇÃO DA DATA: Forçando o formato Mês/Dia/Ano (padrão americano do CSV Netflix)
    df = pd.read_csv(ARQUIVO_CSV)
    df['Date'] = pd.to_datetime(df['Date'], format='%m/%d/%y') 
    df['Ano'] = df['Date'].dt.year
except Exception as e:
    print(f"Erro ao carregar arquivo: {e}")
    exit()

df[['Titulo_Principal', 'Temporada', 'Contagem']] = df.apply(
    lambda x: pd.Series(extrair_info(x['Title'])), axis=1
)

# --- Classe do PDF ---
class NetflixPDF(FPDF):
    def header(self):
        if self.page_no() == 1:
            self.set_font('Arial', 'B', 20)
            self.set_text_color(229, 9, 20)
            self.cell(0, 20, 'MEU RELATÓRIO NETFLIX', 0, 1, 'C')
            self.ln(5)

pdf = NetflixPDF()
pdf.set_auto_page_break(auto=True, margin=15)
anos = sorted(df['Ano'].unique(), reverse=True)
imagens_temporarias = []

# --- 1. Seções por Ano ---
for ano in anos:
    pdf.add_page()
    df_ano = df[df['Ano'] == ano].copy()
    
    # Gráfico Mensal
    df_ano['Mes_Num'] = df_ano['Date'].dt.month
    contagem_mensal = df_ano['Mes_Num'].value_counts().sort_index().reindex(range(1, 13)).fillna(0)
    meses_nomes = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
    
    plt.figure(figsize=(10, 4))
    sns.barplot(x=meses_nomes, y=contagem_mensal.values, color='#e50914')
    plt.title(f'Atividade Mensal em {ano}')
    plt.tight_layout()
    img_path = f'chart_{ano}.png'
    plt.savefig(img_path)
    plt.close()
    imagens_temporarias.append(img_path)

    pdf.set_font("Arial", 'B', 16)
    pdf.set_text_color(0)
    pdf.cell(0, 10, f"RESUMO DE {ano}", ln=True, border='B')
    pdf.image(img_path, x=15, y=pdf.get_y() + 5, w=180)
    pdf.ln(85)
    
    agrupado_ano = df_ano.groupby(['Date', 'Titulo_Principal', 'Temporada']).agg({'Contagem': 'sum'}).reset_index()
    agrupado_ano = agrupado_ano.sort_values(by='Date', ascending=False)
    
    pdf.set_font("Arial", 'B', 11)
    pdf.cell(0, 10, "Histórico Detalhado:", ln=True)
    pdf.set_font("Arial", size=8)
    for _, row in agrupado_ano.iterrows():
        # Exibindo no PDF como Dia/Mês/Ano para nossa leitura
        linha = f"{row['Date'].strftime('%d/%m/%Y')} | {row['Titulo_Principal']} | {row['Temporada']}: {row['Contagem']} ep(s)"
        pdf.cell(0, 5, limpar_texto(linha), ln=True, border='T')

# --- 2. Seção Índice Geral e Estatísticas ---
pdf.add_page()
pdf.set_font("Arial", 'B', 18)
pdf.set_text_color(229, 9, 20)
pdf.cell(0, 15, "COLEÇÃO COMPLETA E CURIOSIDADES", ln=True, align='C')
pdf.ln(5)

# Estatística de Ano Recorde
ano_recorde = df['Ano'].value_counts().idxmax()
total_recorde = df['Ano'].value_counts().max()
pdf.set_font("Arial", 'B', 12)
pdf.set_text_color(0)
pdf.cell(0, 10, limpar_texto(f"Ano com mais visualizações: {ano_recorde} ({total_recorde} títulos)"), ln=True)
pdf.ln(5)

# Séries
pdf.set_font("Arial", 'B', 14)
pdf.cell(0, 10, "Séries e Minisséries", ln=True)
pdf.set_font("Arial", size=10)
series_unicas = df[df['Temporada'] != "Filme/Único"].groupby('Titulo_Principal')['Temporada'].nunique().reset_index().sort_values('Titulo_Principal')

for _, row in series_unicas.iterrows():
    pdf.cell(0, 6, limpar_texto(f"- {row['Titulo_Principal']} ({row['Temporada']} temporada(s))"), ln=True)

total_series = len(series_unicas)
pdf.set_font("Arial", 'B', 10)
pdf.set_text_color(229, 9, 20)
pdf.cell(0, 10, f"Total de Séries assistidas: {total_series}", ln=True)
pdf.ln(5)

# Filmes
pdf.set_font("Arial", 'B', 14)
pdf.set_text_color(0)
pdf.cell(0, 10, "Filmes e Documentários Únicos", ln=True)
pdf.set_font("Arial", size=10)
filmes_unicos = sorted(df[df['Temporada'] == "Filme/Único"]['Titulo_Principal'].unique())

for filme in filmes_unicos:
    pdf.cell(0, 6, limpar_texto(f"- {filme}"), ln=True)

total_filmes = len(filmes_unicos)
pdf.set_font("Arial", 'B', 10)
pdf.set_text_color(229, 9, 20)
pdf.cell(0, 10, f"Total de Filmes assistidos: {total_filmes}", ln=True)

# --- 3. FINALIZAÇÃO ---
NOME_PDF = "Relatorio_Netflix_Final.pdf"
pdf.output(NOME_PDF)

for img in imagens_temporarias:
    if os.path.exists(img): os.remove(img)

print(f"Sucesso! Relatório gerado com as datas corrigidas (M/D/Y para D/M/Y).")