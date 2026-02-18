from camoufox.sync_api import Camoufox
from openpyxl import Workbook
from scripts.response_captcha import response_captcha
from pathlib import Path

import json

URL_PATH="http://www.acess.gob.ec/acess-app-servicio-ciudadano/public/titulo/consulta.jsf"
ID="1712513256"
# ID="0504066366"
CAPTCHA=""

with Camoufox(window=(1366, 768), headless=True) as browser: 
    page = browser.new_page()
    page.goto(URL_PATH)
    page.wait_for_timeout(5000) 

    page.click(".ui-selectonemenu-trigger")

    page.locator(".ui-selectonemenu-item:visible >> text=Número de identificación").click()
    page.wait_for_timeout(3000)

    print("INGRESO DE IDENTIFICACIÓN")
    buscar_input = page.locator("//*[@id='buscarUnicodigo']")
    buscar_input.wait_for(state="visible", timeout=10000)   
    buscar_input.fill(ID)
    valor_ingresado = buscar_input.input_value()
    page.wait_for_timeout(3000)

    page.keyboard.press("Tab")
    page.wait_for_timeout(2000)

    # Ciclo de reintentos para leer el CAPTCHA
    MAX_INTENTOS = 3
    intento = 0
    text_captcha = None
    captcha_exitoso = False

    while intento < MAX_INTENTOS and not captcha_exitoso:
        intento += 1
        print(f"\n🔄 Intento {intento}/{MAX_INTENTOS} de lectura de CAPTCHA")
        
        captcha_img=page.locator("#imgCaptchaIdUnicodigo")#img[id*='imgCaptchaId']
        # print("imagen encontrada",captcha_img)

        captcha_bytes = captcha_img.screenshot(type="png")
        captcha_img.screenshot(path=r"C:\\temp\ImageCaptchaMedico.png")

        text_captcha=response_captcha(captcha_bytes)
        
        if text_captcha:
            print(f"✅ Texto reconocido en intento {intento}: {text_captcha}")
            captcha_exitoso = True
        else:
            print(f"❌ No se pudo leer el CAPTCHA en intento {intento}")
            if intento < MAX_INTENTOS:
                print("Recargando CAPTCHA...")
                page.reload()
                page.wait_for_timeout(3000)
                buscar_input = page.locator("//*[@id='buscarUnicodigo']")
                buscar_input.wait_for(state="visible", timeout=10000)   
                buscar_input.fill(ID)
                page.keyboard.press("Tab")
                page.wait_for_timeout(2000)

    if captcha_exitoso and text_captcha:
        CAPTCHA = page.locator("#captchaCodeUnicodigo")
        CAPTCHA.wait_for(state="visible", timeout=10000)
        CAPTCHA.fill(text_captcha)

        valor_ingresado = CAPTCHA.input_value()
        print(f"Valor ingresado en #captchaCodeUnicodigo: '{valor_ingresado}'")

        page.keyboard.press("Enter")
        page.wait_for_timeout(5000)

        msg_error = page.locator(".ui-growl-item").filter(has_text="No existe información de este usuario")
        if msg_error.is_visible():
            print("Usuario no encontrado")
            existe_tabla=False           

        try:
            page.wait_for_selector("#tablaListaAseguradoCedula", state="visible", timeout=10000)
            page.wait_for_selector("#tablaListaAseguradoCedula_data", timeout=5000)
            print("La tabla existe")
            existe_tabla = True

        except:
            print("No se encontró el contenedor de la tabla")
            existe_tabla = False

        if existe_tabla:
            headers_elements = page.locator("#tablaListaAseguradoCedula_head th .ui-column-title")
            headers = [header.inner_text().strip() for header in headers_elements.all()]

            filas = page.locator("#tablaListaAseguradoCedula_data tr")
            datos = []

            for fila in filas.all():
                celdas = fila.locator("td")
                fila_dict = {}
                    
                for i, celda in enumerate(celdas.all()):
                    texto = celda.inner_text().strip()
                    if texto.startswith(headers[i]):
                        texto = texto[len(headers[i]):].strip()
                    fila_dict[headers[i]] = texto                    
                datos.append(fila_dict)

            if datos:
                wb=Workbook()
                ws=wb.active
                #   CABECERA
                for col_idx, header in enumerate(headers, start=1):
                    ws.cell(row=1, column=col_idx, value=header)
                #   FILAS
                for row_idx, fila_dict in enumerate(datos, start=2):
                    for col_idx, header in enumerate(headers, start=1):
                        ws.cell(row=row_idx, column=col_idx, value=fila_dict.get(header, ""))

                carpeta = Path("files_excel")
                carpeta.mkdir(exist_ok=True)
                
                ruta = carpeta / "Medico.xlsx"
                wb.save(ruta)

                print(f"✅ EXCEL creado → {ruta}")
                print(f"Filas de datos: {len(datos)}")

            # resultado = {
            #     "total_filas": len(datos),
            #     "columnas": headers,
            #     "datos": datos
            # }

            # with open("files_json/archivo.json", "w", encoding="utf-8") as f:
            #         json.dump(resultado, f, ensure_ascii=False, indent=4)

            # print("✅ARCHIVO JSON CREADO CON ÉXITO")    
