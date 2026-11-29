import json
import os
from datetime import datetime, timedelta

import extra_streamlit_components as stx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from fpdf import FPDF

import database as db

# ---------------------------------------------------------
# CONFIGURACIÓN INICIAL Y ESTILOS
# ---------------------------------------------------------
st.set_page_config(
    page_title="Autorregistro Emocional",
    page_icon="🧠",
    layout="centered",
)

COLORES_FAMILIAS = {
    "Miedo": "#9333ea",
    "Enojo": "#ef4444",
    "Tristeza": "#3b82f6",
    "Alegría": "#eab308",
    "Sorpresa": "#0ea5e9",
    "Asco": "#f97316",
}

EMOCIONES_BASICAS = set(COLORES_FAMILIAS.keys())

ICONOS_CATEGORIA = {
    "Emoción básica": "⚡",
    "Emoción compleja / secundaria": "🧩",
    "Sentimiento": "💭",
    "Estado de ánimo": "🌊",
    "Disposición / actitud afectiva": "🛡️",
    "Percepción interpersonal": "🔍",
}

COLORES_CATEGORIAS = {
    "Emoción básica": "#f59e0b",
    "Emoción compleja / secundaria": "#ec4899",
    "Sentimiento": "#38bdf8",
    "Estado de ánimo": "#6366f1",
    "Disposición / actitud afectiva": "#14b8a6",
    "Percepción interpersonal": "#f43f5e",
}

st.markdown(
    """
    <style>
    .info-card {
        background-color: rgba(30, 41, 59, 0.85);
        border-left: 4px solid #38bdf8;
        padding: 14px 16px;
        border-radius: 10px;
        margin-top: 8px;
        margin-bottom: 16px;
        font-size: 14px;
        line-height: 1.5;
    }
    .fam-badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 12px;
        color: white;
        font-weight: bold;
        font-size: 12px;
        margin-bottom: 6px;
        margin-right: 6px;
    }
    .cat-badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 12px;
        background-color: rgba(148, 163, 184, 0.2);
        border: 1px solid rgba(148, 163, 184, 0.45);
        color: #e2e8f0;
        font-weight: 600;
        font-size: 12px;
        margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def cargar_diccionario():
    ruta = os.path.join("data", "diccionario.json")
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


DICCIONARIO = cargar_diccionario()
MAPA_ESTADOS = {e["nombre"]: e for e in DICCIONARIO}
FAMILIAS_LISTA = list(COLORES_FAMILIAS.keys())
TOTAL_ESTADOS = len(DICCIONARIO)


def etiqueta_intensidad(valor):
    if valor <= 30:
        return f"{valor}% (Leve)"
    elif valor <= 70:
        return f"{valor}% (Moderada)"
    return f"{valor}% (Intensa)"


def obtener_categoria(nombre_estado):
    info = MAPA_ESTADOS.get(nombre_estado)
    if info:
        return info.get("categoria_afectiva", "Estado afectivo")
    return "Emoción básica" if nombre_estado in EMOCIONES_BASICAS else "Estado afectivo"


def generar_pdf_historial(nombre_usuario, historial):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    ancho = pdf.epw

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(ancho, 10, "Reporte de Autorregistro Emocional", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font("Helvetica", "", 11)
    nombre_seguro = f"Usuario: {nombre_usuario}".encode("latin-1", "replace").decode("latin-1")
    pdf.cell(ancho, 8, nombre_seguro, new_x="LMARGIN", new_y="NEXT")
    pdf.cell(ancho, 8, f"Fecha de exportacion: {datetime.now().strftime('%d/%m/%Y %H:%M')}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(ancho, 8, f"Total de registros: {len(historial)}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    for idx, reg in enumerate(historial, 1):
        fecha_str = (
            reg["fecha"].strftime("%d/%m/%Y %H:%M")
            if hasattr(reg["fecha"], "strftime")
            else str(reg["fecha"])
        )
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(ancho, 8, f"Registro #{idx} - {fecha_str}", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)

        emo1 = reg.get("emo1", "")
        cat1 = reg.get("cat1") or obtener_categoria(emo1)
        campos = [
            f"Situacion: {reg.get('situacion', '')}",
            f"Pensamiento: {reg.get('pensamiento', '')}",
            f"Estado Afectivo Principal: {emo1} ({reg.get('pct1', 0)}%) | Emocion basica: {reg.get('fam1', '')} | Categoria: {cat1}",
        ]
        if reg.get("emo2"):
            cat2 = reg.get("cat2") or obtener_categoria(reg.get("emo2"))
            campos.append(
                f"Estado Afectivo Secundario 1: {reg.get('emo2')} ({reg.get('pct2', 0)}%) | {cat2}"
            )
        if reg.get("emo3"):
            cat3 = reg.get("cat3") or obtener_categoria(reg.get("emo3"))
            campos.append(
                f"Estado Afectivo Secundario 2: {reg.get('emo3')} ({reg.get('pct3', 0)}%) | {cat3}"
            )
        campos.append(f"Conducta: {reg.get('conducta', '')}")
        if reg.get("pensamiento_alternativo"):
            campos.append(f"Pensamiento Alternativo: {reg.get('pensamiento_alternativo')}")

        for linea in campos:
            texto_seguro = linea.encode("latin-1", "replace").decode("latin-1")
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(ancho, 6, texto_seguro, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    return bytes(pdf.output())


def selector_estado_afectivo(prefijo):
    """Selector en 2 pasos: Emoción básica (6) -> Estado afectivo específico + tarjeta + slider."""
    modo = st.radio(
        "¿Cómo quieres identificar tu estado afectivo?",
        ["Por emoción básica (6 colores)", "Buscador rápido"],
        horizontal=True,
        key=f"modo_{prefijo}",
    )

    estado_elegido = ""
    if modo == "Por emoción básica (6 colores)":
        fam_key = f"fam_{prefijo}"
        if fam_key not in st.session_state:
            st.session_state[fam_key] = None

        st.caption("Paso 1: Elige la emoción básica que se activó primero.")
        cols = st.columns(3)
        for i, fam in enumerate(FAMILIAS_LISTA):
            with cols[i % 3]:
                if st.button(f"● {fam}", key=f"btn_{prefijo}_{fam}", use_container_width=True):
                    st.session_state[fam_key] = fam

        fam_actual = st.session_state[fam_key]
        if fam_actual:
            color = COLORES_FAMILIAS[fam_actual]
            st.markdown(
                f'<span class="fam-badge" style="background-color:{color};">Emoción básica: {fam_actual}</span>',
                unsafe_allow_html=True,
            )
            derivados = sorted(
                [e["nombre"] for e in DICCIONARIO if e["familia"] == fam_actual and e["nombre"] != fam_actual]
            )
            opciones = [fam_actual] + derivados
            estado_elegido = st.selectbox(
                "Paso 2: Elige el estado afectivo más preciso (o mantén la emoción básica si fue una reacción pura):",
                [""] + opciones,
                key=f"sel_{prefijo}",
            )
    else:
        todos = sorted([e["nombre"] for e in DICCIONARIO])
        estado_elegido = st.selectbox(
            f"Escribe para buscar entre los {TOTAL_ESTADOS} estados afectivos:",
            [""] + todos,
            key=f"busq_{prefijo}",
        )

    intensidad = 0
    familia_final = ""
    categoria_final = ""
    if estado_elegido:
        info = MAPA_ESTADOS[estado_elegido]
        familia_final = info["familia"]
        categoria_final = info.get("categoria_afectiva", "Estado afectivo")
        icono_cat = ICONOS_CATEGORIA.get(categoria_final, "🔹")
        color = COLORES_FAMILIAS.get(familia_final, "#38bdf8")

        sub_origen = (
            ""
            if categoria_final == "Emoción básica"
            else f" · Derivado de {familia_final}"
        )

        st.markdown(
            f"""
            <div class="info-card" style="border-left-color: {color};">
                <div class="cat-badge">{icono_cat} {categoria_final}{sub_origen}</div><br>
                <strong>Descripción:</strong> {info['que_es']}<br><br>
                <strong>Nivel cognitivo (pensamiento típico):</strong> {info['pensamiento']}<br><br>
                <strong>Nivel fisiológico (en el cuerpo):</strong> {info['fisiologia']}<br><br>
                <strong>Nivel conductual (impulso o acción):</strong> {info['conducta']}
            </div>
            """,
            unsafe_allow_html=True,
        )
        intensidad = st.slider(
            "Intensidad percibida:",
            min_value=1,
            max_value=100,
            value=50,
            key=f"slider_{prefijo}",
        )
        st.caption(f"Nivel seleccionado: **{etiqueta_intensidad(intensidad)}**")

    return estado_elegido, intensidad, familia_final, categoria_final


# ---------------------------------------------------------
# GESTIÓN DE SESIÓN Y COOKIES
# ---------------------------------------------------------
cookie_manager = stx.CookieManager()

if "user_id" not in st.session_state:
    st.session_state.user_id = None
    st.session_state.user_name = None
    st.session_state.user_role = None

if "just_logged_out" not in st.session_state:
    st.session_state.just_logged_out = False

if st.session_state.user_id is None and not st.session_state.just_logged_out:
    cookie_id = cookie_manager.get("autorregistro_uid")
    cookie_name = cookie_manager.get("autorregistro_uname")
    cookie_role = cookie_manager.get("autorregistro_urole")
    if cookie_id and cookie_name and cookie_role in ("invitado", "paciente"):
        st.session_state.user_id = cookie_id
        st.session_state.user_name = cookie_name
        st.session_state.user_role = cookie_role


def cerrar_sesion():
    st.session_state.user_id = None
    st.session_state.user_name = None
    st.session_state.user_role = None
    st.session_state.just_logged_out = True
    try:
        cookie_manager.delete("autorregistro_uid", key="del_uid")
        cookie_manager.delete("autorregistro_uname", key="del_uname")
        cookie_manager.delete("autorregistro_urole", key="del_urole")
    except Exception:
        pass


# ---------------------------------------------------------
# PANTALLA 1: INICIO / SELECCIÓN DE ACCESO
# ---------------------------------------------------------
if st.session_state.user_id is None:
    st.title("🧠 Autorregistro Emocional")
    st.caption("Herramienta interactiva de seguimiento de estados afectivos basada en TCC")

    tab_inv, tab_pac, tab_ter = st.tabs(
        ["⚡ Acceso Rápido (Invitado)", "👤 Paciente Registrado", "🩺 Terapeutas"]
    )

    with tab_inv:
        st.info("Entra en segundos sin registrarte. Tu historial se guardará en este dispositivo y podrás vincular tu correo después.")
        nombre_inv = st.text_input("Nombre y Apellido:", placeholder="Ej. Ana García")
        if st.button("Entrar ahora", type="primary", use_container_width=True):
            if not nombre_inv.strip():
                st.warning("Por favor escribe tu nombre y apellido.")
            else:
                gid = db.crear_invitado(nombre_inv)
                expira = datetime.now() + timedelta(days=30)
                cookie_manager.set("autorregistro_uid", gid, expires_at=expira, key="set_uid")
                cookie_manager.set("autorregistro_uname", nombre_inv.strip(), expires_at=expira, key="set_uname")
                cookie_manager.set("autorregistro_urole", "invitado", expires_at=expira, key="set_urole")
                st.session_state.user_id = gid
                st.session_state.user_name = nombre_inv.strip()
                st.session_state.user_role = "invitado"
                st.rerun()

    with tab_pac:
        email_login = st.text_input("Correo electrónico registrado:", placeholder="tu@correo.com")
        if st.button("Ingresar a mi diario", type="primary", use_container_width=True):
            if not email_login.strip():
                st.warning("Ingresa tu correo.")
            else:
                datos = db.validar_paciente(email_login)
                if datos:
                    uid = email_login.strip().lower()
                    expira = datetime.now() + timedelta(days=30)
                    cookie_manager.set("autorregistro_uid", uid, expires_at=expira, key="set_puid")
                    cookie_manager.set("autorregistro_uname", datos["nombre"], expires_at=expira, key="set_puname")
                    cookie_manager.set("autorregistro_urole", "paciente", expires_at=expira, key="set_purole")
                    st.session_state.user_id = uid
                    st.session_state.user_name = datos["nombre"]
                    st.session_state.user_role = "paciente"
                    st.rerun()
                else:
                    st.error("Correo no encontrado. Verifica con tu terapeuta o usa el Acceso Rápido.")

    with tab_ter:
        pin = st.text_input("PIN de acceso clínico:", type="password")
        if st.button("Entrar al Portal Clínico", use_container_width=True):
            if pin == st.secrets["admin"]["pin_terapeuta"]:
                st.session_state.user_id = "admin"
                st.session_state.user_name = "Terapeuta"
                st.session_state.user_role = "terapeuta"
                st.rerun()
            else:
                st.error("PIN incorrecto.")

# ---------------------------------------------------------
# PANTALLA 2: PORTAL DE TERAPEUTAS
# ---------------------------------------------------------
elif st.session_state.user_role == "terapeuta":
    col_t1, col_t2 = st.columns([4, 1])
    with col_t1:
        st.title("🩺 Portal de Terapeutas")
    with col_t2:
        if st.button("Salir"):
            cerrar_sesion()

    st.subheader("Dar de alta a un nuevo paciente")
    with st.form("alta_paciente"):
        t_name = st.text_input("Nombre del Terapeuta a cargo:", placeholder="Ej. Lic. Ramiro Ramírez")
        t_email = st.text_input(
            "Correo del Terapeuta (para recibir los autorregistros):",
            placeholder="terapeuta@correo.com",
        )
        p_name = st.text_input("Nombre del Paciente:", placeholder="Ej. Diego Morales")
        p_email = st.text_input("Correo Electrónico del Paciente:", placeholder="paciente@correo.com")
        enviado = st.form_submit_button("Registrar Paciente", type="primary")
        if enviado:
            if not t_name or not p_name or not p_email:
                st.warning("Completa al menos el nombre del terapeuta, nombre del paciente y correo del paciente.")
            else:
                db.registrar_paciente(p_name, p_email, t_name, t_email)
                msg_extra = f" Los registros llegarán a **{t_email}**." if t_email.strip() else ""
                st.success(f"Paciente {p_name} dado de alta correctamente.{msg_extra}")

# ---------------------------------------------------------
# PANTALLA 3: PANEL DE USUARIO (INVITADO O PACIENTE)
# ---------------------------------------------------------
else:
    col_h1, col_h2 = st.columns([4, 1])
    with col_h1:
        st.title(f"Hola, {st.session_state.user_name}")
    with col_h2:
        if st.button("Salir"):
            cerrar_sesion()

    # Banner de registro permanente para usuarios en Acceso Rápido
    if st.session_state.user_role == "invitado":
        with st.expander("💾 Guardar mi progreso permanentemente (Registrar correo)", expanded=False):
            st.caption("Vincula tu correo para no perder tu historial si cambias de dispositivo. Todos tus registros actuales se migrarán automáticamente.")
            with st.form("migrar_invitado"):
                nuevo_email = st.text_input("Tu correo electrónico:", placeholder="tu@correo.com")
                terapeuta_email_opt = st.text_input(
                    "Correo de tu terapeuta (Opcional, si deseas que reciba tus registros):",
                    placeholder="terapeuta@correo.com",
                )
                btn_migrar = st.form_submit_button("Vincular cuenta y conservar historial", type="primary")
                if btn_migrar:
                    if not nuevo_email.strip() or "@" not in nuevo_email:
                        st.warning("Ingresa un correo electrónico válido.")
                    else:
                        uid_nuevo, n_mig = db.migrar_invitado_a_paciente(
                            st.session_state.user_id,
                            st.session_state.user_name,
                            nuevo_email,
                            terapeuta_email_opt,
                        )
                        expira = datetime.now() + timedelta(days=30)
                        cookie_manager.set("autorregistro_uid", uid_nuevo, expires_at=expira, key="mig_uid")
                        cookie_manager.set("autorregistro_uname", st.session_state.user_name, expires_at=expira, key="mig_uname")
                        cookie_manager.set("autorregistro_urole", "paciente", expires_at=expira, key="mig_urole")
                        st.session_state.user_id = uid_nuevo
                        st.session_state.user_role = "paciente"
                        st.success(f"✅ Cuenta vinculada ({uid_nuevo}). Se migraron {n_mig} registro(s).")
                        st.rerun()

    tab_form, tab_stats = st.tabs(["📝 Nuevo Autorregistro", "📊 Mi Progreso e Historial"])

    # --- TAB 1: FORMULARIO ---
    with tab_form:
        with st.expander("📖 Guía rápida de registro (Paso a paso)", expanded=False):
            st.markdown(
                """
                1. **Situación y Pensamiento:** Describe brevemente qué pasó y qué te dijiste a ti mismo.
                2. **Identifica tu Estado Afectivo:** Primero ubica cuál de las **6 emociones básicas** se activó y luego afina el **estado afectivo** específico (sentimiento, estado de ánimo, emoción compleja, etc.).
                3. **Intensidad y Conducta:** Ajusta el deslizador del 1 al 100 y anota qué hiciste después.
                """
            )

        situacion = st.text_area("1. Situación (¿Qué pasó?)", placeholder="Ej. Tuve una sobrecarga de pendientes...")
        pensamiento = st.text_area("2. Pensamiento Automático (¿Qué te dijiste?)", placeholder="Ej. No voy a lograr terminar a tiempo...")

        st.markdown("### 3. Estado Afectivo Predominante")
        emo1, pct1, fam1, cat1 = selector_estado_afectivo("emo1")

        with st.expander("➕ Agregar estados afectivos secundarios (Opcional)"):
            st.markdown("**Estado Afectivo Secundario 1**")
            emo2, pct2, fam2, cat2 = selector_estado_afectivo("emo2")
            st.divider()
            st.markdown("**Estado Afectivo Secundario 2**")
            emo3, pct3, fam3, cat3 = selector_estado_afectivo("emo3")

        conducta = st.text_area("4. Conducta (¿Qué hiciste después?)", placeholder="Ej. Me detuve a respirar y organicé mi lista...")
        pensamiento_alt = st.text_area(
            "5. Cierre Cognitivo (Opcional: ¿Qué otro pensamiento más útil podrías tener?)",
            placeholder="Ej. Puedo avanzar paso a paso y pedir apoyo si lo necesito...",
        )

        if st.button("Guardar Autorregistro", type="primary", use_container_width=True):
            if not situacion.strip() or not pensamiento.strip() or not emo1 or not conducta.strip():
                st.warning("Completa al menos Situación, Pensamiento, Estado Afectivo Predominante y Conducta.")
            else:
                datos = {
                    "situacion": situacion.strip(),
                    "pensamiento": pensamiento.strip(),
                    "emo1": emo1,
                    "pct1": pct1,
                    "fam1": fam1,
                    "cat1": cat1,
                    "emo2": emo2,
                    "pct2": pct2,
                    "fam2": fam2,
                    "cat2": cat2,
                    "emo3": emo3,
                    "pct3": pct3,
                    "fam3": fam3,
                    "cat3": cat3,
                    "conducta": conducta.strip(),
                    "pensamiento_alternativo": pensamiento_alt.strip(),
                }
                db.guardar_registro(st.session_state.user_id, st.session_state.user_name, datos)

                # Notificación por correo al terapeuta si el paciente tiene uno asignado
                info_usuario = db.obtener_usuario(st.session_state.user_id)
                email_ter = info_usuario.get("email_terapeuta") if info_usuario else None
            if email_ter:
                    enviado_ok, _ = db.enviar_notificacion_terapeuta(
                        email_ter, st.session_state.user_name, datos
                    )
                    if enviado_ok:
                        st.success("✅ ¡Autorregistro guardado y enviado por correo a tu terapeuta!")
                    else:
                        st.success("✅ ¡Autorregistro guardado! Ya puedes consultarlo en 'Mi Progreso e Historial'.")
            else:
                    st.success("✅ ¡Autorregistro guardado! Ya puedes consultarlo en 'Mi Progreso e Historial'.")
            st.balloons()

    # --- TAB 2: ESTADÍSTICAS E HISTORIAL ---
    with tab_stats:
        historial = db.obtener_historial(st.session_state.user_id)

        if not historial:
            st.info("Aún no tienes registros guardados. Completa tu primer autorregistro para ver tu progreso.")
        else:
            df = pd.DataFrame(historial)
            df["fecha"] = pd.to_datetime(df["fecha"])
            df["cat1_calc"] = df.apply(
                lambda r: r.get("cat1") if pd.notna(r.get("cat1")) and r.get("cat1") else obtener_categoria(r.get("emo1", "")),
                axis=1,
            )

            # Cálculo de indicadores clínicos
            total_reg = len(df)
            estados_unicos = set()
            todas_familias = []
            todas_categorias = []
            for col_e, col_f, col_c in [("emo1", "fam1", "cat1"), ("emo2", "fam2", "cat2"), ("emo3", "fam3", "cat3")]:
                if col_e in df.columns:
                    for _, row in df.iterrows():
                        val_e = row.get(col_e)
                        if pd.notna(val_e) and val_e:
                            estados_unicos.add(val_e)
                            val_c = row.get(col_c)
                            cat_res = val_c if pd.notna(val_c) and val_c else obtener_categoria(val_e)
                            todas_categorias.append(cat_res)
                if col_f in df.columns:
                    todas_familias.extend([f for f in df[col_f].dropna().tolist() if f])

            reg_diferenciados = df["emo1"].apply(lambda x: x not in EMOCIONES_BASICAS).sum()
            pct_diferenciacion = (reg_diferenciados / total_reg) * 100

            tiene_sec = df.apply(
                lambda r: bool(r.get("emo2")) or bool(r.get("emo3")), axis=1
            ).sum()
            pct_complejidad = (tiene_sec / total_reg) * 100

            # KPIs principales
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Registros", total_reg)
            m2.metric(
                "Vocabulario afectivo",
                f"{len(estados_unicos)} / {TOTAL_ESTADOS}",
                help="Cantidad de estados afectivos distintos que has logrado identificar.",
            )
            m3.metric(
                "Diferenciación",
                f"{pct_diferenciacion:.0f}%",
                help="Porcentaje de registros donde identificaste un estado específico más allá de las 6 emociones básicas.",
            )
            m4.metric(
                "Estados mixtos",
                f"{pct_complejidad:.0f}%",
                help="Porcentaje de registros donde detectaste estados afectivos secundarios.",
            )

            st.divider()

            # Caso especial: 1 o 2 registros
            if total_reg < 3:
                ultimo = historial[0]
                fam_u = ultimo.get("fam1", "Miedo")
                color_u = COLORES_FAMILIAS.get(fam_u, "#38bdf8")
                cat_u = ultimo.get("cat1") or obtener_categoria(ultimo.get("emo1", ""))
                icono_u = ICONOS_CATEGORIA.get(cat_u, "🔹")

                st.subheader("🔎 Resumen de tu registro más reciente")
                st.markdown(
                    f"""
                    <div class="info-card" style="border-left-color: {color_u};">
                        <span class="fam-badge" style="background-color:{color_u};">Emoción básica: {fam_u}</span>
                        <span class="cat-badge">{icono_u} {cat_u}</span><br>
                        <strong>Estado afectivo principal:</strong> {ultimo.get('emo1', '')} — <strong>{etiqueta_intensidad(int(ultimo.get('pct1', 0)))}</strong><br>
                        <strong>Pensamiento:</strong> {ultimo.get('pensamiento', '')}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.progress(int(ultimo.get("pct1", 0)) / 100)
                st.info(
                    f"Llevas {total_reg} registro(s). Completa **{3 - total_reg} registro(s) más** para desbloquear tu gráfica de evolución temporal."
                )

            # GRÁFICA 1: Distribución por Emoción Básica (Dona)
            if todas_familias:
                conteo_fam = pd.Series(todas_familias).value_counts().reset_index()
                conteo_fam.columns = ["Emoción Básica", "Cantidad"]
                fig_dona = px.pie(
                    conteo_fam,
                    names="Emoción Básica",
                    values="Cantidad",
                    hole=0.45,
                    color="Emoción Básica",
                    color_discrete_map=COLORES_FAMILIAS,
                    title="1. Distribución por Emoción Básica (incluye estados secundarios)",
                )
                st.plotly_chart(fig_dona, use_container_width=True)

            # GRÁFICA 2: Evolución temporal (>= 3 registros)
            if total_reg >= 3:
                df_ord = df.sort_values("fecha").copy()
                fig_evol = go.Figure()
                fig_evol.add_trace(
                    go.Scatter(
                        x=df_ord["fecha"],
                        y=df_ord["pct1"],
                        mode="lines",
                        line=dict(color="rgba(148, 163, 184, 0.35)", width=2, dash="dot"),
                        showlegend=False,
                        hoverinfo="skip",
                    )
                )
                for fam in df_ord["fam1"].dropna().unique():
                    sub = df_ord[df_ord["fam1"] == fam]
                    fig_evol.add_trace(
                        go.Scatter(
                            x=sub["fecha"],
                            y=sub["pct1"],
                            mode="markers",
                            name=fam,
                            marker=dict(
                                size=12,
                                color=COLORES_FAMILIAS.get(fam, "#38bdf8"),
                                line=dict(width=1.5, color="white"),
                            ),
                            customdata=sub[["emo1", "cat1_calc", "pensamiento"]].values,
                            hovertemplate=(
                                "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                                "Intensidad: %{y}%<br>"
                                "Pensamiento: %{customdata[2]}<extra></extra>"
                            ),
                        )
                    )
                fig_evol.update_layout(
                    title="2. Evolución de Intensidad en el Tiempo",
                    xaxis_title="Fecha",
                    yaxis_title="Intensidad (%)",
                    yaxis=dict(range=[0, 105]),
                    legend_title="Emoción básica",
                )
                st.plotly_chart(fig_evol, use_container_width=True)

            # GRÁFICA 3: Perfil de Categorías Afectivas (Barras horizontales)
            if todas_categorias:
                conteo_cat = pd.Series(todas_categorias).value_counts().reset_index()
                conteo_cat.columns = ["Categoría Afectiva", "Frecuencia"]
                conteo_cat = conteo_cat.sort_values("Frecuencia", ascending=True)
                fig_cat = px.bar(
                    conteo_cat,
                    x="Frecuencia",
                    y="Categoría Afectiva",
                    orientation="h",
                    color="Categoría Afectiva",
                    color_discrete_map=COLORES_CATEGORIAS,
                    text="Frecuencia",
                    title="3. Perfil de Categorías Afectivas (incluye estados secundarios)",
                )
                fig_cat.update_layout(showlegend=False, xaxis=dict(dtick=1))
                st.plotly_chart(fig_cat, use_container_width=True)

            # Top 3 estados afectivos más frecuentes
            st.subheader("🏆 Estados Afectivos Más Frecuentes")
            top3 = (
                df.groupby("emo1")
                .agg(veces=("emo1", "count"), prom=("pct1", "mean"))
                .sort_values(["veces", "prom"], ascending=False)
                .head(3)
            )
            cols_top = st.columns(len(top3))
            for idx, (emo_nom, row) in enumerate(top3.iterrows()):
                cols_top[idx].metric(
                    emo_nom,
                    f"{int(row['veces'])} vez" if int(row["veces"]) == 1 else f"{int(row['veces'])} veces",
                    f"Prom. {row['prom']:.0f}%",
                    delta_color="off",
                )

            st.divider()

            # Exportación
            st.subheader("📥 Exportar y Compartir mi Historial")
            col_exp1, col_exp2 = st.columns(2)
            with col_exp1:
                pdf_bytes = generar_pdf_historial(st.session_state.user_name, historial)
                st.download_button(
                    "📄 Descargar PDF Clínico",
                    data=pdf_bytes,
                    file_name=f"autorregistro_{st.session_state.user_name.replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            with col_exp2:
                csv_bytes = df.drop(columns=["cat1_calc"], errors="ignore").to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    "📊 Descargar Excel (CSV)",
                    data=csv_bytes,
                    file_name=f"autorregistro_{st.session_state.user_name.replace(' ', '_')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            # Lista de registros
            st.subheader("🗂️ Historial Detallado")
            for reg in historial:
                fecha_txt = (
                    reg["fecha"].strftime("%d/%m/%Y %H:%M")
                    if hasattr(reg["fecha"], "strftime")
                    else str(reg["fecha"])
                )
                cat_reg = reg.get("cat1") or obtener_categoria(reg.get("emo1", ""))
                with st.expander(f"{fecha_txt} — {reg.get('emo1', '')} ({reg.get('pct1', 0)}%) · {cat_reg}"):
                    st.write(f"**Emoción básica:** {reg.get('fam1', '')} | **Categoría:** {cat_reg}")
                    st.write(f"**Situación:** {reg.get('situacion', '')}")
                    st.write(f"**Pensamiento:** {reg.get('pensamiento', '')}")
                    if reg.get("emo2"):
                        st.write(f"**Estado secundario 1:** {reg.get('emo2')} ({reg.get('pct2', 0)}%)")
                    if reg.get("emo3"):
                        st.write(f"**Estado secundario 2:** {reg.get('emo3')} ({reg.get('pct3', 0)}%)")
                    st.write(f"**Conducta:** {reg.get('conducta', '')}")
                    if reg.get("pensamiento_alternativo"):
                        st.write(f"**Pensamiento alternativo:** {reg.get('pensamiento_alternativo')}")
