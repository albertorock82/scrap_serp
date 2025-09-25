import random
import time
import unicodedata
import gspread
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from google.oauth2.service_account import Credentials
from selenium.common.exceptions import NoSuchElementException

# Configuración de Google Sheets
SHEET_NAME = "sheet_name"  # Nombre del libro
WORKSHEET_NAME = "worksheet"  # Nombre de la pestaña

def clean_text(text):
    """Elimina acentos y caracteres especiales del texto."""
    return unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8').strip()

def configure_driver():
    """Configura el navegador con Selenium."""
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-extensions")
    options.add_argument("start-maximized")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.6723.70 Safari/537.36"
    )
    return webdriver.Chrome(options=options)

def connect_to_sheet():
    """Conecta con Google Sheets usando credenciales JSON."""
    creds = Credentials.from_service_account_file("./key/archivo.json", scopes=[
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ])
    client = gspread.authorize(creds)
    return client.open(SHEET_NAME).worksheet(WORKSHEET_NAME)

def get_keywords(sheet):
    """Obtiene las palabras clave desde la columna A y filtra las filas sin datos en C."""
    keywords = sheet.get_all_values()
    # Devuelve una lista de (fila, palabra) solo si la columna C está vacía
    return [(idx + 1, row[0]) for idx, row in enumerate(keywords) if row[0] and not row[2]]

def google_search(keyword):
    """Realiza scraping en Google para una palabra clave y extrae el título, descripción, enlace y primera pregunta."""
    driver = configure_driver()
    query = f"https://www.google.com/search?q={keyword}&hl=es&gl=EC&lr=lang_es"
    driver.get(query)
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(12)  # Pausa aleatoria para evitar bloqueos

    soup = BeautifulSoup(driver.page_source, "html.parser")
    results = soup.find_all("div", class_="g Ww4FFb vt6azd tF2Cxc asEBEc", limit=3)

    search_results = []
    for result in results:
        title = result.find("h3").text if result.find("h3") else "Sin título"
        link = result.find("a")["href"] if result.find("a") else "Sin enlace"
        description_div = result.find("div", class_="VwiC3b")
        description = description_div.get_text() if description_div else "Sin descripción"
        search_results.extend([title, description, link])

    # Extraemos la primera pregunta en "La gente también pregunta"
    pregunta_div = soup.find("span", class_="CSkcDe")
    pregunta = pregunta_div.get_text() if pregunta_div else "Sin pregunta"
    respuesta_div = soup.find("span", class_="hgKElc")
    respuesta = respuesta_div.get_text() if respuesta_div else "Sin respuesta"
    search_results.append(pregunta)
    search_results.append(respuesta)
    driver.quit()
    return search_results

def save_to_sheet(sheet, row, results):
    """Guarda los resultados en la hoja a partir de la columna C, incluyendo la nueva columna para la pregunta."""
    # Rellena desde C hasta L (máximo 11 columnas, incluyendo la pregunta)
    sheet.update(
        range_name=f"C{row}:M{row}", 
        values=[results + ['N/A'] * (11 - len(results))]
    )

# Conexión y ejecución
sheet = connect_to_sheet()
keywords_data = get_keywords(sheet)

for row, keyword in keywords_data:
    results = google_search(clean_text(keyword))
    save_to_sheet(sheet, row, results)
