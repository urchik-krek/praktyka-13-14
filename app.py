import streamlit as st
import pandas as pd
import numpy as np

# ==========================================
# 1. МАТЕМАТИЧНИЙ БЛОК (Код з Colab RO-2022)
# ==========================================

def zmishyvach(Gr, Ck, Ci, Gv):
    """
    Змішувач вхідного потоку (Gi, Ci) та рециркуляту (Gr, Ck).
    Повертає: Gi (витрата початкової води) та Cv (концентрацію суміші перед мембраною).
    """
    Gi = Gv - Gr
    Cv = (Gr * Ck + Gi * Ci) / Gv
    return Gi, Cv

def rozdiluvach(Gk, Xr):
    """
    Розділювач потоку концентрату (Gk) на рециркулят (Gr) та скид (Gs).
    """
    Gr = Gk * Xr
    Gs = Gk - Gr
    return Gr, Gs

def membrana(Gv, Cv, Xz, Xp):
    """
    Мембранний елемент.
    Параметри: Gv (витрата суміші), Cv (концентрація суміші), Xz (селективність), Xp (частка відбору перміату).
    Повертає: Gp, Cp (перміат) та Gk, Ck (концентрат).
    """
    Gp = Gv * Xp
    Gk = Gv - Gp
    Cp = Cv * (1 - Xz)
    Ck = (Gv * Cv - Gp * Cp) / Gk
    return Gp, Cp, Gk, Ck

def zmish2(Gr1, Ck1, Gr2, Ck2):
    """
    Об'єднувач двох потоків рециркуляту для 2-ступеневої системи.
    """
    Gr = Gr1 + Gr2
    Ck = (Gr1 * Ck1 + Gr2 * Ck2) / Gr
    return Gr, Ck

# ==========================================
# 2. ФУНКЦІЇ РОЗРАХУНКУ РЕЖИМІВ
# ==========================================

def run_ro_1stage(Ci, Gv, Xz, Xp, Xr, n_iter):
    """Розрахунок 1-ступеневого зворотного осмосу (ЗО-1)"""
    Cv = 1.2 * Ci  # Початкове наближення
    for _ in range(n_iter):
        Gp, Cp, Gk, Ck = membrana(Gv, Cv, Xz, Xp)
        Gr, Gs = rozdiluvach(Gk, Xr)
        Gi, Cv = zmishyvach(Gr, Ck, Ci, Gv)
    
    # Перевірка матеріального балансу
    LP = Gi * Ci
    RP = Gp * Cp + Gs * Ck
    delta = LP - RP
    balance_ok = (delta <= 0.0001)
    
    return {
        "Cv": Cv, "Cp": Cp, "Ck": Ck,
        "Gi": Gi, "Gk": Gk, "Gp": Gp, "Gs": Gs, "Gr": Gr,
        "LP": LP, "RP": RP, "delta": delta, "balance_ok": balance_ok
    }

def run_ro_2stage(Ci, Gv, Xz, Xp, Xr1, Xr2, n_iter):
    """Розрахунок 2-ступеневого зворотного осмосу (ЗО-2)"""
    Cv1 = 1.1 * Ci  # Початкове наближення для 1-го ступеня
    
    for _ in range(n_iter):
        Gp1, Cp1, Gk1, Ck1 = membrana(Gv, Cv1, Xz, Xp)
        Gp2, Cp2, Gk2, Ck2 = membrana(Gp1, Cp1, Xz, Xp)
        Gr1, Gs1 = rozdiluvach(Gk1, Xr1)
        Gr2, Gs2 = rozdiluvach(Gk2, Xr2)
        Grr, Ckk = zmish2(Gr1, Ck1, Gr2, Ck2)
        Gii, Cv1 = zmishyvach(Grr, Ckk, Ci, Gv)
        
    # Перевірка матеріального балансу
    LP = Gii * Ci
    RP = Gp2 * Cp2 + Gs1 * Ck1 + Gs2 * Ck2
    delta = LP - RP
    balance_ok = (delta <= 0.0001)
    
    return {
        "Cv1": Cv1, "Cp1": Cp1, "Ck1": Ck1,
        "Cp2": Cp2, "Ck2": Ck2,
        "Gii": Gii, "Gp1": Gp1, "Gk1": Gk1, "Gp2": Gp2, "Gk2": Gk2,
        "Gr1": Gr1, "Gs1": Gs1, "Gr2": Gr2, "Gs2": Gs2,
        "Grr": Grr, "Ckk": Ckk,
        "LP": LP, "RP": RP, "delta": delta, "balance_ok": balance_ok
    }

def find_optimal_xr2(Ci, Gv, Xz, Xp, Xr1, n_iter):
    """Підбір Xr2 для виконання умови Cv1 ≈ Ci"""
    best_xr2 = 0.0
    min_diff = float("inf")
    
    # Сканування діапазону Xr2 з кроком 0.001
    for xr2_candidate in np.linspace(0.0, 0.95, 951):
        res = run_ro_2stage(Ci, Gv, Xz, Xp, Xr1, xr2_candidate, n_iter)
        diff = abs(res["Cv1"] - Ci)
        if diff < min_diff:
            min_diff = diff
            best_xr2 = xr2_candidate
            
    return best_xr2, min_diff

# ==========================================
# 3. ІНТЕРФЕЙС STREAMLIT
# ==========================================

st.set_page_config(
    page_title="Моделювання Зворотного Осмосу (RO-2022)",
    page_icon="💧",
    layout="wide"
)

st.title("💧 Моделювання систем зворотного осмосу (RO-2022)")
st.markdown("Вебдодаток для розрахунку 1-ступеневих та 2-ступеневих систем зворотного осмосу на основі алгоритмів з Google Colab.")

# --- Бічна панель (Sidebar) ---
st.sidebar.header("⚙️ Налаштування розрахунку")
mode = st.sidebar.radio(
    "Оберіть режим розрахунку:",
    ["1-ступеневий осмос (ЗО-1)", "2-ступеневий осмос (ЗО-2)"]
)

n_iter = st.sidebar.number_input(
    "Кількість ітерацій (N)",
    min_value=1,
    max_value=1000,
    value=100,
    step=10,
    help="Кількість циклів для збіжності ітераційного розрахунку"
)

st.sidebar.markdown("---")
st.sidebar.info("📌 **Умова матеріального балансу:** Прихід (LP) = Витрата (RP).\nЯкщо |LP - RP| ≤ 0.0001, баланс вважається виконаним (BBB is OK).")

# --- Головне вікно: Вкладки ---
tab_inputs, tab_results, tab_optimize = st.tabs(["📥 Вхідні дані", "📊 Результати та Баланс", "🎯 Оптимізація Xr2 (для ЗО-2)"])

with tab_inputs:
    st.subheader("Налаштування вхідних параметрів")
    
    col1, col2 = st.columns(2)
    
    with col1:
        Ci = st.number_input("Початкова концентрація Ci (мг/л)", value=1000.0, step=10.0, format="%.2f")
        Gv = st.number_input("Об'ємна витрата на мембрану Gv (м³/год)", value=100.0, step=5.0, format="%.2f", help="Зауважте: у базовій моделі прийнято const = 100.0")
        Xz = st.slider("Селективність мембрани Xz (частка)", min_value=0.800, max_value=0.999, value=0.990, step=0.005, format="%.3f")
        Xp = st.slider("Частка відбору перміату Xp (частка)", min_value=0.05, max_value=0.50, value=0.20, step=0.01, format="%.2f")

    with col2:
        if mode == "1-ступеневий осмос (ЗО-1)":
            Xr = st.slider("Частка рециркуляції Xr (частка)", min_value=0.00, max_value=0.95, value=0.77, step=0.01, format="%.2f")
        else:
            Xr1 = st.slider("Частка рециркуляції 1-го ступеня Xr1", min_value=0.00, max_value=0.90, value=0.20, step=0.01, format="%.2f")
            
            # Ініціалізація session_state для Xr2 якщо ще немає
            if "xr2_val" not in st.session_state:
                st.session_state.xr2_val = 0.25
                
            Xr2 = st.number_input("Частка рециркуляції 2-го ступеня Xr2", min_value=0.00, max_value=0.95, value=st.session_state.xr2_val, step=0.001, format="%.4f")
            st.session_state.xr2_val = Xr2

# --- Виконання розрахунку ---
if mode == "1-ступеневий осмос (ЗО-1)":
    res = run_ro_1stage(Ci, Gv, Xz, Xp, Xr, int(n_iter))
else:
    res = run_ro_2stage(Ci, Gv, Xz, Xp, Xr1, st.session_state.xr2_val, int(n_iter))

with tab_results:
    st.subheader("Основні результати розрахунку")
    
    if mode == "1-ступеневий осмос (ЗО-1)":
        m1, m2, m3 = st.columns(3)
        m1.metric("Cv (Суміш перед мембраною)", f"{res['Cv']:.2f} мг/л")
        m2.metric("Cp (Перміат)", f"{res['Cp']:.2f} мг/л")
        m3.metric("Ck (Концентрат)", f"{res['Ck']:.2f} мг/л")
        
        st.markdown("#### Таблиця витрат та концентрацій потоків")
        df_flows = pd.DataFrame({
            "Потік": ["Вхідний потік (Gi)", "Суміш перед мембраною (Gv)", "Концентрат (Gk)", "Перміат (Gp)", "Рециркулят (Gr)", "Скид (Gs)"],
            "Витрата G (м³/год)": [res["Gi"], Gv, res["Gk"], res["Gp"], res["Gr"], res["Gs"]],
            "Концентрація C (мг/л)": [Ci, res["Cv"], res["Ck"], res["Cp"], res["Ck"], res["Ck"]]
        })
        st.dataframe(df_flows.style.format({"Витрата G (м³/год)": "{:.2f}", "Концентрація C (мг/л)": "{:.2f}"}), use_container_width=True)

    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Cv1 (Вхід 1-го ступеня)", f"{res['Cv1']:.2f} мг/л", delta=f"{res['Cv1'] - Ci:.2f} від Ci" if abs(res['Cv1'] - Ci) > 0.01 else "≈ Ci")
        m2.metric("Cp1 (Перміат 1)", f"{res['Cp1']:.2f} мг/л")
        m3.metric("Cp2 (Перміат 2)", f"{res['Cp2']:.4f} мг/л")
        m4.metric("Ck2 (Концентрат 2)", f"{res['Ck2']:.2f} мг/л")

        st.markdown("#### Таблиця параметрів ступенів")
        df_2stage = pd.DataFrame({
            "Ступінь": ["1-й ступінь", "2-й ступінь"],
            "Витрата перміату Gp (м³/год)": [res["Gp1"], res["Gp2"]],
            "Концентрація перміату Cp (мг/л)": [res["Cp1"], res["Cp2"]],
            "Витрата концентрату Gk (м³/год)": [res["Gk1"], res["Gk2"]],
            "Концентрація концентрату Ck (мг/л)": [res["Ck1"], res["Ck2"]],
            "Витрата скиду Gs (м³/год)": [res["Gs1"], res["Gs2"]]
        })
        st.dataframe(df_2stage.style.format({
            "Витрата перміату Gp (м³/год)": "{:.2f}",
            "Концентрація перміату Cp (мг/л)": "{:.4f}",
            "Витрата концентрату Gk (м³/год)": "{:.2f}",
            "Концентрація концентрату Ck (мг/л)": "{:.2f}",
            "Витрата скиду Gs (м³/год)": "{:.2f}"
        }), use_container_width=True)

    # --- Перевірка матеріального балансу ---
    st.markdown("---")
    st.subheader("⚖️ Перевірка матеріального балансу (BBB)")
    
    b_col1, b_col2, b_col3 = st.columns(3)
    b_col1.metric("LP (Прихід: Gi × Ci)", f"{res['LP']:.2f} мг·м³/год")
    b_col2.metric("RP (Витрата)", f"{res['RP']:.2f} мг·м³/год")
    b_col3.metric("Δ (LP - RP)", f"{res['delta']:.2e} мг·м³/год")
    
    if res["balance_ok"]:
        st.success("✅ **BBB is OK** — Матеріальний баланс повністю виконано!")
    else:
        st.error("❌ **BBB is not OK** — Матеріальний баланс неузгоджений!")

with tab_optimize:
    if mode == "1-ступеневий осмос (ЗО-1)":
        st.info("ℹ️ Підбір параметра Xr2 доступний тільки в режимі **2-ступеневий осмос (ЗО-2)**.")
    else:
        st.subheader("🎯 Автоматичний підбір Xr2 для досягнення Cv1 ≈ Ci")
        st.write("У двоступеневій системі рециркулят другого ступеня змішується з вхідним потоком. Мета — підібрати **Xr2**, при якому концентрація суміші перед 1-м ступенем **Cv1** буде максимально близькою до вхідної концентрації **Ci**.")
        
        c_opt1, c_opt2 = st.columns([1, 2])
        with c_opt1:
            if st.button("🚀 Запустити автопідбір Xr2", type="primary"):
                with st.spinner("Шукаємо оптимальне значення Xr2..."):
                    opt_xr2, diff = find_optimal_xr2(Ci, Gv, Xz, Xp, Xr1, int(n_iter))
                    st.session_state.xr2_val = float(opt_xr2)
                    st.success(f"Знайдено оптимальне **Xr2 = {opt_xr2:.4f}**")
                    st.rerun()
        
        with c_opt2:
            current_diff = abs(res["Cv1"] - Ci)
            st.write(f"Поточне значення **Xr2**: `{st.session_state.xr2_val:.4f}`")
            st.write(f"Поточна концентрація **Cv1**: `{res['Cv1']:.2f} мг/л` (Вхідна **Ci**: `{Ci:.2f} мг/л`)")
            st.write(f"Відхилення |Cv1 - Ci|: `{current_diff:.4f} мг/л`")
            if current_diff <= 0.5:
                st.success("✨ Умова **Cv1 ≈ Ci** виконується!")
            else:
                st.warning("⚠️ Концентрація Cv1 відчутно відрізняється від Ci. Натисніть кнопку автопідбору.")
