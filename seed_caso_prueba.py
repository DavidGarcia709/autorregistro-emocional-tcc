"""
Script para cargar el caso clínico ficticio de prueba (Diego Morales - 14 registros)
directamente en Firebase Firestore y probar las gráficas, etiquetas y exportación PDF/CSV.

Uso (desde D:\autorregistro-v2):
    python seed_caso_prueba.py
"""
import tomllib
from datetime import datetime, timedelta
import firebase_admin
from firebase_admin import credentials, firestore

EMAIL_PRUEBA = "diego.prueba@correo.com"
NOMBRE_PRUEBA = "Diego Morales (Caso Prueba)"
TERAPEUTA_PRUEBA = "Lic. David González"

with open(".streamlit/secrets.toml", "rb") as f:
    secrets = tomllib.load(f)

cred_dict = dict(secrets["firebase"])
cred_dict["private_key"] = cred_dict["private_key"].replace("\\n", "\n")

if not firebase_admin._apps:
    firebase_admin.initialize_app(credentials.Certificate(cred_dict))

db = firestore.client()

# 1. Registrar al paciente de prueba
db.collection("usuarios").document(EMAIL_PRUEBA).set({
    "nombre": NOMBRE_PRUEBA,
    "email": EMAIL_PRUEBA,
    "tipo": "registrado",
    "terapeuta": TERAPEUTA_PRUEBA,
    "fecha_alta": datetime.now() - timedelta(days=28),
})

# 2. Limpiar registros previos de este correo de prueba (por si lo corres más de una vez)
previos = db.collection("registros").where("user_id", "==", EMAIL_PRUEBA).stream()
for doc in previos:
    doc.reference.delete()

# 3. Insertar los 14 registros con fechas escalonadas (últimas 4 semanas)
REGISTROS = [
    {
        "dias_atras": 27,
        "situacion": "Mi compañero de equipo no entregó su parte del proyecto a la hora acordada.",
        "pensamiento": "Es un inútil, siempre me dejan todo a mí y nadie respeta mi tiempo.",
        "emo1": "Enojo",
        "pct1": 92,
        "fam1": "Enojo",
        "cat1": "Emoción básica",
        "emo2": "",
        "pct2": 0,
        "fam2": "",
        "cat2": "",
        "emo3": "",
        "pct3": 0,
        "fam3": "",
        "cat3": "",
        "conducta": "Le mandé varios audios gritando por WhatsApp y aventé el celular a la cama.",
        "pensamiento_alternativo": ""
    },
    {
        "dias_atras": 25,
        "situacion": "Había muchísimo tráfico y llegué 15 minutos tarde a clase.",
        "pensamiento": "Todo me sale mal, esta ciudad es un desastre y el profesor me va a poner falta.",
        "emo1": "Enfurecido",
        "pct1": 88,
        "fam1": "Enojo",
        "cat1": "Emoción compleja / secundaria",
        "emo2": "",
        "pct2": 0,
        "fam2": "",
        "cat2": "",
        "emo3": "",
        "pct3": 0,
        "fam3": "",
        "cat3": "",
        "conducta": "Toqué el claxon sin parar, insulté a otro conductor y entré azotando la puerta.",
        "pensamiento_alternativo": ""
    },
    {
        "dias_atras": 23,
        "situacion": "Mi mamá me preguntó por tercera vez si ya había limpiado mi cuarto.",
        "pensamiento": "No me deja en paz, me trata como niño chiquito y no ve que estoy saturado.",
        "emo1": "Enojo",
        "pct1": 85,
        "fam1": "Enojo",
        "cat1": "Emoción básica",
        "emo2": "",
        "pct2": 0,
        "fam2": "",
        "cat2": "",
        "emo3": "",
        "pct3": 0,
        "fam3": "",
        "cat3": "",
        "conducta": "Le contesté a gritos que no se metiera y me encerré con seguro.",
        "pensamiento_alternativo": ""
    },
    {
        "dias_atras": 21,
        "situacion": "Se cerró el programa de la computadora sin guardar un avance de dos horas.",
        "pensamiento": "No puede ser, soy un estúpido por no guardar, todo mi esfuerzo se fue a la basura.",
        "emo1": "Rabioso",
        "pct1": 95,
        "fam1": "Enojo",
        "cat1": "Emoción compleja / secundaria",
        "emo2": "",
        "pct2": 0,
        "fam2": "",
        "cat2": "",
        "emo3": "",
        "pct3": 0,
        "fam3": "",
        "cat3": "",
        "conducta": "Golpeé el escritorio con el puño, cerré la laptop de golpe y dejé de trabajar toda la tarde.",
        "pensamiento_alternativo": ""
    },
    {
        "dias_atras": 18,
        "situacion": "Mi jefe me pidió repetir un reporte porque faltaba una tabla.",
        "pensamiento": "Nunca es suficiente para él, solo busca pretextos para criticarme.",
        "emo1": "Frustración",
        "pct1": 78,
        "fam1": "Enojo",
        "cat1": "Emoción compleja / secundaria",
        "emo2": "Inseguridad",
        "pct2": 55,
        "fam2": "Miedo",
        "cat2": "Sentimiento",
        "emo3": "",
        "pct3": 0,
        "fam3": "",
        "cat3": "",
        "conducta": "Apreté la mandíbula y respondí muy seco, aunque evité alzar la voz.",
        "pensamiento_alternativo": "Quizá no es un ataque personal, solo necesita el dato completo para su junta."
    },
    {
        "dias_atras": 16,
        "situacion": "Un amigo canceló nuestra salida diez minutos antes.",
        "pensamiento": "Le valgo madre, nunca soy prioridad para nadie.",
        "emo1": "Irritación",
        "pct1": 72,
        "fam1": "Enojo",
        "cat1": "Estado de ánimo",
        "emo2": "Decepción",
        "pct2": 65,
        "fam2": "Tristeza",
        "cat2": "Sentimiento",
        "emo3": "",
        "pct3": 0,
        "fam3": "",
        "cat3": "",
        "conducta": "Lo dejé en visto todo el día y pensé en reclamarle feo, pero mejor apagué el celular.",
        "pensamiento_alternativo": "Pudo haberle salido un imprevisto real; puedo decirle mañana que me molestó sin explotar."
    },
    {
        "dias_atras": 14,
        "situacion": "En clase, un compañero me interrumpió dos veces mientras exponía.",
        "pensamiento": "Me está faltando al respeto frente a todos, quiere quedar mejor que yo.",
        "emo1": "Irrespetado",
        "pct1": 80,
        "fam1": "Enojo",
        "cat1": "Percepción interpersonal (TCC)",
        "emo2": "Enojo",
        "pct2": 70,
        "fam2": "Enojo",
        "cat2": "Emoción básica",
        "emo3": "Ansiedad",
        "pct3": 50,
        "fam3": "Miedo",
        "cat3": "Emoción compleja / secundaria",
        "conducta": "Me puse rojo, subí un poco el tono para retomar la palabra y luego respiré hondo.",
        "pensamiento_alternativo": "Puedo pedirle con firmeza que me deje terminar mi idea sin necesidad de pelear."
    },
    {
        "dias_atras": 12,
        "situacion": "Se me juntaron dos exámenes y un turno largo en el trabajo.",
        "pensamiento": "No voy a poder con todo, voy a reprobar y me van a regañar.",
        "emo1": "Abrumado",
        "pct1": 76,
        "fam1": "Miedo",
        "cat1": "Emoción compleja / secundaria",
        "emo2": "Ansiedad",
        "pct2": 70,
        "fam2": "Miedo",
        "cat2": "Emoción compleja / secundaria",
        "emo3": "Frustración",
        "pct3": 60,
        "fam3": "Enojo",
        "cat3": "Emoción compleja / secundaria",
        "conducta": "Empecé a dar vueltas en el cuarto muy tenso, pero hice una lista de prioridades en papel.",
        "pensamiento_alternativo": "No tengo que resolver todo hoy; si avanzo por bloques puedo sacar lo urgente."
    },
    {
        "dias_atras": 9,
        "situacion": "Mi papá me dijo que si sigo con ese carácter nadie me va a aguantar.",
        "pensamiento": "Siempre me juzga, nunca ve lo que sí estoy cambiando, es una injusticia.",
        "emo1": "Desbordado",
        "pct1": 90,
        "fam1": "Enojo",
        "cat1": "Emoción compleja / secundaria",
        "emo2": "Herido",
        "pct2": 75,
        "fam2": "Tristeza",
        "cat2": "Sentimiento",
        "emo3": "Indignado",
        "pct3": 80,
        "fam3": "Enojo",
        "cat3": "Emoción compleja / secundaria",
        "conducta": "Le grité que él tampoco era perfecto y me salí de la casa a caminar furioso.",
        "pensamiento_alternativo": ""
    },
    {
        "dias_atras": 8,
        "situacion": "Al día siguiente pensé en cómo le grité a mi papá ayer.",
        "pensamiento": "Volví a explotar, arruiné el avance que llevaba estas semanas.",
        "emo1": "Culpa",
        "pct1": 68,
        "fam1": "Tristeza",
        "cat1": "Emoción compleja / secundaria",
        "emo2": "Apenado",
        "pct2": 55,
        "fam2": "Tristeza",
        "cat2": "Emoción compleja / secundaria",
        "emo3": "Tristeza",
        "pct3": 50,
        "fam3": "Tristeza",
        "cat3": "Emoción básica",
        "conducta": "Me costó trabajo, pero le pedí disculpas por gritarle y le dije que su comentario me dolió.",
        "pensamiento_alternativo": "Una recaída no borra mi progreso; reconocerlo y disculparme ya es un cambio grande."
    },
    {
        "dias_atras": 6,
        "situacion": "Un compañero volvió a entregar tarde su parte del trabajo.",
        "pensamiento": "Qué coraje que pase otra vez, pero gritarle no va a hacer que trabaje más rápido.",
        "emo1": "Frustración",
        "pct1": 58,
        "fam1": "Enojo",
        "cat1": "Emoción compleja / secundaria",
        "emo2": "Impotente",
        "pct2": 40,
        "fam2": "Tristeza",
        "cat2": "Sentimiento",
        "emo3": "",
        "pct3": 0,
        "fam3": "",
        "cat3": "",
        "conducta": "Esperé 15 minutos antes de contestar y le escribí un mensaje firme pidiendo fecha límite.",
        "pensamiento_alternativo": "Puedo poner límites claros sin perder el control ni desgastarme."
    },
    {
        "dias_atras": 4,
        "situacion": "Había tráfico pesado camino a la universidad otra vez.",
        "pensamiento": "No puedo controlar los coches, ponerme a pitar solo me va a subir la presión.",
        "emo1": "Irritación",
        "pct1": 45,
        "fam1": "Enojo",
        "cat1": "Estado de ánimo",
        "emo2": "Inquieto",
        "pct2": 40,
        "fam2": "Miedo",
        "cat2": "Estado de ánimo",
        "emo3": "",
        "pct3": 0,
        "fam3": "",
        "cat3": "",
        "conducta": "Puse música que me gusta, respiré lento y avisé por mensaje que llegaría 10 min tarde.",
        "pensamiento_alternativo": "Llegar un poco tarde es incómodo, pero no es el fin del mundo."
    },
    {
        "dias_atras": 2,
        "situacion": "Logré terminar mi exposición y responder preguntas difíciles sin alterarme.",
        "pensamiento": "Me preparé bien y pude manejar los nervios sin ponerme a la defensiva.",
        "emo1": "Orgullo",
        "pct1": 78,
        "fam1": "Alegría",
        "cat1": "Emoción compleja / secundaria",
        "emo2": "Confiado",
        "pct2": 70,
        "fam2": "Alegría",
        "cat2": "Sentimiento",
        "emo3": "",
        "pct3": 0,
        "fam3": "",
        "cat3": "",
        "conducta": "Sonreí, agradecí la retroalimentación y salí a comer algo rico para celebrar.",
        "pensamiento_alternativo": "Sí tengo herramientas para regularme cuando me detengo a observar lo que pienso."
    },
    {
        "dias_atras": 0,
        "situacion": "Tuve una plática tranquila con mi papá sobre cómo nos comunicamos en casa.",
        "pensamiento": "Aunque no siempre estemos de acuerdo, podemos hablar sin gritarnos.",
        "emo1": "Tranquilidad",
        "pct1": 75,
        "fam1": "Alegría",
        "cat1": "Estado de ánimo",
        "emo2": "Esperanzado",
        "pct2": 65,
        "fam2": "Alegría",
        "cat2": "Sentimiento",
        "emo3": "",
        "pct3": 0,
        "fam3": "",
        "cat3": "",
        "conducta": "Escuché su punto de vista sin interrumpirlo y le compartí cómo me siento.",
        "pensamiento_alternativo": "Estoy aprendiendo a responder en lugar de reaccionar por impulso."
    }
]

ahora = datetime.now()
for reg in REGISTROS:
    dias = reg.pop("dias_atras")
    payload = {
        "user_id": EMAIL_PRUEBA,
        "nombre_usuario": NOMBRE_PRUEBA,
        "fecha": ahora - timedelta(days=dias),
        **reg,
    }
    db.collection("registros").add(payload)

print(f"✅ ¡Listo! Se cargaron {len(REGISTROS)} registros para {NOMBRE_PRUEBA}.")
print(f"👉 Entra a tu app en la pestaña 'Paciente Registrado' con el correo: {EMAIL_PRUEBA}")
