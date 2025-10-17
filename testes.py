import streamlit as st
import pandas as pd
import json
import os

# --- Funções de Ajuda e Inicialização ---

def load_data_from_pureza_proteica():
    """Simula o carregamento da sua tabela 'pureza_proteica' como base de dados."""
    # Usando os dados do seu arquivo 'matriz_nutricional_ia.xlsx - pureza_proteica.csv'
    data = {
        'chave': ['frango', 'peixe', 'patinho', 'ovos', 'whey', 'arroz branco', 'macarrao', 'macaxeira', 'brocolis', 'banana'],
        'Alimento': ['Frango (peito cozido)', 'Peixe (cozido)', 'Patinho (cozido)', 'Ovos (cozidos)', 'Whey protein (pó)', 'Arroz branco (cozido)', 'Macarrão (cozido)', 'Macaxeira (aipim cozido)', 'Brócolis', 'Banana'],
        'Proteína (g/100g)': [30, 20, 26, 13, 80, 2.5, 5, 1, 3, 1],
        'Categoria': ['Proteína', 'Proteína', 'Proteína', 'Proteína', 'Proteína', 'Carboidrato', 'Carboidrato', 'Carboidrato', 'Vegetal', 'Fruta']
    }
    return pd.DataFrame(data).set_index('chave')

def initialize_user_matrix(db_base):
    """Inicializa a matriz única do cliente na Session State do Streamlit."""
    if 'user_matrix' not in st.session_state:
        # A matriz inicial do cliente contém todos os alimentos, com a coluna 'Grama' vazia
        st.session_state.user_matrix = db_base.copy()
        st.session_state.user_matrix['Grama'] = 0.0
        st.session_state.user_matrix = st.session_state.user_matrix.reset_index()

def initialize_menu_plan():
    """Inicializa o plano de refeições (cardápio) na Session State."""
    if 'menu_plan' not in st.session_state:
        # Estrutura do cardápio: Refeição e lista de alimentos (chave, grama)
        st.session_state.menu_plan = {
            'Café da Manhã': [],
            'Lanche da Manhã': [],
            'Almoço': [],
            'Lanche da Tarde': [],
            'Jantar': [],
            'Ceia': []
        }

# --- Interface Gráfica (Páginas) ---

def page_client_selection(db_base):
    """Página para o usuário selecionar seus alimentos (Criação da Matriz Única)."""
    st.header("1. Seleção Inicial de Alimentos (Cliente)")
    st.markdown("Selecione todos os alimentos que você costuma consumir em sua dieta. Estes formarão sua matriz única.")

    # Multi-seleção com todos os alimentos da base de dados
    all_foods = db_base['Alimento'].tolist()
    selected_foods_names = st.multiselect(
        "Selecione seus alimentos preferidos:",
        options=all_foods,
        default=[]
    )
    
    # Mapear de volta para as chaves (keys)
    selected_keys = db_base[db_base['Alimento'].isin(selected_foods_names)].index.tolist()

    if st.button("Criar Matriz do Usuário"):
        if selected_keys:
            # Cria a nova matriz baseada apenas nos selecionados
            new_matrix = db_base[db_base.index.isin(selected_keys)].copy()
            new_matrix['Grama'] = 0.0 # Inicializa a coluna 'Grama'
            st.session_state.user_matrix = new_matrix.reset_index()
            st.success("Matriz Única do Usuário Criada com Sucesso!")
        else:
            st.warning("Selecione ao menos um alimento para criar a matriz.")

    st.subheader("Matriz Única Atual (Base para o Nutricionista)")
    if 'user_matrix' in st.session_state:
        # Exibe a matriz única criada
        st.dataframe(st.session_state.user_matrix)

def page_nutritionist_management():
    """Página para o nutricionista gerenciar a matriz e montar o cardápio."""
    st.header("2. Gerenciamento do Nutricionista")

    if 'user_matrix' not in st.session_state or st.session_state.user_matrix.empty:
        st.warning("Primeiro, crie a Matriz Única na aba 'Seleção Inicial'.")
        return

    df_matrix = st.session_state.user_matrix.copy()
    
    # --- Edição da Matriz (Inserir Gramas, Incluir/Retirar Alimentos) ---
    st.subheader("A. Edição da Matriz Única (Ajuste de Gramas e Alimentos)")
    
    # Permite edição do DataFrame
    edited_df = st.data_editor(
        df_matrix,
        column_config={
            "Grama": st.column_config.NumberColumn("Grama (Recomendada)", format="%f g", help="Gramas recomendadas para o usuário.")
        },
        hide_index=True,
        num_rows="dynamic" # Permite ao nutricionista adicionar/remover linhas (alimentos)
    )
    
    if st.button("Salvar Matriz Editada"):
        # Salva a matriz editada, mantendo apenas colunas essenciais
        st.session_state.user_matrix = edited_df.loc[:, ['chave', 'Alimento', 'Categoria', 'Proteína (g/100g)', 'Grama']]
        st.session_state.user_matrix = st.session_state.user_matrix.dropna(subset=['chave']) # Remove linhas vazias
        st.success("Matriz Única Atualizada e Salva!")
        df_matrix = st.session_state.user_matrix.copy()


    # --- Montagem do Cardápio por Refeição ---
    st.subheader("B. Montagem do Cardápio por Refeição")
    
    initialize_menu_plan()
    available_foods = df_matrix['Alimento'].tolist()
    available_keys = df_matrix.set_index('Alimento')['chave'].to_dict()
    
    meal_options = list(st.session_state.menu_plan.keys())
    selected_meal = st.selectbox("Selecione a Refeição:", meal_options)

    # Multi-seleção para a refeição atual
    current_meal_foods = [df_matrix[df_matrix['chave'] == k]['Alimento'].iloc[0] 
                          for k, g in st.session_state.menu_plan[selected_meal] 
                          if not df_matrix[df_matrix['chave'] == k].empty]
                          
    meal_selection = st.multiselect(
        f"Alimentos para {selected_meal} (Selecione apenas os da Matriz)",
        options=available_foods,
        default=current_meal_foods
    )
    
    if st.button(f"Salvar Alimentos para {selected_meal}"):
        # Mapeia os alimentos selecionados de volta para a chave e a grama recomendada
        new_meal_list = []
        for food_name in meal_selection:
            key = available_keys[food_name]
            # Busca a grama recomendada na matriz principal
            grams = df_matrix[df_matrix['chave'] == key]['Grama'].iloc[0]
            new_meal_list.append((key, grams))
            
        st.session_state.menu_plan[selected_meal] = new_meal_list
        st.success(f"Cardápio para {selected_meal} salvo com {len(new_meal_list)} itens.")

    # --- Visualização do Cardápio Final ---
    st.subheader("C. Cardápio Final e Cálculo de Proteínas")
    
    for meal, items in st.session_state.menu_plan.items():
        if items:
            st.markdown(f"#### 🍽️ {meal}")
            
            # Cria DataFrame da Refeição
            meal_data = []
            total_protein = 0
            for key, grams in items:
                # Busca as informações na matriz única
                row = df_matrix[df_matrix['chave'] == key].iloc[0]
                protein_per_100g = row['Proteína (g/100g)']
                
                calculated_protein = (grams / 100) * protein_per_100g
                total_protein += calculated_protein
                
                meal_data.append({
                    'Alimento': row['Alimento'],
                    'Categoria': row['Categoria'],
                    'Grama': grams,
                    'Proteína (g/100g)': protein_per_100g,
                    'Proteína Total (g)': calculated_protein
                })
            
            df_meal = pd.DataFrame(meal_data)
            st.dataframe(df_meal, hide_index=True)
            st.info(f"**Proteína Total da Refeição:** {total_protein:.2f}g")
            st.divider()


# --- Configuração da Aplicação ---

def main():
    st.set_page_config(layout="wide", page_title="Plano Dietoterápico Personalizado")
    
    # 0. Carregar Base de Dados e Inicializar
    db_base = load_data_from_pureza_proteica()
    initialize_user_matrix(db_base)
    
    st.title("Sistema de Gestão de Plano Dietoterápico")
    
    # Usando abas para organizar o fluxo
    tab1, tab2 = st.tabs(["1. Seleção Inicial (Cliente)", "2. Gerenciamento (Nutricionista)"])
    
    with tab1:
        page_client_selection(db_base)
        
    with tab2:
        page_nutritionist_management()

if __name__ == "__main__":
    main()