import requests
from bs4 import BeautifulSoup
import pandas as pd
import re

def extraer_medidas_y_pesos(url):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    try:
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code != 200:
            print(f"⚠️ Error al acceder a la URL ({response.status_code}): {url}")
            return None, None
    except Exception as e:
        print(f"❌ Error en la solicitud: {e}")
        return None, None

    soup = BeautifulSoup(response.text, "html.parser")

    filas = soup.find_all("tr", class_="andes-table__row")
    if not filas:
        print(f"⚠️ No se encontraron especificaciones en: {url}")
        return None, None

    interna = {"Medidas (LxPxA)": [], "Peso": None}
    externa = {"Medidas (LxPxA)": [], "Peso": None}

    for fila in filas:
        clave_div = fila.find("div", class_="andes-table__header__container")
        valor_span = fila.find("span", class_="andes-table__column--value")

        if not clave_div or not valor_span:
            continue

        clave = clave_div.get_text(strip=True).lower()
        valor = valor_span.get_text(strip=True).lower()

        # --- Detectar medidas ---
        if "interna" in clave or "externa" in clave:
            numeros = re.findall(r"[\d]+[,\.]?\d*", valor)
            if numeros:
                if "mm" in valor:
                    numeros = [str(round(float(n.replace(",", ".")) / 10, 1)) for n in numeros]
                else:
                    numeros = [n.replace(",", ".") for n in numeros]
                medida_str = " x ".join(numeros) + " cm"

                if "interna" in clave:
                    interna["Medidas (LxPxA)"].append(medida_str)
                elif "externa" in clave:
                    externa["Medidas (LxPxA)"].append(medida_str)

        # --- Detectar peso ---
        if "kg" in valor:
            if "interna" in clave:
                interna["Peso"] = valor
            elif "externa" in clave:
                externa["Peso"] = valor

    if interna["Medidas (LxPxA)"]:
        interna["Medidas (LxPxA)"] = " x ".join([m.replace(" cm", "") for m in interna["Medidas (LxPxA)"]]) + " cm"
    else:
        interna["Medidas (LxPxA)"] = None

    if externa["Medidas (LxPxA)"]:
        externa["Medidas (LxPxA)"] = " x ".join([m.replace(" cm", "") for m in externa["Medidas (LxPxA)"]]) + " cm"
    else:
        externa["Medidas (LxPxA)"] = None

    return interna, externa


# 📄 Leer la hoja de Google Sheets
sheet_url = "https://docs.google.com/spreadsheets/d/1hDDQ0u3Yju7Q8fd2PIAKnkOfg0DcDZXrlNRXTE1nohE/export?format=csv&gid=0"
df_urls = pd.read_csv(sheet_url)

urls = df_urls["ITE_ITEM_PERMALINK"].dropna().tolist()

resultados = []

for url in urls:
    print(f"\n🔍 Procesando: {url}")
    interna, externa = extraer_medidas_y_pesos(url)

    # ✅ Si alguna es None, reemplazamos con estructura vacía
    if interna is None:
        interna = {"Medidas (LxPxA)": None, "Peso": None}
    if externa is None:
        externa = {"Medidas (LxPxA)": None, "Peso": None}

    print(f"  ➤ Interna: {interna}")
    print(f"  ➤ Externa: {externa}")

    resultados.append({
        "URL": url,
        "Medidas Interna": interna["Medidas (LxPxA)"],
        "Peso Interna": interna["Peso"],
        "Medidas Externa": externa["Medidas (LxPxA)"],
        "Peso Externa": externa["Peso"]
    })

df_resultado = pd.DataFrame(resultados)
df_resultado.to_csv("resultados_scraping.csv", index=False, encoding="utf-8-sig")

print("\n✅ Scraping completo. Resultados guardados en 'resultados_scraping.csv'.")
