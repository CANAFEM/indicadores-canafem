
"""Crea la imagen semanal de indicadores con los datos publicados por el DOF."""
import json
import os
import sys
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

TIPOS = {
    158: "DÓLAR",
    159: "UDIS",
    165: "TIIE 28 DÍAS",
    166: "TIIE 91 DÍAS",
    174: "TIIE 182 DÍAS",
    175: "TIIE DE FONDEO",
}
FUENTE = "/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf"
VERDE, OSCURO, FONDO, LINEA = (21, 110, 62), (35, 35, 35), (240, 240, 240), (205, 205, 205)


def leer_datos(hoy):
    if len(sys.argv) > 1:  # Solo para pruebas con un archivo local
        with open(sys.argv[1], encoding="utf-8") as archivo:
            return json.load(archivo)
    url = f"https://sidof.segob.gob.mx/dof/sidof/indicadores/{hoy}"
    peticion = urllib.request.Request(url, headers={"User-Agent": "indicadores-boletin"})
    with urllib.request.urlopen(peticion, timeout=60) as respuesta:
        return json.load(respuesta)


def dibujar(fecha, valores, destinos):
    escala = 2
    ancho, alto = 480 * escala, 280 * escala
    letra = lambda estilo, tam: ImageFont.truetype(FUENTE % estilo, tam * escala)
    imagen = Image.new("RGB", (ancho, alto), FONDO)
    lienzo = ImageDraw.Draw(imagen)
    lienzo.rectangle((0, 0, ancho - 1, alto - 1), outline=LINEA, width=escala)
    lienzo.rectangle((0, 0, ancho, 44 * escala), fill=VERDE)
    lienzo.text((22 * escala, 12 * escala), "INDICADORES", font=letra("Bold", 20), fill="white")
    lienzo.text((22 * escala, 58 * escala), f"Tipo de Cambio y Tasas al {fecha}",
                font=letra("Bold", 17), fill=OSCURO)
    for i, (codigo, nombre) in enumerate(TIPOS.items()):
        x = (22 if i % 2 == 0 else 250) * escala
        y = (92 + (i // 2) * 54) * escala
        lienzo.text((x, y), nombre, font=letra("Bold", 15), fill=VERDE)
        lienzo.text((x, y + 19 * escala), valores[codigo], font=letra("Regular", 20), fill=OSCURO)
    lienzo.text((ancho - 22 * escala, 258 * escala), "Fuente: Diario Oficial de la Federación",
                font=letra("Regular", 11), fill=(95, 95, 95), anchor="ra")
    for destino in destinos:
        imagen.save(destino, optimize=True)


TIIE_PLAZO = (165, 166, 174)


def decimales(valor):
    numero = valor.strip().rstrip("%")
    return len(numero.split(".")[1]) if "." in numero else 0


HORA_LIMITE = 9  # A partir de esta hora, la falta de datos se marca como error


def main():
    ahora = datetime.now(ZoneInfo("America/Mexico_City"))
    hoy = ahora.strftime("%d-%m-%Y")
    archivo_hoy = f"imagenes/indicadores-{ahora:%Y-%m-%d}.png"
    if len(sys.argv) == 1 and os.path.exists(archivo_hoy):
        print("La imagen de hoy ya existe:", archivo_hoy)
        return
    try:
        lista = leer_datos(hoy).get("ListaIndicadores") or []
    except Exception as error:
        print("No se pudo consultar el DOF:", error)
        lista = []
    if not lista:
        if ahora.hour >= HORA_LIMITE:
            sys.exit(f"El DOF aún no entrega los indicadores del {hoy}. Revisa antes de enviar.")
        print("El DOF aún no entrega los datos de hoy; se volverá a intentar más tarde.")
        return
    valores = {}
    for dato in lista:
        codigo, valor = dato["codTipoIndicador"], dato["valor"]
        # La TIIE de fondeo se publica con 2 decimales y las de plazo con 4.
        # A veces el DOF etiqueta el fondeo con el código de otra TIIE.
        if codigo in TIIE_PLAZO and decimales(valor) <= 2:
            codigo = 175
        valores.setdefault(codigo, valor)
    faltantes = [nombre for codigo, nombre in TIPOS.items() if not valores.get(codigo)]
    if faltantes:
        if ahora.hour >= HORA_LIMITE:
            sys.exit("Faltan indicadores: " + ", ".join(faltantes))
        print("Datos incompletos por ahora (faltan " + ", ".join(faltantes) + "); se volverá a intentar.")
        return
    fecha = lista[0]["fecha"]
    dia, mes, anio = fecha.split("-")
    os.makedirs("imagenes", exist_ok=True)
    dibujar(f"{dia}/{mes}/{anio}", valores,
            ["imagenes/indicadores.png", f"imagenes/indicadores-{anio}-{mes}-{dia}.png"])
    print("Imagen creada:", fecha)


if __name__ == "__main__":
    main()
