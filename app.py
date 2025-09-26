from flask import Flask, jsonify
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import re
import time
import requests

app = Flask(__name__)

def iniciar_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    return webdriver.Chrome(options=options)

def obtener_valores(driver):
    try:
        driver.get("https://iol.invertironline.com/titulo/cotizacion/BCBA/NVDA/CEDEAR-NVIDIA-CORPORATION/")
        time.sleep(3)
        elemento_precio = driver.find_element(By.XPATH, '//span[@data-field="UltimoPrecio"]')
        actual = float(elemento_precio.text.replace(".", "").replace(",", "."))

        cuerpo = driver.find_element(By.TAG_NAME, "body").text
        match_fecha = re.search(r"Fecha/Hora:\s*(\d{2}/\d{2}/\d{4} \d{2}:\d{2})", cuerpo)
        fecha = match_fecha.group(1) if match_fecha else "Fecha no disponible"

        driver.get("https://iol.invertironline.com/Titulo/DatosHistoricos?simbolo=NVDA&mercado=BCBA")
        time.sleep(5)
        tabla = driver.find_element(By.CLASS_NAME, "table").text
        filas = tabla.splitlines()

        if len(filas) >= 3:
            columnas_ayer = filas[1].split()
            anterior = float(columnas_ayer[4].replace(".", "").replace(",", ".")) * 1000
            tres_meses = None
            for fila in filas[20:]:
                if re.search(r"\d{2}/\d{2}/\d{4}", fila):
                    columnas = fila.split()
                    tres_meses = float(columnas[4].replace(".", "").replace(",", ".")) * 1000
                    break
        else:
            anterior = tres_meses = None

        return {
            "actual": actual,
            "anterior": anterior,
            "tres_meses": tres_meses,
            "fecha": fecha
        }

    except Exception as e:
        return {
            "error": f"Error al obtener datos: {str(e)}"
        }

def obtener_dolar_blue():
    try:
        response = requests.get("https://api.bluelytics.com.ar/v2/latest")
        if response.status_code == 200:
            data = response.json()
            return {
                "compra": data["blue"]["value_buy"],
                "venta": data["blue"]["value_sell"]
            }
        else:
            return {
                "error": "Error al conectar con la API Bluelytics."
            }
    except Exception as e:
        return {
            "error": f"Error al obtener dólar blue: {str(e)}"
        }

@app.route("/datos", methods=["GET"])
def datos():
    driver = iniciar_driver()
    resultado = obtener_valores(driver)
    driver.quit()
    return jsonify(resultado)

@app.route("/dolar_blue", methods=["GET"])
def dolar_blue():
    resultado = obtener_dolar_blue()
    return jsonify(resultado)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
