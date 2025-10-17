import pandas as pd
from typing import Dict, List, Tuple

# Assume que este módulo será importado por app.py

def initialize_menu_plan() -> Dict[str, List[Tuple[str, float]]]:
    """
    Define a estrutura padrão das refeições do plano dietoterápico.
    
    Retorna:
        Um dicionário onde as chaves são os nomes das refeições e os valores
        são listas vazias, prontas para armazenar (chave_alimento, gramas).
    """
    return {
        'Café da Manhã': [],
        'Lanche da Manhã': [],
        'Almoço': [],
        'Lanche da Tarde': [],
        'Jantar': [],
        'Ceia': []
    }

def calculate_protein(grams: float, protein_per_100g: float) -> float:
    """
    Calcula a quantidade total de proteína para uma porção específica.

    Args:
        grams: A quantidade do alimento em gramas (Grama).
        protein_per_100g: A quantidade de proteína em 100g do alimento.

    Retorna:
        A proteína total em gramas.
    """
    if grams is None or grams <= 0:
        return 0.0
    # Fórmula: (Gramas / 100) * Proteína (g/100g)
    return (grams / 100.0) * protein_per_100g

def create_initial_matrix(db_base: pd.DataFrame, selected_keys: List[str]) -> pd.DataFrame:
    """
    Cria a Matriz Única inicial do usuário a partir dos alimentos selecionados.

    Args:
        db_base: O DataFrame da base de dados nutricional (pureza_proteica).
        selected_keys: Lista de 'chaves' (IDs) dos alimentos selecionados pelo cliente.

    Retorna:
        Um DataFrame (Matriz Única) contendo apenas os alimentos selecionados,
        com a coluna 'Grama' inicializada em 0.0.
    """
    if not selected_keys:
        # Retorna uma matriz vazia com a estrutura correta se nada foi selecionado
        return pd.DataFrame(columns=['chave', 'Alimento', 'Categoria', 'Proteína (g/100g)', 'Grama'])

    # Filtra a base de dados para incluir apenas os itens selecionados
    user_matrix = db_base[db_base.index.isin(selected_keys)].copy()
    
    # Adiciona a coluna essencial para a definição do nutricionista
    user_matrix['Grama'] = 0.0
    
    # Prepara o DataFrame final para ser exibido e editado
    return user_matrix.reset_index()


def compile_meal_details(meal_plan: List[Tuple[str, float]], user_matrix: pd.DataFrame) -> Tuple[pd.DataFrame, float]:
    """
    Compila os detalhes nutricionais de uma refeição, calculando a proteína total.

    Args:
        meal_plan: Lista de tuplas (chave_alimento, gramas_recomendadas) para a refeição.
        user_matrix: O DataFrame da Matriz Única do usuário (com as gramas definidas).

    Retorna:
        Uma tupla contendo:
        1. Um DataFrame detalhado da refeição (Alimento, Grama, Proteína Total, etc.).
        2. A quantidade total de proteína em gramas da refeição.
    """
    meal_data = []
    total_protein = 0.0
    
    # Cria um lookup rápido para a matriz do usuário
    matrix_lookup = user_matrix.set_index('chave')

    for key, grams in meal_plan:
        if key in matrix_lookup.index:
            row = matrix_lookup.loc[key]
            
            protein_per_100g = row['Proteína (g/100g)']

            try:
                grams = float(grams)
                protein_per_100g = float(protein_per_100g)
            except Exception:
                # Caso a conversão falhe (valor nulo, string inesperada)
                grams = 0.0
                protein_per_100g = 0.0
                
            calculated_protein = calculate_protein(grams, protein_per_100g) # Usa a função de cálculo
            total_protein += calculated_protein
            
            meal_data.append({
                'Alimento': row['Alimento'],
                'Categoria': row['Categoria'],
                'Grama': grams,
                'Proteína (g/100g)': protein_per_100g,
                'Proteína Total (g)': calculated_protein
            })
    
    df_meal = pd.DataFrame(meal_data)
    return df_meal, total_protein