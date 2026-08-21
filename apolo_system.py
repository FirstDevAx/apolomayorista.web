import os
import csv
import json
import requests
from typing import Dict, Any, List, Optional

# ==========================================
# 1. CONFIGURACIÓN Y VARIABLES DE ENTORNO
# ==========================================
BRAND_NAME = os.getenv("BRAND_NAME", "Apolo Mayorista")
CATALOG_MIN_UNITS = int(os.getenv("CATALOG_MIN_UNITS", 3))
FINANCING_MODE = os.getenv("FINANCING_MODE", "DNI_COMBO_ENABLED")
PRINTIFY_API_KEY = os.getenv("PRINTIFY_API_KEY", "YOUR_PRINTIFY_API_KEY")
PRINTIFY_SHOP_ID = os.getenv("PRINTIFY_SHOP_ID", "YOUR_SHOP_ID")

# ==========================================
# 2. EVALUACIÓN Y FINANCIACIÓN CON DNI
# ==========================================
def evaluate_dni_financing(dni_number: str, combo_type: str) -> Dict[str, Any]:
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
            "reason": f"El combo '{combo_type}' no existe. Opciones válidas: Heroico, Titan, Olimpo."
        }
    
    # Simulación de Scoring básico (DNI válido)
    if not dni_number.isdigit() or len(dni_number) < 7:
        return {
            "status": "REJECTED",
            "reason": "DNI inválido para scoring automático."
        }

    data = combos[combo_type]
    return {
        "status": "APPROVED",
        "brand": BRAND_NAME,
        "dni": dni_number,
        "combo": combo_type,
        "valor_total": data["value"],
        "paga_hoy": data["upfront"],
        "financiado_10_dias": data["financed"],
        "requiere_firma_sms": True,
        "mensaje": f"¡Felicidades! Combo {combo_type} aprobado. Pagás ${data['upfront']} hoy y el resto a 10 días."
    }

# ==========================================
# 3. PROCESAMIENTO POD (PRINT ON DEMAND)
# ==========================================
def process_pod_order(customer_data: Dict[str, Any], variant_id: str, print_url: str) -> Dict[str, Any]:
    """
    Procesa pedidos automatizados Print on Demand (1 a 1,000,000 unidades) vía API de Printify.
    """
    endpoint = f"https://api.printify.com/v1/shops/{PRINTIFY_SHOP_ID}/orders.json"
    headers = {
        "Authorization": f"Bearer {PRINTIFY_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "external_id": customer_data.get("order_id"),
        "line_items": [{
            "product_id": variant_id,
            "quantity": customer_data.get("quantity", 1),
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
    
    # En desarrollo / simulación
    if PRINTIFY_API_KEY == "YOUR_PRINTIFY_API_KEY":
        return {
            "status": "SIMULATED_SUCCESS",
            "message": "Orden POD construida correctamente (Modo Simulación). Configure API Key real.",
            "payload_sent": payload
        }
        
    try:
        response = requests.post(endpoint, json=payload, headers=headers)
        return response.json()
    except Exception as e:
        return {"status": "ERROR", "details": str(e)}

# ==========================================
# 4. GESTIÓN Y CARGA DEL CATÁLOGO CSV
# ==========================================
def read_catalog_csv(file_path: str) -> List[Dict[str, Any]]:
    """
    Lee e interpreta el catálogo CSV estructurado para Apolo Mayorista.
    """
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
        ["pod-oversize-apolo-01", "Remera Oversize 11:11 Lineal Apolo", "Edición POD Global", "35000.00", "1", "NO", "Printify API"]
    ]
    with open(file_path, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

# ==========================================
# 5. MOTOR DE COMUNICACIÓN Y CONTENIDO
# ==========================================
def generate_product_copy(product_title: str, is_combo: bool = False) -> str:
    """
    Genera mensajes de venta optimizados con el tono de voz oficial de APOLO MAYORISTA.
    """
    if is_combo:
        return (
            f"🚀 ¡Atención Aliado! Potenciá tu negocio hoy con el {product_title}.\n"
            f"Llevate el stock ahora, financiá una parte solo con tu DNI y pagalo en 10 días.\n"
            f"Trabajamos codo a codo para que vendas más. ¡Escribinos para activar tu combo!"
        )
    else:
        return (
            f"🔥 INGRESO SEMANAL & REPOSICIÓN: {product_title}\n"
            f"En APOLO MAYORISTA renovamos stock todas las semanas con productos importados de alta rotación.\n"
            f"Recordá que tenés contenido listo para subir a tus redes hoy mismo. Mínimo de compra: {CATALOG_MIN_UNITS} unidades."
        )

# ==========================================
# BLOQUE DE EJECUCIÓN PRINCIPAL
# ==========================================
if __name__ == "__main__":
    print(f"=== SISTEMA CENTRAL {BRAND_NAME.upper()} ===")
    print(f"Regla de compra mínima: {CATALOG_MIN_UNITS} unidades.\n")

    # 1. Prueba de Evaluación de Combo DNI
    print("--- 1. Evaluación de Financiación DNI ---")
    resultado_dni = evaluate_dni_financing(dni_number="38492011", combo_type="Heroico")
    print(json.dumps(resultado_dni, indent=2, ensure_ascii=False))

    # 2. Carga y lectura del Catálogo
    print("\n--- 2. Lectura de Catálogo CSV ---")
    catalogo_path = "catalogo_apolo.csv"
    items = read_catalog_csv(catalogo_path)
    print(f"Total productos cargados: {len(items)}")

    # 3. Generación de Copy para primer producto
    print("\n--- 3. Generador de Contenido para Redes ---")
    if items:
        primer_item = items[0]
        es_combo = "SÍ" in primer_item.get("ES COMBO DNI", "")
        copy = generate_product_copy(primer_item["TITULO PRODUCTO"], is_combo=es_combo)
        print(copy)
