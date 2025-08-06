
    PACIENTES {
        int id PK "Chave primária autoincremental"
        text nome "Nome do paciente"
        datetime data_cadastro "Data e hora do cadastro"
    }
    
    SEQUENCIAS_DNA {
        int id PK "Chave primária autoincremental"
        int paciente_id FK "Referência ao paciente"
        text sequencia_original "Sequência de DNA original"
        text sequencia_rna "RNA mensageiro correspondente"
        text sequencia_aminoacidos "Sequência de aminoácidos traduzida"
        int count_a "Quantidade de Adenina"
        int count_t "Quantidade de Timina"
        int count_g "Quantidade de Guanina"
        int count_c "Quantidade de Citosina"
        int tamanho_sequencia "Tamanho total da sequência"
        datetime data_analise "Data e hora da análise"
    }
    
    SEQUENCIAS_REFERENCIA {
        int id PK "Chave primária autoincremental"
        text nome_referencia "Nome da sequência referência"
        text sequencia "Sequência de DNA de referência"
        text descricao "Descrição da sequência"
        datetime data_criacao "Data de criação"
    }
    
    COMPARACOES {
        int id PK "Chave primária autoincremental"
        int sequencia_id FK "Referência à sequência do paciente"
        int referencia_id FK "Referência à sequência de referência"
        int diferencas_nucleotideos "Número de diferenças nos nucleotídeos"
        int diferencas_aminoacidos "Número de diferenças nos aminoácidos"
        float porcentagem_similaridade "Porcentagem de similaridade"
        text detalhes_diferencas "Detalhes das diferenças encontradas"
        datetime data_comparacao "Data e hora da comparação"
    }
    
    PACIENTES ||--o{ SEQUENCIAS_DNA : "possui"
    SEQUENCIAS_DNA ||--o{ COMPARACOES : "é comparada"
    SEQUENCIAS_REFERENCIA ||--o{ COMPARACOES : "serve como referência"