import streamlit as st
import pandas as pd
import numpy_financial as npf
import plotly.express as px
import plotly.graph_objects as go

# Configuración de página
st.set_page_config(page_title="Simulador Hipotecario", page_icon="🏠", layout="wide")

# Título
st.title("🏠 Simulador Interactivo de Crédito Hipotecario")
st.markdown("Analiza el impacto de la cuota inicial, pagos anticipados y otras variables en tu crédito hipotecario.")

# Sidebar
st.sidebar.header("Parámetros del Crédito")

precio_inmueble = st.sidebar.number_input("Precio del Inmueble ($)", min_value=10000.0, value=300000.0, step=5000.0)
porcentaje_inicial = st.sidebar.slider("Cuota Inicial (%)", min_value=0.0, max_value=100.0, value=20.0, step=1.0)
tasa_interes_anual = st.sidebar.number_input("Tasa de Interés Anual Efectiva (%)", min_value=0.1, value=11.0, step=0.1)
plazo_anios = st.sidebar.slider("Plazo del Crédito (Años)", min_value=5, max_value=30, value=20, step=1)

st.sidebar.markdown("---")
st.sidebar.header("Pagos Anticipados")
st.sidebar.markdown("¿Deseas abonar dinero extra al capital mensualmente para reducir el plazo o los intereses?")
pago_extra_mensual = st.sidebar.number_input("Abono Extra Mensual ($)", min_value=0.0, value=0.0, step=100.0)
st.sidebar.markdown("¿Deseas hacer un pago fuerte único en el primer mes?")
pago_extra_unico = st.sidebar.number_input("Primer Pago Fuerte ($)", min_value=0.0, value=90000.0, step=1000.0)

# Cálculos Base
cuota_inicial = precio_inmueble * (porcentaje_inicial / 100)
monto_prestamo = precio_inmueble - cuota_inicial
tasa_interes_mensual = (tasa_interes_anual / 100) / 12
plazo_meses = plazo_anios * 12

# Cálculo de cuota fija sin pagos extras
cuota_mensual_base = npf.pmt(tasa_interes_mensual, plazo_meses, -monto_prestamo)

def generar_tabla_amortizacion(monto, tasa_mensual, cuota_fija, pago_extra, pago_unico):
    saldo = monto
    mes = 0
    datos = []
    
    interes_total = 0
    
    while saldo > 0 and mes < plazo_meses * 2: # Límite de seguridad
        mes += 1
        interes_mes = saldo * tasa_mensual
        
        # El pago extra de este mes (mensual recurrente + pago único si es el mes 1)
        pago_extra_actual = pago_extra + (pago_unico if mes == 1 else 0)
        
        # El pago total es la cuota fija más el extra actual, pero no puede ser mayor que el saldo + interés
        pago_total = min(cuota_fija + pago_extra_actual, saldo + interes_mes)
        
        capital_mes = pago_total - interes_mes
        saldo -= capital_mes
        interes_total += interes_mes
        
        datos.append({
            "Mes": mes,
            "Año": (mes - 1) // 12 + 1,
            "Interés Pagado": interes_mes,
            "Capital Pagado": capital_mes,
            "Pago Total": pago_total,
            "Saldo Pendiente": max(0, saldo)
        })
        
        if saldo <= 0:
            break
            
    return pd.DataFrame(datos)

# Generar datos
df_amortizacion = generar_tabla_amortizacion(monto_prestamo, tasa_interes_mensual, cuota_mensual_base, pago_extra_mensual, pago_extra_unico)

# Resumen de resultados
st.markdown("### Resumen del Crédito")

meses_reales = len(df_amortizacion)
anios_reales = meses_reales / 12
intereses_totales = df_amortizacion["Interés Pagado"].sum()
costo_total = monto_prestamo + intereses_totales

col1, col2, col3, col4 = st.columns(4)
col1.metric("Monto del Préstamo", f"${monto_prestamo:,.2f}")
col2.metric("Cuota Mensual (Base)", f"${cuota_mensual_base:,.2f}")
if pago_extra_mensual > 0 or pago_extra_unico > 0:
    ahorro_intereses = (plazo_meses * cuota_mensual_base - monto_prestamo) - intereses_totales
    meses_ahorrados = plazo_meses - meses_reales
    col3.metric("Intereses Totales", f"${intereses_totales:,.2f}", f"-${ahorro_intereses:,.2f} ahorrados", delta_color="inverse")
    col4.metric("Tiempo de Pago Real", f"{anios_reales:.1f} años", f"-{meses_ahorrados} meses ahorrados", delta_color="inverse")
else:
    col3.metric("Intereses Totales", f"${intereses_totales:,.2f}")
    col4.metric("Costo Total (Préstamo + Intereses)", f"${costo_total:,.2f}")


st.markdown("---")

# Gráficos
col_graf1, col_graf2 = st.columns([2, 1])

with col_graf1:
    st.subheader("Evolución del Saldo y Pagos")
    
    # Agrupar por año para el gráfico
    df_anual = df_amortizacion.groupby("Año").agg({
        "Interés Pagado": "sum",
        "Capital Pagado": "sum",
        "Saldo Pendiente": "last"
    }).reset_index()
    
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df_anual["Año"], y=df_anual["Capital Pagado"], name="Capital Pagado", marker_color="#2ca02c"))
    fig.add_trace(go.Bar(x=df_anual["Año"], y=df_anual["Interés Pagado"], name="Interés Pagado", marker_color="#d62728"))
    fig.add_trace(go.Scatter(x=df_anual["Año"], y=df_anual["Saldo Pendiente"], name="Saldo Pendiente", yaxis="y2", mode="lines+markers", marker_color="#1f77b4"))
    
    fig.update_layout(
        barmode="stack",
        yaxis=dict(title="Pagos Anuales ($)"),
        yaxis2=dict(title="Saldo Pendiente ($)", overlaying="y", side="right"),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig, use_container_width=True)

with col_graf2:
    st.subheader("Desglose del Costo Total")
    labels = ['Capital (Préstamo)', 'Intereses Totales']
    values = [monto_prestamo, intereses_totales]
    
    fig_pie = px.pie(names=labels, values=values, hole=0.4, color_discrete_sequence=["#1f77b4", "#d62728"])
    fig_pie.update_traces(textposition='inside', textinfo='percent+label')
    fig_pie.update_layout(showlegend=False)
    st.plotly_chart(fig_pie, use_container_width=True)

# Tabla
st.markdown("---")
st.subheader("Tabla de Amortización Detallada")
# Redondear y formatear para mostrar
df_mostrar = df_amortizacion.copy()
for col in ["Interés Pagado", "Capital Pagado", "Pago Total", "Saldo Pendiente"]:
    df_mostrar[col] = df_mostrar[col].apply(lambda x: f"${x:,.2f}")

st.dataframe(df_mostrar, use_container_width=True)
