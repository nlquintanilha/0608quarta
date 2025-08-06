import sqlite3
import streamlit as st
import pandas as pd
from datetime import datetime
import re

class BioinformaticaDB:
    """Classe para gerenciar o banco de dados SQLite"""
    
    def __init__(self, db_name="bioinformatica.db"):
        """
        Inicializa a conexão com o banco de dados
        Args:
            db_name (str): Nome do arquivo do banco de dados
        """
        self.db_name = db_name
        self.init_database()
    
    def get_connection(self):
        """Retorna uma conexão com o banco de dados"""
        return sqlite3.connect(self.db_name)
    
    def init_database(self):
        """Cria as tabelas do banco de dados se não existirem"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Tabela de pacientes
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS pacientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                data_cadastro DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabela de sequências de DNA
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sequencias_dna (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_id INTEGER,
                sequencia_original TEXT NOT NULL,
                sequencia_rna TEXT,
                sequencia_aminoacidos TEXT,
                count_a INTEGER,
                count_t INTEGER,
                count_g INTEGER,
                count_c INTEGER,
                tamanho_sequencia INTEGER,
                data_analise DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (paciente_id) REFERENCES pacientes (id)
            )
        ''')
        
        # Tabela de sequências de referência
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sequencias_referencia (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome_referencia TEXT NOT NULL,
                sequencia TEXT NOT NULL,
                descricao TEXT,
                data_criacao DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabela de comparações
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS comparacoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sequencia_id INTEGER,
                referencia_id INTEGER,
                diferencas_nucleotideos INTEGER,
                diferencas_aminoacidos INTEGER,
                porcentagem_similaridade REAL,
                detalhes_diferencas TEXT,
                data_comparacao DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sequencia_id) REFERENCES sequencias_dna (id),
                FOREIGN KEY (referencia_id) REFERENCES sequencias_referencia (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def inserir_paciente(self, nome):
        """
        Insere um novo paciente no banco de dados
        Args:
            nome (str): Nome do paciente
        Returns:
            int: ID do paciente inserido
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO pacientes (nome) VALUES (?)", (nome,))
        paciente_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return paciente_id
    
    def inserir_sequencia_dna(self, paciente_id, sequencia_original, sequencia_rna, 
                             sequencia_aminoacidos, count_a, count_t, count_g, count_c):
        """
        Insere uma nova sequência de DNA no banco de dados
        Args:
            paciente_id (int): ID do paciente
            sequencia_original (str): Sequência de DNA original
            sequencia_rna (str): RNA mensageiro correspondente
            sequencia_aminoacidos (str): Sequência de aminoácidos
            count_a, count_t, count_g, count_c (int): Contagem de nucleotídeos
        Returns:
            int: ID da sequência inserida
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO sequencias_dna 
            (paciente_id, sequencia_original, sequencia_rna, sequencia_aminoacidos,
             count_a, count_t, count_g, count_c, tamanho_sequencia)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (paciente_id, sequencia_original, sequencia_rna, sequencia_aminoacidos,
              count_a, count_t, count_g, count_c, len(sequencia_original)))
        
        sequencia_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return sequencia_id
    
    def inserir_comparacao(self, sequencia_id, referencia_id, diferencas_nucleotideos,
                          diferencas_aminoacidos, porcentagem_similaridade, detalhes):
        """
        Insere uma nova comparação no banco de dados
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO comparacoes 
            (sequencia_id, referencia_id, diferencas_nucleotideos, 
             diferencas_aminoacidos, porcentagem_similaridade, detalhes_diferencas)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (sequencia_id, referencia_id, diferencas_nucleotideos,
              diferencas_aminoacidos, porcentagem_similaridade, detalhes))
        conn.commit()
        conn.close()

class AnaliseSequencias:
    """Classe para análise de sequências de DNA"""
    
    # Dicionário para tradução de códons (código genético)
    CODIGO_GENETICO = {
        'TTT': 'F', 'TTC': 'F', 'TTA': 'L', 'TTG': 'L',
        'TCT': 'S', 'TCC': 'S', 'TCA': 'S', 'TCG': 'S',
        'TAT': 'Y', 'TAC': 'Y', 'TAA': '*', 'TAG': '*',
        'TGT': 'C', 'TGC': 'C', 'TGA': '*', 'TGG': 'W',
        'CTT': 'L', 'CTC': 'L', 'CTA': 'L', 'CTG': 'L',
        'CCT': 'P', 'CCC': 'P', 'CCA': 'P', 'CCG': 'P',
        'CAT': 'H', 'CAC': 'H', 'CAA': 'Q', 'CAG': 'Q',
        'CGT': 'R', 'CGC': 'R', 'CGA': 'R', 'CGG': 'R',
        'ATT': 'I', 'ATC': 'I', 'ATA': 'I', 'ATG': 'M',
        'ACT': 'T', 'ACC': 'T', 'ACA': 'T', 'ACG': 'T',
        'AAT': 'N', 'AAC': 'N', 'AAA': 'K', 'AAG': 'K',
        'AGT': 'S', 'AGC': 'S', 'AGA': 'R', 'AGG': 'R',
        'GTT': 'V', 'GTC': 'V', 'GTA': 'V', 'GTG': 'V',
        'GCT': 'A', 'GCC': 'A', 'GCA': 'A', 'GCG': 'A',
        'GAT': 'D', 'GAC': 'D', 'GAA': 'E', 'GAG': 'E',
        'GGT': 'G', 'GGC': 'G', 'GGA': 'G', 'GGG': 'G'
    }
    
    @staticmethod
    def validar_sequencia_dna(sequencia):
        """
        Valida se a sequência contém apenas nucleotídeos válidos (A, T, G, C)
        Args:
            sequencia (str): Sequência de DNA
        Returns:
            bool: True se válida, False caso contrário
        """
        # Remove espaços e converte para maiúsculo
        sequencia = sequencia.strip().upper()
        # Verifica se contém apenas A, T, G, C
        return bool(re.match(r'^[ATGC]+$', sequencia))
    
    @staticmethod
    def contar_nucleotideos(sequencia):
        """
        Conta a quantidade de cada nucleotídeo na sequência
        Args:
            sequencia (str): Sequência de DNA
        Returns:
            dict: Dicionário com a contagem de cada nucleotídeo
        """
        sequencia = sequencia.upper()
        return {
            'A': sequencia.count('A'),
            'T': sequencia.count('T'),
            'G': sequencia.count('G'),
            'C': sequencia.count('C')
        }
    
    @staticmethod
    def dna_para_rna(sequencia_dna):
        """
        Converte sequência de DNA para RNA mensageiro (transcriação)
        Args:
            sequencia_dna (str): Sequência de DNA
        Returns:
            str: Sequência de RNA mensageiro
        """
        # Transcrição: T → U, mas mantemos como T para simplificar a tradução
        return sequencia_dna.upper()
    
    @staticmethod
    def rna_para_aminoacidos(sequencia_rna):
        """
        Traduz sequência de RNA para aminoácidos
        Args:
            sequencia_rna (str): Sequência de RNA
        Returns:
            str: Sequência de aminoácidos
        """
        aminoacidos = []
        # Traduz de 3 em 3 nucleotídeos (códons)
        for i in range(0, len(sequencia_rna) - 2, 3):
            codon = sequencia_rna[i:i+3]
            if codon in AnaliseSequencias.CODIGO_GENETICO:
                aminoacido = AnaliseSequencias.CODIGO_GENETICO[codon]
                # Para na primeira ocorrência de códon de parada (*)
                if aminoacido == '*':
                    break
                aminoacidos.append(aminoacido)
        
        return ''.join(aminoacidos)
    
    @staticmethod
    def comparar_sequencias(seq1, seq2):
        """
        Compara duas sequências e calcula as diferenças
        Args:
            seq1 (str): Primeira sequência
            seq2 (str): Segunda sequência
        Returns:
            tuple: (diferenças, porcentagem_similaridade, detalhes)
        """
        # Ajusta o tamanho das sequências para o menor tamanho
        tamanho_min = min(len(seq1), len(seq2))
        seq1_ajustada = seq1[:tamanho_min]
        seq2_ajustada = seq2[:tamanho_min]
        
        diferencas = 0
        posicoes_diferentes = []
        
        # Compara nucleotídeo por nucleotídeo
        for i in range(tamanho_min):
            if seq1_ajustada[i] != seq2_ajustada[i]:
                diferencas += 1
                posicoes_diferentes.append({
                    'posicao': i + 1,
                    'seq1': seq1_ajustada[i],
                    'seq2': seq2_ajustada[i]
                })
        
        # Calcula porcentagem de similaridade
        porcentagem_similaridade = ((tamanho_min - diferencas) / tamanho_min) * 100
        
        # Cria detalhes das diferenças
        detalhes = f"Diferenças em {len(posicoes_diferentes)} posições: "
        if posicoes_diferentes:
            detalhes += ", ".join([f"pos {d['posicao']}: {d['seq1']}→{d['seq2']}" 
                                 for d in posicoes_diferentes[:10]])  # Mostra apenas as primeiras 10
            if len(posicoes_diferentes) > 10:
                detalhes += f" e mais {len(posicoes_diferentes) - 10} diferenças..."
        
        return diferencas, porcentagem_similaridade, detalhes

# Interface Streamlit
def main():
    """Função principal da aplicação Streamlit"""
    
    # Configuração da página
    st.set_page_config(
        page_title="Sistema de Análise de DNA",
        page_icon="🧬",
        layout="wide"
    )
    
    # Título da aplicação
    st.title("🧬 Sistema de Análise de Sequências de DNA")
    st.markdown("**Análise Bioinformática de Sequências de DNA**")
    
    # Inicializa o banco de dados
    db = BioinformaticaDB()
    
    # Sidebar com opções
    st.sidebar.title("Menu")
    opcao = st.sidebar.selectbox(
        "Escolha uma opção:",
        ["Análise de Nova Sequência", "Adicionar Sequência de Referência", "Visualizar Dados"]
    )
    
    if opcao == "Análise de Nova Sequência":
        st.header("Nova Análise de Sequência")
        
        # Formulário para entrada de dados
        with st.form("form_analise"):
            col1, col2 = st.columns(2)
            
            with col1:
                nome_paciente = st.text_input("Nome do Paciente:", placeholder="Ex: Maria Silva")
                
            with col2:
                st.write("") # Espaçamento
            
            sequencia_dna = st.text_area(
                "Sequência de DNA:",
                placeholder="Ex: ATGAAATTTGGCATCGTAGCC",
                height=100,
                help="Digite apenas nucleotídeos válidos: A, T, G, C"
            )
            
            # Seleção da sequência de referência
            conn = db.get_connection()
            referencias_df = pd.read_sql_query("SELECT * FROM sequencias_referencia", conn)
            conn.close()
            
            if not referencias_df.empty:
                referencia_selecionada = st.selectbox(
                    "Sequência de Referência para Comparação:",
                    options=referencias_df['id'].tolist(),
                    format_func=lambda x: referencias_df[referencias_df['id'] == x]['nome_referencia'].iloc[0]
                )
            else:
                st.warning("⚠️ Nenhuma sequência de referência encontrada. Adicione uma primeiro!")
                referencia_selecionada = None
            
            # Botão de análise
            submitted = st.form_submit_button("🔬 Realizar Análise", type="primary")
            
            if submitted:
                # Validações
                if not nome_paciente.strip():
                    st.error("❌ Nome do paciente é obrigatório!")
                    return
                
                if not sequencia_dna.strip():
                    st.error("❌ Sequência de DNA é obrigatória!")
                    return
                
                sequencia_dna = sequencia_dna.strip().upper()
                
                if not AnaliseSequencias.validar_sequencia_dna(sequencia_dna):
                    st.error("❌ Sequência de DNA inválida! Use apenas A, T, G, C")
                    return
                
                # Realizar análises
                with st.spinner("Realizando análises..."):
                    # 1. Inserir paciente
                    paciente_id = db.inserir_paciente(nome_paciente)
                    
                    # 2. Análises da sequência
                    contagem = AnaliseSequencias.contar_nucleotideos(sequencia_dna)
                    sequencia_rna = AnaliseSequencias.dna_para_rna(sequencia_dna)
                    sequencia_aminoacidos = AnaliseSequencias.rna_para_aminoacidos(sequencia_rna)
                    
                    # 3. Inserir sequência no banco
                    sequencia_id = db.inserir_sequencia_dna(
                        paciente_id, sequencia_dna, sequencia_rna, sequencia_aminoacidos,
                        contagem['A'], contagem['T'], contagem['G'], contagem['C']
                    )
                    
                    # 4. Comparação com referência (se disponível)
                    if referencia_selecionada:
                        conn = db.get_connection()
                        referencia = pd.read_sql_query(
                            "SELECT * FROM sequencias_referencia WHERE id = ?", 
                            conn, params=(referencia_selecionada,)
                        )
                        conn.close()
                        
                        if not referencia.empty:
                            seq_ref = referencia.iloc[0]['sequencia']
                            diferencas_nt, similaridade, detalhes = AnaliseSequencias.comparar_sequencias(
                                sequencia_dna, seq_ref
                            )
                            
                            # Comparação de aminoácidos
                            aa_ref = AnaliseSequencias.rna_para_aminoacidos(seq_ref)
                            diferencas_aa, _, _ = AnaliseSequencias.comparar_sequencias(
                                sequencia_aminoacidos, aa_ref
                            )
                            
                            # Inserir comparação no banco
                            db.inserir_comparacao(
                                sequencia_id, referencia_selecionada, diferencas_nt,
                                diferencas_aa, similaridade, detalhes
                            )
                
                st.success("✅ Análise realizada com sucesso!")
                
                # Exibir resultados
                st.subheader("📊 Resultados da Análise")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("### Informações Gerais")
                    st.write(f"**Paciente:** {nome_paciente}")
                    st.write(f"**ID do Paciente:** {paciente_id}")
                    st.write(f"**Tamanho da Sequência:** {len(sequencia_dna)} nucleotídeos")
                    
                    st.markdown("### Contagem de Nucleotídeos")
                    for nucleotideo, quantidade in contagem.items():
                        porcentagem = (quantidade / len(sequencia_dna)) * 100
                        st.write(f"**{nucleotideo}:** {quantidade} ({porcentagem:.1f}%)")
                
                with col2:
                    st.markdown("### Sequências")
                    st.write(f"**DNA:** `{sequencia_dna[:50]}{'...' if len(sequencia_dna) > 50 else ''}`")
                    st.write(f"**RNA:** `{sequencia_rna[:50]}{'...' if len(sequencia_rna) > 50 else ''}`")
                    st.write(f"**Aminoácidos:** `{sequencia_aminoacidos[:30]}{'...' if len(sequencia_aminoacidos) > 30 else ''}`")
                    
                    if referencia_selecionada and 'similaridade' in locals():
                        st.markdown("### Comparação com Referência")
                        st.write(f"**Similaridade:** {similaridade:.2f}%")
                        st.write(f"**Diferenças (nucleotídeos):** {diferencas_nt}")
                        st.write(f"**Diferenças (aminoácidos):** {diferencas_aa}")
    
    elif opcao == "Adicionar Sequência de Referência":
        st.header("Adicionar Sequência de Referência")
        
        with st.form("form_referencia"):
            nome_ref = st.text_input("Nome da Referência:", placeholder="Ex: Gene BRCA1 Wild Type")
            sequencia_ref = st.text_area("Sequência de DNA:", height=100)
            descricao = st.text_area("Descrição:", placeholder="Descrição da sequência de referência")
            
            submitted = st.form_submit_button("➕ Adicionar Referência", type="primary")
            
            if submitted:
                if not nome_ref.strip() or not sequencia_ref.strip():
                    st.error("❌ Nome e sequência são obrigatórios!")
                    return
                
                sequencia_ref = sequencia_ref.strip().upper()
                
                if not AnaliseSequencias.validar_sequencia_dna(sequencia_ref):
                    st.error("❌ Sequência de DNA inválida! Use apenas A, T, G, C")
                    return
                
                # Inserir no banco
                conn = db.get_connection()
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO sequencias_referencia (nome_referencia, sequencia, descricao)
                    VALUES (?, ?, ?)
                ''', (nome_ref, sequencia_ref, descricao))
                conn.commit()
                conn.close()
                
                st.success("✅ Sequência de referência adicionada com sucesso!")
    
    elif opcao == "Visualizar Dados":
        st.header("Visualização dos Dados")
        
        # Pacientes e suas sequências
        conn = db.get_connection()
        
        # Query para buscar dados completos
        query = '''
            SELECT 
                p.nome as paciente,
                s.sequencia_original,
                s.count_a, s.count_t, s.count_g, s.count_c,
                s.tamanho_sequencia,
                s.data_analise,
                COALESCE(c.porcentagem_similaridade, 0) as similaridade,
                COALESCE(c.diferencas_nucleotideos, 0) as diferencas_nt
            FROM pacientes p
            LEFT JOIN sequencias_dna s ON p.id = s.paciente_id
            LEFT JOIN comparacoes c ON s.id = c.sequencia_id
            ORDER BY s.data_analise DESC
        '''
        
        dados = pd.read_sql_query(query, conn)
        conn.close()
        
        if not dados.empty:
            st.subheader("📋 Dados dos Pacientes")
            
            # Exibir tabela
            st.dataframe(
                dados[['paciente', 'tamanho_sequencia', 'count_a', 'count_t', 
                       'count_g', 'count_c', 'similaridade', 'data_analise']],
                use_container_width=True
            )
            
            # Gráficos
            st.subheader("📈 Análises Gráficas")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Gráfico de barras - Composição média
                composicao_media = {
                    'A': dados['count_a'].mean(),
                    'T': dados['count_t'].mean(),
                    'G': dados['count_g'].mean(),
                    'C': dados['count_c'].mean()
                }
                
                st.bar_chart(composicao_media)
                st.caption("Composição média de nucleotídeos")
            
            with col2:
                # Distribuição de tamanhos
                st.line_chart(dados.set_index('paciente')['tamanho_sequencia'])
                st.caption("Tamanho das sequências por paciente")
        
        else:
            st.info("📊 Nenhum dado encontrado. Realize algumas análises primeiro!")

# Execução da aplicação
if __name__ == "__main__":
    main()