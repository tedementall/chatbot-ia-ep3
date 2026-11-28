"""Generador del dataset SINTETICO de intenciones para el chatbot de atencion al cliente (telecom).

El dataset es sintetico: se arma combinando plantillas de consultas tipicas en espanol (con variantes
de saludo, cierre, tildes, minusculas y errores de tipeo). Debe declararse como sintetico en el informe.
Sirve para demostrar el ciclo completo (entrenamiento -> despliegue -> consumo); las metricas obtenidas
con datos sinteticos son optimistas frente a datos reales de produccion.

Uso:
    python ml/generate_dataset.py --out data/intents.csv --per-class 200 --seed 42
"""
import argparse
import csv
import random
import unicodedata

SLOTS = {
    "doc": ["factura", "boleta", "cuenta", "estado de cuenta", "cobro mensual"],
    "tiempo": ["desde ayer", "hace dos dias", "desde esta manana", "hace una semana", "desde anoche"],
    "equipo": ["router", "modem", "decodificador", "equipo", "repetidor wifi"],
    "pais": ["Argentina", "Peru", "España", "Estados Unidos", "Brasil", "Mexico"],
    "tipo": ["de celular", "de internet", "de fibra", "movil", "de hogar"],
    "servicio": ["linea", "servicio de internet", "plan", "contrato", "servicio de television"],
}

INTENTS = {
    "consulta_factura": [
        "quiero ver mi {doc}", "necesito mi {doc} de este mes", "cuanto debo este mes",
        "cual es el monto de mi {doc}", "cuando vence mi {doc}", "donde puedo descargar mi {doc}",
        "me pueden enviar la {doc} al correo", "como pago mi cuenta", "donde veo el detalle de mi {doc}",
        "cual es mi saldo pendiente", "quiero saber cuanto tengo que pagar", "no encuentro mi {doc}",
        "fecha de pago de mi cuenta", "como puedo revisar mi {doc} en la app",
    ],
    "reclamo_cobro": [
        "me cobraron de mas en mi {doc}", "no reconozco un cargo en mi {doc}", "hay un cobro duplicado en mi {doc}",
        "quiero reclamar por el monto de mi {doc}", "mi {doc} viene con un valor que no corresponde",
        "me cobraron un servicio que no contrate", "el cobro de este mes esta mal", "quiero reclamar un cobro indebido",
        "me llego una {doc} mas cara que mi plan", "necesito que revisen un cargo extra en mi cuenta",
        "me siguen cobrando algo que cancele", "exijo la devolucion de un cobro",
    ],
    "falla_internet": [
        "no tengo internet", "mi internet esta muy lento", "se corta la conexion {tiempo}",
        "no me funciona el wifi", "internet intermitente {tiempo}", "sin conexion a internet {tiempo}",
        "la fibra esta caida", "no carga ninguna pagina", "tengo lentitud en la red",
        "se cae el internet cada rato", "no hay senal de internet en mi casa", "la velocidad es pesima {tiempo}",
    ],
    "soporte_equipo": [
        "mi {equipo} no enciende", "como configuro mi {equipo}", "como reinicio el {equipo}",
        "se me trabo el {equipo}", "quiero cambiar la clave del wifi", "las luces del {equipo} estan en rojo",
        "no se como conectar el {equipo}", "el {equipo} hace ruido y se calienta", "necesito instalar el {equipo} nuevo",
        "como restauro el {equipo} de fabrica", "el {equipo} se queda pegado",
    ],
    "cambio_plan": [
        "quiero cambiar mi plan {tipo}", "me interesa subir de plan", "quiero un plan con mas gigas",
        "hay planes mas baratos", "quiero bajar mi plan {tipo}", "que planes tienen disponibles",
        "necesito un plan {tipo} mejor", "quiero mas velocidad en mi plan", "cambiar mi plan actual por otro",
        "me pueden ofrecer una mejor promocion de plan", "quiero ampliar los datos de mi plan",
    ],
    "portabilidad": [
        "quiero hacer la portabilidad de mi numero", "me quiero cambiar a claro con mi mismo numero",
        "como porto mi numero", "quiero cambiarme de compañia y mantener mi numero",
        "requisitos para la portabilidad", "quiero traer mi numero a claro", "cuanto demora la portabilidad",
        "como me cambio de compañia sin perder mi numero", "quiero portarme con mi linea actual",
        "necesito hacer una portabilidad {tipo}",
    ],
    "baja_servicio": [
        "quiero dar de baja mi {servicio}", "necesito cancelar mi contrato", "quiero terminar mi {servicio} con ustedes",
        "ya no quiero el servicio", "como doy de baja mi {servicio}", "me voy a cambiar de compañia, quiero cancelar la linea",
        "quiero desactivar mi {servicio}", "cancelen mi {servicio} por favor", "tengo que dar de baja la linea de un familiar",
        "quiero anular mi plan {tipo}",
    ],
    "roaming_viaje": [
        "voy a viajar a {pais}, funciona mi linea", "quiero activar roaming", "cuanto cuesta usar datos en {pais}",
        "como uso mi plan en el extranjero", "planes de roaming para {pais}", "me voy de viaje y necesito internet en el celular",
        "viajo a {pais} la proxima semana, que debo hacer con mi chip", "quiero usar mi celular en {pais}",
        "tienen paquetes para viajar a {pais}", "como activo los datos en el extranjero",
    ],
    "hablar_agente": [
        "quiero hablar con un ejecutivo", "pasame con una persona real", "necesito un agente humano",
        "me comunican con un operador", "no quiero hablar con un robot", "quiero hablar con alguien de atencion",
        "derivame con un asesor", "necesito que me atienda una persona", "comunicame con un supervisor",
        "prefiero hablar con una persona por favor",
    ],
    "saludo_ayuda": [
        "hola", "buenas tardes", "buen dia", "hola necesito ayuda", "que puedes hacer por mi",
        "en que me puedes ayudar", "gracias", "muchas gracias, eso era todo", "chao", "buenas noches",
        "hola, quien eres", "ayuda", "hola, tengo una consulta",
    ],
}

PREFIXES = ["", "", "hola, ", "buenas, ", "buenas tardes, ", "oye, ", "disculpa, ", "consulta: ", "ayuda, ", "hola necesito ayuda, "]
SUFFIXES = ["", "", "", " por favor", " urgente", " gracias", "?", " porfa", " lo antes posible"]


def strip_accents(text):
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def add_typo(text, rng):
    if len(text) < 6:
        return text
    i = rng.randrange(1, len(text) - 2)
    if rng.random() < 0.5:
        return text[:i] + text[i + 1] + text[i] + text[i + 2:]
    return text[:i] + text[i + 1:]


def fill(template, rng):
    out = template
    for key, values in SLOTS.items():
        token = "{" + key + "}"
        while token in out:
            out = out.replace(token, rng.choice(values), 1)
    return out


def make_sample(template, rng):
    text = rng.choice(PREFIXES) + fill(template, rng) + rng.choice(SUFFIXES)
    if rng.random() < 0.5:
        text = text.lower()
    if rng.random() < 0.3:
        text = strip_accents(text)
    if rng.random() < 0.12:
        text = add_typo(text, rng)
    return " ".join(text.split())


def generate(per_class, seed):
    rng = random.Random(seed)
    rows, seen = [], set()
    for intent, templates in INTENTS.items():
        count, tries = 0, 0
        while count < per_class and tries < per_class * 60:
            tries += 1
            text = make_sample(rng.choice(templates), rng)
            key = strip_accents(text.lower())
            if key in seen:
                continue
            seen.add(key)
            rows.append((text, intent))
            count += 1
    rng.shuffle(rows)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/intents.csv")
    parser.add_argument("--per-class", type=int, default=200)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    rows = generate(args.per_class, args.seed)
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["text", "intent"])
        writer.writerows(rows)
    counts = {}
    for _, intent in rows:
        counts[intent] = counts.get(intent, 0) + 1
    print("Dataset sintetico generado: %d muestras -> %s" % (len(rows), args.out))
    for intent, n in sorted(counts.items()):
        print("  %-18s %d" % (intent, n))


if __name__ == "__main__":
    main()
