import streamlit as st
import pandas as pd
from typing import List

# --- IMPORTAÇÃO DOS MÓDULOS DE LÓGICA E DADOS ---
# Estas importações funcionam se 'src' estiver no mesmo nível de 'app.py'
from src.data_manager import load_base_nutricional, load_user_matrix, save_user_matrix
from src.core_logic import initialize_menu_plan, create_initial_matrix, compile_meal_details


# --- Funções de Inicialização de Estado (Gerenciam o Streamlit) ---
CLIENT_ID_DEFAULT = "cliente_exemplo_1"

def get_user_id_input():
    """Cria o campo de input para o ID do cliente e gerencia o estado."""
    # O campo de ID pode ficar na barra lateral para ser acessível em todas as abas
    st.sidebar.title("Acesso ao Cliente")
    
    # Use st.text_input para permitir que o nutricionista digite ou selecione um ID
    user_id = st.sidebar.text_input(
        "ID do Cliente Atual (Ex: 'joao_silva')",
        value=CLIENT_ID_DEFAULT,
        key='current_user_id' # Salva o valor no estado de sessão
    ).strip().lower().replace(" ", "_")
    
    return user_id

def initialize_session_state(db_base: pd.DataFrame, loaded_matrix: pd.DataFrame or None):
    """Inicializa as variáveis de sessão, priorizando o carregamento de dados."""
    
    if 'user_matrix' not in st.session_state:
        if loaded_matrix is not None and not loaded_matrix.empty:
            # Carrega a matriz salva se ela existir
            st.session_state.user_matrix = loaded_matrix.reset_index()
            st.sidebar.success(f"Matriz de {st.session_state.current_user_id} carregada.")
        else:
            # Inicia vazia se não houver dados salvos
            st.session_state.user_matrix = create_initial_matrix(db_base, selected_keys=[]) 
            
    if 'menu_plan' not in st.session_state:
        # NOTE: A lógica de carregar o menu_plan também deveria ser feita aqui.
        st.session_state.menu_plan = initialize_menu_plan()


def page_client_selection(db_base: pd.DataFrame):
    """Página para o usuário selecionar seus alimentos (Criação da Matriz Única)."""
    st.header("1. Seleção Inicial de Alimentos (Cliente)")
    st.markdown("Selecione todos os alimentos que você costuma consumir em sua dieta.")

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
            # Chama a lógica para criar a matriz inicial
            st.session_state.user_matrix = create_initial_matrix(db_base, selected_keys)
            st.success("Matriz Única do Usuário Criada com Sucesso!")
        else:
            st.warning("Selecione ao menos um alimento para criar a matriz.")

    st.subheader("Matriz Única Atual (Base para o Nutricionista)")
    st.markdown("Esta matriz será ajustada pelo nutricionista na próxima aba.")
    if not st.session_state.user_matrix.empty:
        st.dataframe(st.session_state.user_matrix, hide_index=True)


def page_nutritionist_management():
    """Página para o nutricionista gerenciar a matriz e montar o cardápio."""
    st.header("2. Gerenciamento do Nutricionista")

    if st.session_state.user_matrix.empty:
        st.warning("Primeiro, crie a Matriz Única na aba 'Seleção Inicial'.")
        return

    # --- A. Edição da Matriz (Inserir Gramas e Customizar Alimentos) ---
    st.subheader("A. Edição da Matriz Única (Ajuste de Gramas e Alimentos)")
    st.markdown("Edite as gramas recomendadas e use os botões **'+' e '-'** na lateral da tabela para adicionar/remover alimentos da matriz do cliente.")
    
    # Faz uma cópia para edição
    df_matrix = st.session_state.user_matrix.copy()

    # O st.data_editor permite a edição interativa (Nutricionista)
    edited_df = st.data_editor(
        df_matrix,
        column_config={
            "Grama": st.column_config.NumberColumn("Grama (Recomendada)", format="%f g", help="Gramas recomendadas para o usuário.")
        },
        hide_index=True,
        num_rows="dynamic" 
    )
    
    if st.button("Salvar Matriz Editada"):
        # Garante que apenas as colunas necessárias e não-nulas sejam salvas
        required_cols = ['chave', 'Alimento', 'Categoria', 'Proteína (g/100g)', 'Grama']
        final_matrix = edited_df.loc[:, required_cols].dropna(subset=['chave', 'Alimento', 'Grama']) 

        # --- CORREÇÃO 1: Converte 'Grama' para float (Garante que a coluna é numérica) ---
        try:
            # Tenta converter a coluna para float, coerindo erros para NaN
            final_matrix['Grama'] = pd.to_numeric(final_matrix['Grama'], errors='coerce')
            final_matrix = final_matrix.dropna(subset=['Grama']) # Remove linhas onde Grama não é número
        except Exception as e:
            st.error("Erro na conversão da coluna Grama para número. Verifique se todos os valores inseridos são numéricos.")
            return # Impede de salvar dados corrompidos
        # ---------------------------------------------------------------------------------

        st.session_state.user_matrix = final_matrix
        
        # 1. Pega o ID atual
        user_id_to_save = st.session_state.current_user_id
        
        # 2. Salva a matriz, passando o ID e o DF para o data_manager
        save_user_matrix(user_id=user_id_to_save, matrix_df=final_matrix)
        st.success(f"Matriz Única atualizada e **salva no disco** para {user_id_to_save}!")


    # --- B. Montagem do Cardápio por Refeição ---
    st.subheader("B. Montagem do Cardápio por Refeição")
    
    current_matrix = st.session_state.user_matrix.copy()
    available_foods_map = current_matrix.set_index('Alimento')['chave'].to_dict()
    
    meal_options = list(st.session_state.menu_plan.keys())
    selected_meal = st.selectbox("Selecione a Refeição:", meal_options)

    # Prepara a lista de alimentos já selecionados para a refeição atual
    current_meal_keys = [k for k, g in st.session_state.menu_plan.get(selected_meal, [])]
    current_meal_foods = [current_matrix[current_matrix['chave'] == k]['Alimento'].iloc[0] 
                          for k in current_meal_keys if k in current_matrix['chave'].tolist()]
                          
    meal_selection_names = st.multiselect(
        f"Alimentos da Matriz para {selected_meal}:",
        options=current_matrix['Alimento'].tolist(),
        default=current_meal_foods
    )
    
    if st.button(f"Salvar Plano para {selected_meal}"):
        new_meal_list = []
        for food_name in meal_selection_names:
            key = available_foods_map.get(food_name)
            # Busca a grama recomendada na matriz principal
            grams = current_matrix[current_matrix['chave'] == key]['Grama'].iloc[0]

            # Força a conversão para float para garantir que não é um objeto Series ---
            grams = float(grams) 
            # -------------------------------------------------------------------------
            
            new_meal_list.append((key, grams))
            
        st.session_state.menu_plan[selected_meal] = new_meal_list
        st.success(f"Plano para **{selected_meal}** salvo com sucesso!")

    # --- C. Visualização do Cardápio Final ---
    st.subheader("C. Cardápio Final e Análise Nutricional")
    
    for meal, items in st.session_state.menu_plan.items():
        if items:
            st.markdown(f"#### 🍽️ {meal}")
            
            # Chama a lógica para compilar e calcular os detalhes
            df_meal, total_protein = compile_meal_details(items, current_matrix)
            
            st.dataframe(df_meal, hide_index=True)
            st.info(f"**Proteína Total da Refeição:** {total_protein:.2f}g")
            st.divider()


# --- Configuração da Aplicação ---

def main():
    st.set_page_config(layout="wide", page_title="Plano Dietoterápico Personalizado")
    
    # 1. PEGA O ID DO USUÁRIO AQUI
    user_id = get_user_id_input()
    
    # 2. Carregar Base de Dados
    db_base = load_base_nutricional()
    
    # 3. Inicializa/Carrega o estado
    # Tenta carregar a matriz salva (se existir), senão inicializa vazia
    loaded_matrix = load_user_matrix(user_id) 
    
    # CORREÇÃO APLICADA: O loaded_matrix que estava faltando foi adicionado.
    initialize_session_state(db_base, loaded_matrix) 
    
    st.title(f"🏋️‍♀️ Sistema de Gestão de Plano Dietoterápico para: **{user_id}**")
    
    # Usando abas para organizar o fluxo
    tab1, tab2 = st.tabs(["1. Seleção Inicial (Cliente)", "2. Gerenciamento (Nutricionista)"])
    
    with tab1:
        page_client_selection(db_base)
        
    with tab2:
        page_nutritionist_management()

if __name__ == "__main__":
    main()