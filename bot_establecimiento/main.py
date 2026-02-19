from camoufox.sync_api import Camoufox
from scripts.lectura_captcha import response_captcha
from openpyxl import Workbook
from pathlib import Path
from utils.loggin_setup import configurar_logging

import json
import logging

URL_PATH="http://www.acess.gob.ec/acess-app-servicio-ciudadano/public/permisoFuncionamiento/consulta.jsf"
RUC="0992454407001"
# RUC="0992454407002"
CAPTCHA=""

logger, ruta_log = configurar_logging(
    nombre_script="ejecucion_bot_establecimiento",
    carpeta="logs",
    nivel=logging.DEBUG,           # o INFO, WARNING, etc.
    mostrar_consola=True
)

with Camoufox(window=(1366, 768), headless=True) as browser: 
    page = browser.new_page()
    page.goto(URL_PATH)
    page.wait_for_timeout(3000) 

    #//*[@id="tipoBusqueda_input"]
    page.click(".ui-selectonemenu-trigger")

    page.locator(".ui-selectonemenu-item:visible >> text=Ruc").click()
    page.wait_for_timeout(3000)

        #//*[@id="buscar"]
    # print("INGRESO DE RUC" )
    logger.info("INGRESO DE RUC" )
    buscar_input = page.locator("//*[@id='buscar']")
    buscar_input.wait_for(state="visible", timeout=10000)   
    buscar_input.fill(RUC)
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
        # print(f"\n🔄 Intento {intento}/{MAX_INTENTOS} de lectura de CAPTCHA")
        logger.info(f"Intento {intento}/{MAX_INTENTOS} de lectura de CAPTCHA")

        #   <img id="imgCaptchaId" src="/acess-app-servicio-ciudadano/captcha.jpg">
        captcha_img=page.locator("#imgCaptchaId")#img[id*='imgCaptchaId']
        # print("imagen encontrada",captcha_img)
        # logger.info(f"imagen encontrada: {captcha_img}")

        captcha_bytes = captcha_img.screenshot(type="png")
        captcha_img.screenshot(path=r"C:\\temp\ImageCaptcha.png")

        text_captcha=response_captcha(captcha_bytes)

        if text_captcha:
            # print(f"✅ Texto reconocido en intento {intento}: {text_captcha}")
            logger.info(f"Texto reconocido en intento {intento}: {text_captcha}")
            captcha_exitoso = True
        else:
            # print(f"❌ No se pudo leer el CAPTCHA en intento {intento}")
            logger.warning(f"No se pudo leer el CAPTCHA en intento {intento}")
            if intento < MAX_INTENTOS:
                # print("Recargando CAPTCHA...")
                logger.info("Recargando CAPTCHA...")
                page.reload()
                page.wait_for_timeout(3000)
                buscar_input = page.locator("//*[@id='buscar']")
                buscar_input.wait_for(state="visible", timeout=10000)   
                buscar_input.fill(RUC)
                page.keyboard.press("Tab")
                page.wait_for_timeout(2000)

    if captcha_exitoso and text_captcha:
        # print("Texto reconocido:", text_captcha)
        logger.info(f"Texto reconocido: {text_captcha}")

        CAPTCHA = page.locator("#captchaCode")
        CAPTCHA.wait_for(state="visible", timeout=10000)
        CAPTCHA.fill(text_captcha)

        valor_ingresado = CAPTCHA.input_value()
        # print(f"Valor ingresado en #captchaCode: '{valor_ingresado}'")
        logger.info(f"Valor ingresado en #captchaCode: '{valor_ingresado}'")

        page.keyboard.press("Enter")
        page.wait_for_timeout(5000)

            #<div class="ui-panelgrid-cell ui-grid-col-7"><div id="j_idt62" aria-live="polite" class="ui-message ui-message-info ui-widget ui-corner-all" role="alert" aria-atomic="true"><span class="ui-message-info-icon"></span><span class="ui-message-info-detail">Error de validación</span></div></div>
        # msg_error = page.locator(".ui-growl-item").filter(has_text="No existe información de este usuario")
        msg_error=page.locator(".ui-growl-item").filter(has_text='No existe la información ingresada')
        if msg_error.is_visible():
            # print("Establecimiento no encontrado")
            logger.info("Establecimiento no encontrado")
            existe_tabla=False

        try:
            page.wait_for_selector("#tablaListaAsegurado", state="visible", timeout=10000)
            page.wait_for_selector("#tablaListaAsegurado_data", timeout=5000)
            # print("La tabla existe")
            logger.info("La tabla existe")
            existe_tabla = True

        except:
            # print("No se encontró el contenedor de la tabla")
            logger.warning("No se encontró el contenedor de la tabla")
            existe_tabla = False

        if existe_tabla:
            headers_elements = page.locator("#tablaListaAsegurado_head th .ui-column-title")
            headers = [header.inner_text().strip() for header in headers_elements.all()]

            filas = page.locator("#tablaListaAsegurado_data tr")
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
                    logger.info("Armando excel")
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
                    
                    ruta = carpeta / "Establecimiento.xlsx"
                    wb.save(ruta)

                    # print(f"✅ EXCEL creado → {ruta}")
                    logger.info(f"EXCEL creado → {ruta}")
                    logger.info(f"Filas de datos: {len(datos)}")
                    # print(f"Filas de datos: {len(datos)}")

        # resultado = {
        #     "total_filas": len(datos),
        #     "columnas": headers,
        #     "datos": datos
        # }

        # with open("files_json/archivo.json", "w", encoding="utf-8") as f:
        #     json.dump(resultado, f, ensure_ascii=False, indent=4)

        # print("✅ARCHIVO JSON CREADO CON ÉXITO")

