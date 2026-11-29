import smtplib
from email.message import EmailMessage
from datetime import datetime
import uuid

import firebase_admin
from firebase_admin import credentials, firestore
import streamlit as st


@st.cache_resource
def get_db():
    """Inicializa la conexión con Firebase Firestore una sola vez."""
    if not firebase_admin._apps:
        cred_dict = dict(st.secrets["firebase"])
        cred_dict["private_key"] = cred_dict["private_key"].replace("\\n", "\n")
        cred = credentials.Certificate(cred_dict)
        firebase_admin.initialize_app(cred)
    return firestore.client()


def crear_invitado(nombre_completo):
    """Crea una sesión temporal con un ID único (UUID)."""
    db = get_db()
    guest_id = f"guest_{uuid.uuid4().hex[:10]}"
    db.collection("usuarios").document(guest_id).set({
        "nombre": nombre_completo.strip(),
        "email": None,
        "tipo": "invitado",
        "terapeuta": "Prueba Grupal / Sin asignar",
        "email_terapeuta": None,
        "fecha_alta": datetime.now(),
    })
    return guest_id


def registrar_paciente(nombre, email, terapeuta, email_terapeuta=""):
    """Da de alta a un paciente permanente desde el portal de terapeutas."""
    db = get_db()
    email_limpio = email.strip().lower()
    email_ter_limpio = email_terapeuta.strip().lower() if email_terapeuta else ""
    db.collection("usuarios").document(email_limpio).set({
        "nombre": nombre.strip(),
        "email": email_limpio,
        "tipo": "registrado",
        "terapeuta": terapeuta.strip(),
        "email_terapeuta": email_ter_limpio,
        "fecha_alta": datetime.now(),
    }, merge=True)
    return True


def migrar_invitado_a_paciente(guest_id, nombre, email, email_terapeuta=""):
    """Convierte una cuenta de invitado en permanente y migra todos sus registros."""
    db = get_db()
    email_limpio = email.strip().lower()
    email_ter_limpio = email_terapeuta.strip().lower() if email_terapeuta else ""

    # 1. Crear o actualizar el documento permanente del paciente
    db.collection("usuarios").document(email_limpio).set({
        "nombre": nombre.strip(),
        "email": email_limpio,
        "tipo": "registrado",
        "terapeuta": "Autoregistrado" if not email_ter_limpio else "Asignado por correo",
        "email_terapeuta": email_ter_limpio,
        "fecha_alta": datetime.now(),
    }, merge=True)

    # 2. Migrar todos los registros existentes del guest_id al nuevo email
    docs = db.collection("registros").where("user_id", "==", guest_id).stream()
    migrados = 0
    for doc in docs:
        doc.reference.update({
            "user_id": email_limpio,
            "nombre_usuario": nombre.strip(),
        })
        migrados += 1

    # 3. Marcar el documento invitado como migrado
    db.collection("usuarios").document(guest_id).set({
        "migrado_a": email_limpio,
        "fecha_migracion": datetime.now(),
    }, merge=True)

    return email_limpio, migrados


def validar_paciente(email):
    """Busca un paciente registrado por su correo."""
    db = get_db()
    email_limpio = email.strip().lower()
    doc = db.collection("usuarios").document(email_limpio).get()
    if doc.exists:
        return doc.to_dict()
    return None


def obtener_usuario(user_id):
    """Recupera los datos del usuario (incluyendo email_terapeuta si existe)."""
    db = get_db()
    doc = db.collection("usuarios").document(user_id).get()
    if doc.exists:
        return doc.to_dict()
    return None


def guardar_registro(user_id, nombre_usuario, datos_registro):
    """Guarda un nuevo autorregistro en la colección 'registros'."""
    db = get_db()
    payload = {
        "user_id": user_id,
        "nombre_usuario": nombre_usuario,
        "fecha": datetime.now(),
        **datos_registro,
    }
    db.collection("registros").add(payload)
    return True


def obtener_historial(user_id):
    """Recupera todos los registros de un usuario ordenados por fecha."""
    db = get_db()
    docs = (
        db.collection("registros")
        .where("user_id", "==", user_id)
        .stream()
    )
    historial = [doc.to_dict() for doc in docs]
    historial.sort(key=lambda x: x["fecha"], reverse=True)
    return historial


def enviar_notificacion_terapeuta(email_terapeuta, nombre_paciente, datos):
    """Envía un correo al terapeuta asignado con el resumen del nuevo autorregistro.
    Retorna (True, 'ok') si se envió, o (False, mensaje_motivo) si no está configurado o falló.
    """
    if not email_terapeuta:
        return False, "Sin correo de terapeuta asignado."

    if "smtp" not in st.secrets:
        return False, "SMTP no configurado en secrets.toml."

    try:
        smtp_cfg = st.secrets["smtp"]
        remitente = smtp_cfg["email_remitente"]
        password = smtp_cfg["password_app"]
        servidor = smtp_cfg.get("servidor", "smtp.gmail.com")
        puerto = int(smtp_cfg.get("puerto", 465))

        emo1 = datos.get("emo1", "")
        pct1 = datos.get("pct1", 0)
        fam1 = datos.get("fam1", "")
        cat1 = datos.get("cat1", "")

        secundarios = []
        if datos.get("emo2"):
            secundarios.append(f"- {datos['emo2']} ({datos.get('pct2', 0)}%) [{datos.get('cat2', '')}]")
        if datos.get("emo3"):
            secundarios.append(f"- {datos['emo3']} ({datos.get('pct3', 0)}%) [{datos.get('cat3', '')}]")
        bloque_sec = "\n".join(secundarios) if secundarios else "Ninguno"

        cuerpo = f"""Nuevo Autorregistro Emocional (TCC)
========================================
Paciente: {nombre_paciente}
Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}

1. Situación:
{datos.get('situacion', '')}

2. Pensamiento Automático:
{datos.get('pensamiento', '')}

3. Estado Afectivo Principal:
{emo1} ({pct1}%)
Emoción básica: {fam1} | Categoría: {cat1}

Estados Afectivos Secundarios:
{bloque_sec}

4. Conducta:
{datos.get('conducta', '')}

5. Pensamiento Alternativo / Cierre Cognitivo:
{datos.get('pensamiento_alternativo') or '(No registrado)'}
"""

        msg = EmailMessage()
        msg["Subject"] = f"[Autorregistro TCC] {nombre_paciente} — {emo1} ({pct1}%)"
        msg["From"] = remitente
        msg["To"] = email_terapeuta
        msg.set_content(cuerpo)

        with smtplib.SMTP_SSL(servidor, puerto, timeout=10) as server:
            server.login(remitente, password)
            server.send_message(msg)

        return True, "Correo enviado al terapeuta."
    except Exception as e:
        return False, f"Error SMTP: {e}"
