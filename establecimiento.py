from camoufox.sync_api import Camoufox

URL_PATH="http://www.acess.gob.ec/acess-app-servicio-ciudadano/public/permisoFuncionamiento/consulta.jsf"
RUC="0992454407001"
CAPTCHA=""

with Camoufox(window=(1366, 768), headless=False) as browser: 
    page = browser.new_page()
    page.goto(URL_PATH)
    page.wait_for_timeout(3000) 

    #//*[@id="tipoBusqueda_input"]
    page.click(".ui-selectonemenu-trigger")

    page.locator(".ui-selectonemenu-item:visible >> text=Ruc").click()
    page.wait_for_timeout(3000)

    #//*[@id="buscar"]
    print("INGRESO DE RUC" )
    buscar_input = page.locator("//*[@id='buscar']")
    buscar_input.wait_for(state="visible", timeout=10000)   
    buscar_input.fill(RUC)
    valor_ingresado = buscar_input.input_value()
    page.wait_for_timeout(3000)
    # print("LOGIN")
    # page.type("#buscar", RUC, delay=400)
    # print('INGRESO DE RUC: ', RUC)
    page.keyboard.press("Tab")
    

input("Presiona Enter para cerrar el navegador...")