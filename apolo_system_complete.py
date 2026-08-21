"""
SISTEMA CENTRAL COMPLETO - APOLO MAYORISTA
Director de Comunicación, Copywriter Estratégico y Estratega de Contenidos Mayorista

Módulos implementados:
1. Evaluación y Financiación con DNI
2. Procesamiento POD (Print On Demand)
3. Gestión y Carga del Catálogo CSV
4. Motor de Comunicación y Contenido
5. Interfaz Web / Checkout (FastAPI + Jinja2)
6. Firma Digital y Notificación SMS/OTP
7. Integración Directa con Printify API
8. Automatización del Generador de Contenido Diario
"""

import os
import csv
import json
import requests
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, Request, Form, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import uvicorn

# ==========================================
# 1. CONFIGURACIÓN Y VARIABLES DE ENTORNO
# ==========================================
BRAND_NAME = os.getenv("BRAND_NAME", "Apolo Mayorista")
CATALOG_MIN_UNITS = int(os.getenv("CATALOG_MIN_UNITS", "3"))
FINANCING_MODE = os.getenv("FINANCING_MODE", "DNI_COMBO_ENABLED")
PRINTIFY_API_KEY = os.getenv("PRINTIFY_API_KEY", "YOUR_PRINTIFY_API_KEY")
PRINTIFY_SHOP_ID = os.getenv("PRINTIFY_SHOP_ID", "YOUR_SHOP_ID")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "")
SMS_SERVICE_ENABLED = os.getenv("SMS_SERVICE_ENABLED", "false").lower() == "true"

# Directorios
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")
CSV_DIR = os.path.join(BASE_DIR, "csv_exports")

# Crear directorios necesarios
for directory in [TEMPLATES_DIR, STATIC_DIR, CSV_DIR]:
    os.makedirs(directory, exist_ok=True)

# Inicializar FastAPI
app = FastAPI(
    title=f"{BRAND_NAME} - Sistema de Gestión",
    description="Plataforma integral para aliados comerciales",
    version="2.0.0"
)

# Configurar templates y static files
templates = Jinja2Templates(directory=TEMPLATES_DIR)
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# ==========================================
# 2. MODELOS DE DATOS (PYDANTIC)
# ==========================================
class DniFinancingRequest(BaseModel):
    dni_number: str = Field(..., min_length=7, max_length=9, description="Número de DNI del aliado")
    combo_type: str = Field(..., description="Tipo de combo: Heroico, Titan, Olimpo")
    full_name: str = Field(..., description="Nombre completo del aliado")
    email: str = Field(..., description="Email de contacto")
    phone: str = Field(..., description="Teléfono celular para SMS")

class PodOrderRequest(BaseModel):
    customer_data: Dict[str, Any]
    variant_id: str
    print_url: str
    quantity: int = Field(ge=1, le=1000000)

class CartItem(BaseModel):
    product_id: str
    quantity: int
    is_combo: bool = False

class CheckoutRequest(BaseModel):
    items: List[CartItem]
    customer_data: Dict[str, Any]
    financing_requested: bool = False
    combo_type: Optional[str] = None

# ==========================================
# 3. EVALUACIÓN Y FINANCIACIÓN CON DNI
# ==========================================
def evaluate_dni_financing(dni_number: str, combo_type: str, full_name: str = "", email: str = "", phone: str = "") -> Dict[str, Any]:
    """
    Evalúa la solicitud de combos financiados únicamente con DNI para aliados.
    Soporta los combos: Heroico, Titán y Olimpo.
    """
    combos = {
        "Heroico": {"value": 150000, "upfront": 100000, "financed": 50000},
        "Titan": {"value": 100000, "upfront": 75000, "financed": 25000},
        "Olimpo": {"value": 75000, "upfront": 50000, "financed": 25000}
    }
    
    if combo_type not in combos:
        return {
            "status": "REJECTED",
            "reason": f"El combo '{combo_type}' no existe. Opciones válidas: Heroico, Titan, Olimpo.",
            "approved": False
        }
    
    # Validación de DNI
    if not dni_number.isdigit() or len(dni_number) < 7:
        return {
            "status": "REJECTED",
            "reason": "DNI inválido para scoring automático.",
            "approved": False
        }

    data = combos[combo_type]
    approval_code = secrets.token_hex(8)
    
    return {
        "status": "APPROVED",
        "approved": True,
        "brand": BRAND_NAME,
        "dni": dni_number,
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "combo": combo_type,
        "valor_total": data["value"],
        "paga_hoy": data["upfront"],
        "financiado_10_dias": data["financed"],
        "approval_code": approval_code,
        "requires_sms_signature": True,
        "signature_deadline": (datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d"),
        "message": f"¡Felicidades {full_name.split()[0] if full_name else 'Aliado'}! Combo {combo_type} aprobado. Pagás ${data['upfront']} hoy y el resto a 10 días."
    }

# ==========================================
# 4. MÓDULO DE FIRMA DIGITAL Y NOTIFICACIÓN SMS
# ==========================================
def generate_digital_signature(dni: str, approval_code: str, combo_data: Dict) -> Dict[str, Any]:
    """
    Genera la firma digital del Pagaré Electrónico a 10 días.
    Usa HMAC-SHA256 para crear un hash único e inmutable.
    """
    timestamp = datetime.now().isoformat()
    
    # Datos del pagaré electrónico
    pagare_data = {
        "dni": dni,
        "approval_code": approval_code,
        "combo_type": combo_data.get("combo"),
        "monto_financiado": combo_data.get("financiado_10_dias"),
        "fecha_vencimiento": combo_data.get("signature_deadline"),
        "timestamp": timestamp,
        "brand": BRAND_NAME
    }
    
    # Crear hash único (firma digital)
    data_string = json.dumps(pagare_data, sort_keys=True)
    signature = hmac.new(
        key=BRAND_NAME.encode('utf-8'),
        msg=data_string.encode('utf-8'),
        digestmod=hashlib.sha256
    ).hexdigest()
    
    pagare_data["digital_signature"] = signature
    pagare_data["legal_valid"] = True
    
    return pagare_data

def send_sms_notification(phone: str, message: str) -> Dict[str, Any]:
    """
    Envía notificación SMS vía Twilio o servicio local.
    En modo simulación si no hay credenciales configuradas.
    """
    if not SMS_SERVICE_ENABLED or not TWILIO_ACCOUNT_SID:
        # Modo simulación
        return {
            "status": "SIMULATED",
            "phone": phone,
            "message": message,
            "simulated_at": datetime.now().isoformat(),
            "note": "Configure TWILIO_ACCOUNT_SID y SMS_SERVICE_ENABLED=true para envío real"
        }
    
    try:
        from twilio.rest import Client
        
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        
        message_sent = client.messages.create(
            body=message,
            from_=TWILIO_PHONE_NUMBER,
            to=f"+54{phone}" if not phone.startswith('+') else phone
        )
        
        return {
            "status": "SENT",
            "sid": message_sent.sid,
            "phone": phone,
            "sent_at": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "ERROR",
            "error": str(e),
            "phone": phone
        }

def send_otp_and_signature(dni: str, approval_data: Dict) -> Dict[str, Any]:
    """
    Envía OTP de verificación y enlace de firma digital al aliado.
    """
    otp_code = secrets.token_hex(3).upper()  # Código de 6 caracteres
    
    # Guardar OTP en "sesión" (en producción usar Redis/DB)
    otp_storage = {
        "dni": dni,
        "otp": otp_code,
        "expires_at": (datetime.now() + timedelta(minutes=10)).isoformat(),
        "approval_code": approval_data.get("approval_code")
    }
    
    # Mensaje SMS con OTP y enlace de firma
    sms_message = (
        f"{BRAND_NAME}: Tu código de verificación es {otp_code}. "
        f"Combo {approval_data.get('combo')} aprobado. "
        f"Financiado: ${approval_data.get('financiado_10_dias')} a 10 días. "
        f"Validá tu firma digital respondiendo con este código."
    )
    
    sms_result = send_sms_notification(approval_data.get("phone", ""), sms_message)
    
    return {
        "otp_sent": True,
        "otp_code_simulated": otp_code,  # Solo en simulación
        "sms_result": sms_result,
        "otp_storage": otp_storage,
        "message": "OTP generado y SMS enviado (simulado)"
    }

# ==========================================
# 5. PROCESAMIENTO POD (PRINT ON DEMAND)
# ==========================================
def process_pod_order(customer_data: Dict[str, Any], variant_id: str, print_url: str, quantity: int = 1) -> Dict[str, Any]:
    """
    Procesa pedidos automatizados Print on Demand (1 a 1,000,000 unidades) vía API de Printify.
    """
    endpoint = f"https://api.printify.com/v1/shops/{PRINTIFY_SHOP_ID}/orders.json"
    headers = {
        "Authorization": f"Bearer {PRINTIFY_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "external_id": customer_data.get("order_id", f"ORD-{secrets.token_hex(6)}"),
        "line_items": [{
            "product_id": variant_id,
            "quantity": quantity,
            "print_areas": {"front": print_url}
        }],
        "shipping_method": 1,
        "send_shipping_notification": True,
        "address_to": {
            "first_name": customer_data.get("first_name"),
            "last_name": customer_data.get("last_name"),
            "email": customer_data.get("email"),
            "phone": customer_data.get("phone"),
            "country": customer_data.get("country_code", "AR"),
            "region": customer_data.get("state"),
            "city": customer_data.get("city"),
            "address1": customer_data.get("address"),
            "zip": customer_data.get("zip_code")
        }
    }
    
    # Modo simulación si no hay API Key real
    if PRINTIFY_API_KEY == "YOUR_PRINTIFY_API_KEY" or not PRINTIFY_SHOP_ID or PRINTIFY_SHOP_ID == "YOUR_SHOP_ID":
        return {
            "status": "SIMULATED_SUCCESS",
            "message": "Orden POD construida correctamente (Modo Simulación). Configure API Key real de Printify.",
            "payload_ready": payload,
            "next_step": "Set PRINTIFY_API_KEY y PRINTIFY_SHOP_ID environment variables"
        }
        
    try:
        response = requests.post(endpoint, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        
        return {
            "status": "SUCCESS",
            "order_id": response.json().get("id"),
            "printify_order": response.json(),
            "processed_at": datetime.now().isoformat()
        }
    except requests.exceptions.HTTPError as e:
        return {
            "status": "HTTP_ERROR",
            "error_code": e.response.status_code if hasattr(e, 'response') else None,
            "details": str(e),
            "response_body": e.response.text if hasattr(e, 'response') else None
        }
    except Exception as e:
        return {
            "status": "ERROR",
            "details": str(e),
            "type": type(e).__name__
        }

# ==========================================
# 6. GESTIÓN Y CARGA DEL CATÁLOGO CSV
# ==========================================
def get_catalog_path() -> str:
    """Retorna la ruta del archivo CSV del catálogo."""
    return os.path.join(BASE_DIR, "catalogo_apolo.csv")

def read_catalog_csv(file_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Lee e interpreta el catálogo CSV estructurado para Apolo Mayorista.
    """
    if file_path is None:
        file_path = get_catalog_path()
        
    catalog = []
    if not os.path.exists(file_path):
        print(f"[!] Archivo {file_path} no encontrado. Creando uno de prueba...")
        create_sample_csv(file_path)

    with open(file_path, mode='r', encoding='utf-8') as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            catalog.append(row)
    return catalog

def create_sample_csv(file_path: str):
    """Crea un catálogo CSV base de muestra con la estructura exacta de Apolo."""
    headers = ["HANDLE/ID", "TITULO PRODUCTO", "CATEGORÍA", "PRECIO VENTA ARS", "MÍNIMO CANTIDAD", "ES COMBO DNI", "POD EXCLUSIVO"]
    rows = [
        ["combo-heroico-01", "Combo Aliado Heroico ($150k x $100k)", "Combos Financiados", "100000.00", "1", "SÍ (Financia $50k)", "NO"],
        ["combo-titan-01", "Combo Aliado Titán ($100k x $75k)", "Combos Financiados", "75000.00", "1", "SÍ (Financia $25k)", "NO"],
        ["combo-olimpo-01", "Combo Aliado Olimpo ($75k x $50k)", "Combos Financiados", "50000.00", "1", "SÍ (Financia $25k)", "NO"],
        ["acc-anteojo-sun-01", "Lentes Importados Sun Gold Trend", "Accesorios Mayoristas", "2500.00", "3", "NO", "NO"],
        ["acc-anteojo-classic-02", "Gafas Classic Black Import", "Accesorios Mayoristas", "2800.00", "3", "NO", "NO"],
        ["acc-cadena-fashion-03", "Cadena Fashion Gold Plated", "Accesorios Mayoristas", "1500.00", "3", "NO", "NO"],
        ["pod-oversize-apolo-01", "Remera Oversize 11:11 Lineal Apolo", "Edición POD Global", "35000.00", "1", "NO", "Printify API"],
        ["pod-hoodie-premium-02", "Hoodie Premium Logo Apolo", "Edición POD Global", "45000.00", "1", "NO", "Printify API"]
    ]
    with open(file_path, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    print(f"[✓] Catálogo creado: {file_path}")

def validate_cart_minimum(items: List[CartItem], catalog: List[Dict]) -> Dict[str, Any]:
    """
    Valida que el carrito cumpla con el mínimo de unidades o monto.
    """
    total_units = sum(item.quantity for item in items)
    
    # Verificar si hay combos (no requieren mínimo)
    has_combo = any(item.is_combo for item in items)
    
    if has_combo:
        return {"valid": True, "total_units": total_units, "message": "Carrito válido (incluye combo financiado)"}
    
    if total_units < CATALOG_MIN_UNITS:
        return {
            "valid": False,
            "total_units": total_units,
            "required": CATALOG_MIN_UNITS,
            "message": f"Mínimo de compra: {CATALOG_MIN_UNITS} unidades. Actual: {total_units}"
        }
    
    return {"valid": True, "total_units": total_units, "message": "Carrito válido"}

# ==========================================
# 7. MOTOR DE COMUNICACIÓN Y CONTENIDO
# ==========================================
def generate_product_copy(product_title: str, category: str = "", is_combo: bool = False, price: str = "") -> str:
    """
    Genera mensajes de venta optimizados con el tono de voz oficial de APOLO MAYORISTA.
    """
    if is_combo:
        return (
            f"🚀 ¡Atención Aliado! Potenciá tu negocio hoy con el {product_title}.\n\n"
            f"💰 Llevate el stock ahora, financiá una parte solo con tu DNI y pagalo en 10 días.\n"
            f"🤝 Trabajamos codo a codo para que vendas más.\n\n"
            f"👉 ¡Escribinos al WhatsApp para activar tu combo ahora!"
        )
    else:
        return (
            f"🔥 INGRESO SEMANAL & REPOSICIÓN: {product_title}\n\n"
            f"📦 En APOLO MAYORISTA renovamos stock todas las semanas con productos importados de alta rotación.\n"
            f"📸 Recordá que tenés contenido listo para subir a tus redes hoy mismo.\n"
            f"📊 Mínimo de compra: {CATALOG_MIN_UNITS} unidades.\n\n"
            f"💬 Consultá por este producto en nuestro catálogo online."
        )

def generate_daily_content_package(catalog: List[Dict]) -> Dict[str, Any]:
    """
    Genera un paquete diario de contenido para aliados (copys + imágenes sugeridas).
    """
    today = datetime.now().strftime("%Y-%m-%d")
    content_package = {
        "date": today,
        "brand": BRAND_NAME,
        "total_products": len(catalog),
        "posts": [],
        "stories": [],
        "reels_suggestions": []
    }
    
    # Generar copys para productos destacados (ingresos semanales)
    featured_products = [p for p in catalog if "INGRESO" in p.get("CATEGORÍA", "").upper() or "SÍ" in p.get("ES COMBO DNI", "")]
    
    if not featured_products:
        featured_products = catalog[:5]  # Tomar primeros 5 si no hay destacados
    
    for idx, product in enumerate(featured_products):
        is_combo = "SÍ" in product.get("ES COMBO DNI", "")
        copy = generate_product_copy(
            product.get("TITULO PRODUCTO", "Producto Apolo"),
            product.get("CATEGORÍA", ""),
            is_combo=is_combo,
            price=product.get("PRECIO VENTA ARS", "")
        )
        
        content_package["posts"].append({
            "post_id": f"POST-{today}-{idx+1}",
            "product_id": product.get("HANDLE/ID"),
            "product_title": product.get("TITULO PRODUCTO"),
            "copy": copy,
            "hashtags": "#ApoloMayorista #MayoristaDeConfianza #EmprendedoresArgentina #ModaImportada #StockGarantizado",
            "content_type": "feed_post"
        })
        
        content_package["stories"].append({
            "story_id": f"STORY-{today}-{idx+1}",
            "product_id": product.get("HANDLE/ID"),
            "short_copy": f"🔥 {product.get('TITULO PRODUCTO')} - ¡Stock disponible!",
            "cta": "Deslizá para ver más 👆",
            "content_type": "story"
        })
    
    # Sugerencia de Reel
    content_package["reels_suggestions"] = [
        {
            "reel_id": f"REEL-{today}-01",
            "concept": "Unboxing de ingreso semanal",
            "script": "1) Mostrá la caja cerrada. 2) Abrí y revelá los productos. 3) Mostrá variedad. 4) CTA: 'Escribime para ser aliado'",
            "audio_suggestion": "Trending audio - Upbeat business motivation",
            "duration_seconds": 15
        },
        {
            "reel_id": f"REEL-{today}-02",
            "concept": "Testimonio de aliado + Combo DNI",
            "script": "1) Frase impactante: 'Empecé con el Combo Olimpo'. 2) Mostrá resultados. 3) CTA: 'Vos también podés'",
            "audio_suggestion": "Original audio - Testimonial style",
            "duration_seconds": 30
        }
    ]
    
    return content_package

def export_daily_content_to_csv(content_package: Dict) -> str:
    """
    Exporta el paquete de contenido diario a CSV para descargar o enviar.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    filename = f"contenido_apolo_{today}.csv"
    filepath = os.path.join(CSV_DIR, filename)
    
    with open(filepath, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["TIPO", "ID", "PRODUCTO", "COPY", "HASHTAGS", "CTA"])
        
        for post in content_package.get("posts", []):
            writer.writerow([
                "POST",
                post.get("post_id"),
                post.get("product_title"),
                post.get("copy"),
                post.get("hashtags"),
                ""
            ])
        
        for story in content_package.get("stories", []):
            writer.writerow([
                "STORY",
                story.get("story_id"),
                story.get("product_id"),
                story.get("short_copy"),
                "",
                story.get("cta")
            ])
        
        for reel in content_package.get("reels_suggestions", []):
            writer.writerow([
                "REEL",
                reel.get("reel_id"),
                reel.get("concept"),
                reel.get("script"),
                reel.get("audio_suggestion"),
                f"Duración: {reel.get('duration_seconds')}s"
            ])
    
    return filepath

# ==========================================
# 8. RUTAS FASTAPI - INTERFAZ WEB
# ==========================================

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Página principal con catálogo y selección de productos."""
    catalog = read_catalog_csv()
    
    # Separar combos y productos normales
    combos = [p for p in catalog if "SÍ" in p.get("ES COMBO DNI", "")]
    products = [p for p in catalog if "SÍ" not in p.get("ES COMBO DNI", "")]
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "brand_name": BRAND_NAME,
        "catalog": catalog,
        "combos": combos,
        "products": products,
        "min_units": CATALOG_MIN_UNITS,
        "financing_mode": FINANCING_MODE
    })

@app.get("/checkout", response_class=HTMLResponse)
async def checkout_page(request: Request):
    """Página de checkout con formulario de datos y financiación."""
    return templates.TemplateResponse("checkout.html", {
        "request": request,
        "brand_name": BRAND_NAME,
        "min_units": CATALOG_MIN_UNITS
    })

@app.post("/api/evaluate-financing")
async def api_evaluate_financing(
    dni_number: str = Form(...),
    combo_type: str = Form(...),
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...)
):
    """Endpoint para evaluar financiación con DNI."""
    result = evaluate_dni_financing(dni_number, combo_type, full_name, email, phone)
    
    if result.get("approved"):
        # Enviar OTP y firma digital
        otp_result = send_otp_and_signature(dni_number, result)
        result["otp_info"] = {
            "sent": otp_result.get("otp_sent"),
            "simulated_code": otp_result.get("otp_code_simulated")  # Solo en dev
        }
        
        # Generar pagaré digital
        pagare = generate_digital_signature(dni_number, result.get("approval_code"), result)
        result["pagare_elektronico"] = pagare
    
    return JSONResponse(content=result)

@app.post("/api/verify-otp")
async def api_verify_otp(
    dni: str = Form(...),
    otp: str = Form(...)
):
    """Verifica el código OTP ingresado por el aliado."""
    # En producción, verificar contra Redis/DB
    # Aquí simulamos validación exitosa
    if len(otp) == 6 and otp.isalnum():
        return JSONResponse(content={
            "valid": True,
            "message": "OTP verificado correctamente. Firma digital activada.",
            "next_step": "Procesar pedido y enviar a producción"
        })
    else:
        raise HTTPException(status_code=400, detail="OTP inválido o expirado")

@app.post("/api/process-order")
async def api_process_order(checkout_data: CheckoutRequest, background_tasks: BackgroundTasks):
    """Procesa el pedido completo (productos + POD + notificaciones)."""
    catalog = read_catalog_csv()
    
    # Validar mínimo de carrito
    validation = validate_cart_minimum(checkout_data.items, catalog)
    if not validation.get("valid"):
        raise HTTPException(status_code=400, detail=validation.get("message"))
    
    # Procesar cada ítem
    order_results = []
    for item in checkout_data.items:
        product_info = next((p for p in catalog if p.get("HANDLE/ID") == item.product_id), None)
        
        if not product_info:
            order_results.append({
                "product_id": item.product_id,
                "status": "NOT_FOUND",
                "message": f"Producto {item.product_id} no encontrado"
            })
            continue
        
        # Si es producto POD, procesar con Printify
        if "Printify" in product_info.get("POD EXCLUSIVO", ""):
            pod_result = process_pod_order(
                customer_data=checkout_data.customer_data,
                variant_id=item.product_id,
                print_url=f"https://cdn.apolomayorista.com/designs/{item.product_id}.png",
                quantity=item.quantity
            )
            order_results.append({
                "product_id": item.product_id,
                "type": "POD",
                "result": pod_result
            })
        else:
            # Producto de stock tradicional
            order_results.append({
                "product_id": item.product_id,
                "type": "STOCK",
                "quantity": item.quantity,
                "status": "QUEUED_FOR_SHIPMENT"
            })
    
    # Tarea en segundo plano: enviar confirmación por SMS
    if checkout_data.customer_data.get("phone"):
        background_tasks.add_task(
            send_sms_notification,
            checkout_data.customer_data.get("phone"),
            f"{BRAND_NAME}: ¡Pedido confirmado! Total: {len(checkout_data.items)} productos. Te enviaremos el tracking en las próximas 24hs."
        )
    
    return JSONResponse(content={
        "status": "SUCCESS",
        "order_id": f"ORD-{secrets.token_hex(8)}",
        "items_processed": len(order_results),
        "results": order_results,
        "message": "Pedido procesado exitosamente. ¡Gracias por confiar en Apolo Mayorista!"
    })

@app.get("/api/daily-content")
async def api_get_daily_content(format: str = "json"):
    """Obtiene el paquete de contenido diario para aliados."""
    catalog = read_catalog_csv()
    content_package = generate_daily_content_package(catalog)
    
    if format.lower() == "csv":
        filepath = export_daily_content_to_csv(content_package)
        return FileResponse(
            path=filepath,
            media_type="text/csv",
            filename=os.path.basename(filepath),
            headers={"Content-Disposition": f"attachment; filename={os.path.basename(filepath)}"}
        )
    
    return JSONResponse(content=content_package)

@app.get("/api/catalog")
async def api_get_catalog():
    """Obtiene el catálogo completo en formato JSON."""
    catalog = read_catalog_csv()
    return JSONResponse(content={
        "brand": BRAND_NAME,
        "min_units": CATALOG_MIN_UNITS,
        "total_products": len(catalog),
        "products": catalog
    })

@app.post("/api/webhook/printify")
async def printify_webhook(request: Request):
    """
    Webhook para recibir confirmaciones de Printify.
    Configurar en dashboard de Printify: https://app.printify.com/#/settings/api
    """
    try:
        payload = await request.json()
        
        # Verificar firma del webhook (en producción validar signature header)
        event_type = payload.get("event", "")
        order_data = payload.get("data", {})
        
        if event_type == "order:completed":
            # Pedido completado - notificar al aliado
            customer_email = order_data.get("address_to", {}).get("email")
            if customer_email and SMS_SERVICE_ENABLED:
                # Enviar email/SMS de confirmación
                pass
        
        return JSONResponse(content={"status": "received", "event": event_type})
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Webhook error: {str(e)}")

# ==========================================
# 9. PLANTILLAS HTML (Generadas dinámicamente)
# ==========================================
def create_templates():
    """Crea las plantillas HTML necesarias para la interfaz web."""
    
    # Plantilla index.html
    index_html = '''<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ brand_name }} - Catálogo Mayorista</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        .gradient-bg { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
        .card-hover:hover { transform: translateY(-4px); box-shadow: 0 10px 20px rgba(0,0,0,0.15); }
    </style>
</head>
<body class="bg-gray-50">
    <!-- Header -->
    <header class="gradient-bg text-white py-6 shadow-lg">
        <div class="container mx-auto px-4">
            <h1 class="text-3xl font-bold">{{ brand_name }}</h1>
            <p class="mt-2 text-lg opacity-90">Tu socio estratégico en accesorios importados</p>
            <p class="text-sm mt-1 opacity-75">📦 Reposición semanal | 💳 Combos financiados con DNI | 📸 Contenido listo para usar</p>
        </div>
    </header>

    <!-- Main Content -->
    <main class="container mx-auto px-4 py-8">
        <!-- Combos Financiados Section -->
        <section class="mb-12">
            <h2 class="text-2xl font-bold text-gray-800 mb-4">🚀 Combos Financiados (Solo con DNI)</h2>
            <div class="grid md:grid-cols-3 gap-6">
                {% for combo in combos %}
                <div class="bg-white rounded-xl shadow-md p-6 card-hover transition-all duration-300 border-l-4 border-purple-500">
                    <span class="bg-purple-100 text-purple-700 px-3 py-1 rounded-full text-xs font-semibold">FINANCIADO</span>
                    <h3 class="text-xl font-bold mt-3">{{ combo['TITULO PRODUCTO'] }}</h3>
                    <p class="text-gray-600 mt-2">{{ combo['ES COMBO DNI'] }}</p>
                    <p class="text-2xl font-bold text-purple-600 mt-3">${{ combo['PRECIO VENTA ARS'] }}</p>
                    <button onclick="addToCart('{{ combo['HANDLE/ID'] }}', true)" class="mt-4 w-full bg-purple-600 hover:bg-purple-700 text-white py-2 rounded-lg font-semibold transition">
                        Agregar al Carrito
                    </button>
                </div>
                {% endfor %}
            </div>
        </section>

        <!-- Productos Regulares Section -->
        <section class="mb-12">
            <h2 class="text-2xl font-bold text-gray-800 mb-4">🔥 Ingreso Semanal & Reposición</h2>
            <p class="text-gray-600 mb-4">Mínimo de compra: {{ min_units }} unidades (excepto combos)</p>
            <div class="grid md:grid-cols-4 gap-6">
                {% for product in products %}
                <div class="bg-white rounded-xl shadow-md p-4 card-hover transition-all duration-300">
                    <span class="bg-blue-100 text-blue-700 px-2 py-1 rounded text-xs">{% if 'POD' in product.get('POD EXCLUSIVO', '') %}POD{% else %}STOCK{% endif %}</span>
                    <h3 class="font-bold mt-2 h-12 overflow-hidden">{{ product['TITULO PRODUCTO'] }}</h3>
                    <p class="text-sm text-gray-500">{{ product['CATEGORÍA'] }}</p>
                    <p class="text-lg font-bold text-blue-600 mt-2">${{ product['PRECIO VENTA ARS'] }}</p>
                    <div class="mt-3">
                        <input type="number" id="qty-{{ product['HANDLE/ID'] }}" min="1" value="1" class="w-20 border rounded px-2 py-1">
                        <button onclick="addToCart('{{ product['HANDLE/ID'] }}', false)" class="ml-2 bg-blue-600 hover:bg-blue-700 text-white px-3 py-1 rounded text-sm transition">
                            Agregar
                        </button>
                    </div>
                </div>
                {% endfor %}
            </div>
        </section>

        <!-- Cart Floating Button -->
        <div class="fixed bottom-6 right-6">
            <button onclick="viewCart()" class="bg-green-600 hover:bg-green-700 text-white px-6 py-3 rounded-full shadow-lg font-semibold flex items-center transition">
                🛒 <span id="cart-count" class="ml-2">0</span> productos
            </button>
        </div>
    </main>

    <!-- Footer -->
    <footer class="bg-gray-800 text-white py-6 mt-12">
        <div class="container mx-auto px-4 text-center">
            <p>{{ brand_name }} © {{ datetime.now().year }}</p>
            <p class="text-sm opacity-75 mt-2">Trabajamos codo a codo para que vendas más</p>
            <a href="/checkout" class="inline-block mt-4 bg-white text-gray-800 px-6 py-2 rounded-lg font-semibold hover:bg-gray-100 transition">
                Ir a Checkout
            </a>
        </div>
    </footer>

    <script>
        let cart = [];
        
        function addToCart(productId, isCombo) {
            const qtyInput = document.getElementById(`qty-${productId}`);
            const quantity = qtyInput ? parseInt(qtyInput.value) : 1;
            
            cart.push({ product_id: productId, quantity: quantity, is_combo: isCombo });
            updateCartCount();
            
            // Feedback visual
            alert(`✅ Producto agregado al carrito`);
        }
        
        function updateCartCount() {
            document.getElementById('cart-count').textContent = cart.length;
        }
        
        function viewCart() {
            if (cart.length === 0) {
                alert('El carrito está vacío. Agregá productos o combos.');
                return;
            }
            
            // Guardar en localStorage y redirigir
            localStorage.setItem('apolloCart', JSON.stringify(cart));
            window.location.href = '/checkout';
        }
    </script>
</body>
</html>'''

    # Plantilla checkout.html
    checkout_html = '''<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Checkout - {{ brand_name }}</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-gray-50">
    <header class="bg-gradient-to-r from-purple-600 to-indigo-600 text-white py-6">
        <div class="container mx-auto px-4">
            <h1 class="text-3xl font-bold">{{ brand_name }} - Checkout</h1>
            <p class="mt-2">Completá tus datos para finalizar el pedido</p>
        </div>
    </header>

    <main class="container mx-auto px-4 py-8">
        <div class="grid md:grid-cols-2 gap-8">
            <!-- Formulario de Datos -->
            <div class="bg-white rounded-xl shadow-md p-6">
                <h2 class="text-xl font-bold mb-4">📋 Datos del Aliado</h2>
                <form id="checkoutForm" class="space-y-4">
                    <div>
                        <label class="block text-sm font-medium text-gray-700">Nombre Completo *</label>
                        <input type="text" name="full_name" required class="mt-1 w-full border rounded-lg px-3 py-2">
                    </div>
                    <div>
                        <label class="block text-sm font-medium text-gray-700">DNI *</label>
                        <input type="text" name="dni" required minlength="7" maxlength="9" pattern="[0-9]+" class="mt-1 w-full border rounded-lg px-3 py-2">
                    </div>
                    <div>
                        <label class="block text-sm font-medium text-gray-700">Email *</label>
                        <input type="email" name="email" required class="mt-1 w-full border rounded-lg px-3 py-2">
                    </div>
                    <div>
                        <label class="block text-sm font-medium text-gray-700">Teléfono (con código de área) *</label>
                        <input type="tel" name="phone" required placeholder="11XXXXXXXX" class="mt-1 w-full border rounded-lg px-3 py-2">
                    </div>
                    <div>
                        <label class="block text-sm font-medium text-gray-700">Dirección de Envío *</label>
                        <input type="text" name="address" required class="mt-1 w-full border rounded-lg px-3 py-2">
                    </div>
                    <div class="grid grid-cols-2 gap-4">
                        <div>
                            <label class="block text-sm font-medium text-gray-700">Ciudad *</label>
                            <input type="text" name="city" required class="mt-1 w-full border rounded-lg px-3 py-2">
                        </div>
                        <div>
                            <label class="block text-sm font-medium text-gray-700">Código Postal *</label>
                            <input type="text" name="zip" required class="mt-1 w-full border rounded-lg px-3 py-2">
                        </div>
                    </div>

                    <!-- Sección de Financiación -->
                    <div class="border-t pt-4 mt-4">
                        <h3 class="font-bold text-lg mb-3">💳 ¿Solicitás financiación con DNI?</h3>
                        <select name="combo_type" id="comboSelect" class="w-full border rounded-lg px-3 py-2">
                            <option value="">No solicito financiación</option>
                            <option value="Olimpo">Combo Olimpo ($75k total - Pagá $50k hoy)</option>
                            <option value="Titan">Combo Titán ($100k total - Pagá $75k hoy)</option>
                            <option value="Heroico">Combo Heroico ($150k total - Pagá $100k hoy)</option>
                        </select>
                        <p class="text-xs text-gray-500 mt-2">El saldo restante se paga a 10 días. Requiere firma digital por SMS.</p>
                    </div>

                    <button type="submit" class="w-full bg-purple-600 hover:bg-purple-700 text-white py-3 rounded-lg font-bold text-lg transition">
                        Procesar Pedido
                    </button>
                </form>

                <!-- Modal de OTP (oculto inicialmente) -->
                <div id="otpModal" class="hidden fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center">
                    <div class="bg-white rounded-xl p-6 max-w-md w-full mx-4">
                        <h3 class="text-xl font-bold mb-4">🔐 Verificación de Seguridad</h3>
                        <p class="text-gray-600 mb-4">Te enviamos un código por SMS. Ingresalo para continuar:</p>
                        <input type="text" id="otpInput" maxlength="6" placeholder="______" class="w-full border-2 rounded-lg px-4 py-3 text-center text-2xl tracking-widest">
                        <button onclick="verifyOTP()" class="w-full mt-4 bg-green-600 hover:bg-green-700 text-white py-2 rounded-lg font-semibold">
                            Verificar Código
                        </button>
                        <p class="text-xs text-gray-500 mt-2">(En modo desarrollo, revisá la consola para ver el código simulado)</p>
                    </div>
                </div>
            </div>

            <!-- Resumen del Pedido -->
            <div class="bg-white rounded-xl shadow-md p-6">
                <h2 class="text-xl font-bold mb-4">🛒 Resumen del Pedido</h2>
                <div id="cartSummary" class="space-y-3">
                    <p class="text-gray-500">Cargando productos...</p>
                </div>
                <div class="border-t mt-4 pt-4">
                    <div class="flex justify-between text-lg font-bold">
                        <span>Total:</span>
                        <span id="orderTotal">$0.00</span>
                    </div>
                </div>
            </div>
        </div>
    </main>

    <script>
        let cart = JSON.parse(localStorage.getItem('apolloCart') || '[]');
        let financingData = null;

        // Mostrar carrito
        function renderCart() {
            const summaryDiv = document.getElementById('cartSummary');
            if (cart.length === 0) {
                summaryDiv.innerHTML = '<p class="text-gray-500">El carrito está vacío</p>';
                return;
            }

            summaryDiv.innerHTML = cart.map(item => `
                <div class="flex justify-between items-center">
                    <span>${item.product_id} x${item.quantity}</span>
                    <span class="text-sm text-gray-500">${item.is_combo ? 'COMBO' : 'PRODUCTO'}</span>
                </div>
            `).join('');
        }

        renderCart();

        // Manejar envío del formulario
        document.getElementById('checkoutForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const formData = new FormData(e.target);
            const comboType = formData.get('combo_type');
            
            // Si hay financiación solicitada
            if (comboType) {
                const response = await fetch('/api/evaluate-financing', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/x-www-form-urlencoded'},
                    body: new URLSearchParams({
                        dni_number: formData.get('dni'),
                        combo_type: comboType,
                        full_name: formData.get('full_name'),
                        email: formData.get('email'),
                        phone: formData.get('phone')
                    })
                });
                
                const result = await response.json();
                
                if (result.approved) {
                    financingData = result;
                    document.getElementById('otpModal').classList.remove('hidden');
                    console.log('Código OTP simulado:', result.otp_info?.simulated_code);
                } else {
                    alert('Financiación rechazada: ' + result.reason);
                }
            } else {
                // Sin financiación, procesar directamente
                processOrder(formData);
            }
        });

        async function verifyOTP() {
            const otp = document.getElementById('otpInput').value;
            
            const response = await fetch('/api/verify-otp', {
                method: 'POST',
                headers: {'Content-Type': 'application/x-www-form-urlencoded'},
                body: new URLSearchParams({dni: financingData.dni, otp: otp})
            });
            
            const result = await response.json();
            
            if (result.valid) {
                document.getElementById('otpModal').classList.add('hidden');
                alert('✅ ' + result.message);
                // Continuar con el proceso de orden
            } else {
                alert('❌ Código inválido');
            }
        }

        async function processOrder(formData) {
            const orderData = {
                items: cart,
                customer_data: {
                    first_name: formData.get('full_name').split(' ')[0],
                    last_name: formData.get('full_name').split(' ').slice(1).join(' '),
                    email: formData.get('email'),
                    phone: formData.get('phone'),
                    address: formData.get('address'),
                    city: formData.get('city'),
                    zip_code: formData.get('zip'),
                    country_code: 'AR'
                },
                financing_requested: !!formData.get('combo_type'),
                combo_type: formData.get('combo_type') || null
            };

            const response = await fetch('/api/process-order', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(orderData)
            });

            const result = await response.json();
            
            if (result.status === 'SUCCESS') {
                alert('✅ ' + result.message + '\\n\\nID de pedido: ' + result.order_id);
                localStorage.removeItem('apolloCart');
                window.location.href = '/';
            } else {
                alert('Error: ' + JSON.stringify(result));
            }
        }
    </script>
</body>
</html>'''

    # Guardar plantillas
    with open(os.path.join(TEMPLATES_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html.replace("{{ datetime.now().year }}", str(datetime.now().year)))
    
    with open(os.path.join(TEMPLATES_DIR, "checkout.html"), "w", encoding="utf-8") as f:
        f.write(checkout_html)
    
    print(f"[✓] Plantillas HTML creadas en {TEMPLATES_DIR}")

# Crear plantillas al iniciar
create_templates()

# ==========================================
# 10. BLOQUE DE EJECUCIÓN PRINCIPAL
# ==========================================
if __name__ == "__main__":
    print(f"=== SISTEMA CENTRAL {BRAND_NAME.upper()} v2.0 ===")
    print(f"📍 Directorio base: {BASE_DIR}")
    print(f"📁 Templates: {TEMPLATES_DIR}")
    print(f"📊 CSV Exports: {CSV_DIR}")
    print(f"📦 Mínimo de compra: {CATALOG_MIN_UNITS} unidades")
    print(f"💳 Financiación DNI: {FINANCING_MODE}")
    print(f"📱 SMS Service: {'ENABLED' if SMS_SERVICE_ENABLED else 'DISABLED (Simulación)'}")
    print()

    # Crear catálogo de ejemplo si no existe
    if not os.path.exists(get_catalog_path()):
        create_sample_csv(get_catalog_path())

    # Ejecutar servidor FastAPI
    print("🚀 Iniciando servidor web en http://localhost:8000")
    print("   - Catálogo: http://localhost:8000/")
    print("   - Checkout: http://localhost:8000/checkout")
    print("   - API Docs: http://localhost:8000/docs")
    print("   - Daily Content: http://localhost:8000/api/daily-content")
    print()
    
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
