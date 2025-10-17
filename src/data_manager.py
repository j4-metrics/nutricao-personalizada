import pandas as pd
import json
import os
from typing import Dict, List

# --- Funções de Ajuda e Inicialização ---

def load_base_nutricional():
    """
    Carrega a base nutricional a partir de 'data/alimentos_base.csv'.
    Ajuste 'sep' se o separador do seu CSV for diferente de ';'.
    """
    try:
        df = pd.read_csv(
            os.path.join('data', 'alimentos_base.csv'), 
            sep=';',
            encoding='latin-1'
            )
        
        df['Proteína (g/100g)'] = pd.to_numeric(
            df['Proteína (g/100g)'], 
            errors='coerce' # Converte valores não-numéricos (se houver) para NaN
        )

        df = df.dropna(subset=['Proteína (g/100g)'])

        if 'chave' in df.columns:
            return df.set_index('chave')
        return df
    except FileNotFoundError:
        print("ERRO: Arquivo 'data/alimentos_base.csv' não encontrado.")
        return pd.DataFrame()


def load_user_matrix(user_id: str) -> pd.DataFrame or None:
    """
    Carrega o DataFrame da Matriz Única do usuário. Retorna None se não existir.
    """
    load_dir = os.path.join('data', 'clientes')
    filename = f'{user_id}_matriz.json' 
    load_path = os.path.join(load_dir, filename)
    
    if os.path.exists(load_path):
        # O DataFrame foi salvo com orient='records'
        df = pd.read_json(load_path, orient='records') 
        
        # O DataFrame deve ser indexado pela 'chave'
        if 'chave' in df.columns:
            return df.set_index('chave')
        return df
        
    return None


def save_user_matrix(user_id: str, matrix_df: pd.DataFrame):
    """
    Salva o DataFrame da Matriz Única do usuário em data/clientes/{user_id}_matriz.json.
    """
    
    # Garante que o diretório existe
    save_dir = os.path.join('data', 'clientes')
    os.makedirs(save_dir, exist_ok=True)
    
    # Define nome do arquivo baseado no user_id
    filename = f'{user_id}_matriz.json' 
    save_path = os.path.join(save_dir, filename)
    
    # Salva o DataFrame
    matrix_df.to_json(save_path, orient='records', force_ascii=False, indent=2)