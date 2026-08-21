# 🚀 SISTEMA CENTRAL COMPLETO - APOLO MAYORISTA v2.0

## Director de Comunicación, Copywriter Estratégico y Estratega de Contenidos Mayorista

---

## 📋 DESCRIPCIÓN GENERAL

Sistema integral para la gestión de ventas mayoristas, financiación con DNI, procesamiento POD (Print On Demand) y generación automatizada de contenido para aliados comerciales.

---

## ✅ MÓDULOS IMPLEMENTADOS

### 1. **Evaluación y Financiación con DNI**
- Combos disponibles: **Heroico**, **Titán**, **Olimpo**
- Scoring automático basado en DNI
- Pagaré electrónico a 10 días con firma digital HMAC-SHA256

### 2. **Firma Digital y Notificación SMS/OTP**
- Generación de OTP de 6 dígitos para verificación
- Integración con Twilio (configurable)
- Modo simulación para desarrollo
- Pagaré electrónico con validez legal

### 3. **Procesamiento POD (Print On Demand)**
- Integración directa con API de Printify
- Soporte para pedidos de 1 a 1,000,000 de unidades
- Webhook de confirmación de pago
- Modo simulación sin API Key real

### 4. **Gestión de Catálogo CSV**
- Lectura automática de `catalogo_apolo.csv`
- Auto-creación de catálogo de muestra
- Validación de mínimos de compra (3 unidades o combos)

### 5. **Motor de Comunicación y Contenido**
- Generación de copys con tono de voz oficial Apolo
- Paquete diario de contenido (posts, stories, reels)
- Exportación a CSV para distribución a aliados

### 6. **Interfaz Web / Checkout (FastAPI + Jinja2)**
- Catálogo interactivo con TailwindCSS
- Carrito de compras con localStorage
- Formulario de checkout con validación
- Modal de verificación OTP

### 7. **API REST Completa**
- `/api/evaluate-financing` - Evaluar combo DNI
- `/api/verify-otp` - Verificar código OTP
- `/api/process-order` - Procesar pedido completo
- `/api/daily-content` - Obtener contenido diario (JSON/CSV)
- `/api/catalog` - Catálogo en JSON
- `/api/webhook/printify` - Webhook de Printify

---

## 🛠️ INSTALACIÓN

### Requisitos Previos
- Python 3.8+
- pip

### Pasos de Instalación

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Configurar variables de entorno (opcional)
export BRAND_NAME="Apolo Mayorista"
export PRINTIFY_API_KEY="tu_api_key_real"
export PRINTIFY_SHOP_ID="tu_shop_id"
export TWILIO_ACCOUNT_SID="tu_account_sid"
export TWILIO_AUTH_TOKEN="tu_auth_token"
export TWILIO_PHONE_NUMBER="+1234567890"
export SMS_SERVICE_ENABLED="true"

# 3. Ejecutar el sistema
python apolo_system_complete.py
```

### Variables de Entorno

| Variable | Descripción | Valor por Defecto |
|----------|-------------|-------------------|
| `BRAND_NAME` | Nombre de la marca | "Apolo Mayorista" |
| `CATALOG_MIN_UNITS` | Mínimo de unidades para compra | 3 |
| `FINANCING_MODE` | Modo de financiación | "DNI_COMBO_ENABLED" |
| `PRINTIFY_API_KEY` | API Key de Printify | "YOUR_PRINTIFY_API_KEY" |
| `PRINTIFY_SHOP_ID` | Shop ID de Printify | "YOUR_SHOP_ID" |
| `TWILIO_ACCOUNT_SID` | Account SID de Twilio | "" |
| `TWILIO_AUTH_TOKEN` | Auth Token de Twilio | "" |
| `TWILIO_PHONE_NUMBER` | Número de Twilio | "" |
| `SMS_SERVICE_ENABLED` | Habilitar SMS real | "false" |

---

## 🌐 ENDPOINTS WEB

| Ruta | Método | Descripción |
|------|--------|-------------|
| `/` | GET | Catálogo interactivo (home) |
| `/checkout` | GET | Página de checkout |
| `/api/evaluate-financing` | POST | Evaluar financiación con DNI |
| `/api/verify-otp` | POST | Verificar código OTP |
| `/api/process-order` | POST | Procesar pedido completo |
| `/api/daily-content` | GET | Contenido diario (formato: json/csv) |
| `/api/catalog` | GET | Catálogo en formato JSON |
| `/api/webhook/printify` | POST | Webhook para Printify |
| `/docs` | GET | Documentación Swagger UI |

---

## 💳 COMBOS FINANCIADOS

| Combo | Valor Total | Paga Hoy | Financiado (10 días) |
|-------|-------------|----------|---------------------|
| **Olimpo** | $75.000 | $50.000 | $25.000 |
| **Titán** | $100.000 | $75.000 | $25.000 |
| **Heroico** | $150.000 | $100.000 | $50.000 |

---

## 📁 ESTRUCTURA DE ARCHIVOS

```
/workspace/
├── apolo_system_complete.py    # Sistema principal
├── requirements.txt            # Dependencias Python
├── catalogo_apolo.csv          # Catálogo de productos
├── templates/
│   ├── index.html              # Página de catálogo
│   └── checkout.html           # Página de checkout
├── csv_exports/
│   └── contenido_apolo_YYYY-MM-DD.csv  # Contenido diario exportado
└── static/                     # Archivos estáticos (CSS, JS, imágenes)
```

---

## 🔐 SEGURIDAD Y FIRMA DIGITAL

El sistema implementa firma digital para pagarés electrónicos usando:
- **Algoritmo**: HMAC-SHA256
- **Key**: Nombre de la marca (personalizable)
- **Datos firmados**: DNI, approval_code, combo_type, monto_financiado, fecha_vencimiento, timestamp

Ejemplo de payload firmado:
```json
{
  "dni": "38492011",
  "approval_code": "a1b2c3d4e5f6",
  "combo_type": "Heroico",
  "monto_financiado": 50000,
  "fecha_vencimiento": "2026-08-31",
  "timestamp": "2026-08-21T04:48:00.000000",
  "brand": "Apolo Mayorista",
  "digital_signature": "ed27596fad12bbbf6d685d2ec9d3f45ed06e6116..."
}
```

---

## 🧪 TESTING

Ejecutar tests automáticos:

```bash
python -c "
from apolo_system_complete import *

# Test de financiación
resultado = evaluate_dni_financing('38492011', 'Heroico', 'Juan Perez', 'juan@test.com', '1112345678')
print(f'Status: {resultado[\"status\"]}')

# Test de catálogo
catalogo = read_catalog_csv()
print(f'Productos: {len(catalogo)}')

# Test de contenido
content = generate_daily_content_package(catalogo)
print(f'Posts: {len(content[\"posts\"])}')
"
```

---

## 🚀 PRÓXIMOS PASOS (PRODUCCIÓN)

### Para habilitar funcionalidades reales:

1. **Printify Integration**
   ```bash
   export PRINTIFY_API_KEY="tu_api_key_real_de_printify"
   export PRINTIFY_SHOP_ID="tu_shop_id"
   ```

2. **Twilio SMS**
   ```bash
   export TWILIO_ACCOUNT_SID="ACxxxxxxxxxxxxx"
   export TWILIO_AUTH_TOKEN="tu_auth_token"
   export TWILIO_PHONE_NUMBER="+1234567890"
   export SMS_SERVICE_ENABLED="true"
   ```

3. **Base de Datos (Producción)**
   - Reemplazar almacenamiento en memoria por Redis/PostgreSQL
   - Implementar persistencia de OTPs y sesiones
   - Agregar autenticación de usuarios

4. **Webhook de Printify**
   - Configurar en dashboard: https://app.printify.com/#/settings/api
   - URL: `https://tu-dominio.com/api/webhook/printify`
   - Validar signature header en producción

5. **HTTPS/SSL**
   - Usar reverse proxy (nginx) con SSL
   - Configurar certificados Let's Encrypt

---

## 📞 SOPORTE

Para consultas sobre el sistema:
- Revisar documentación en `/docs` (Swagger UI)
- Ver logs de ejecución en consola
- Chequear modo simulación vs. producción en variables de entorno

---

## 🎯 NARRATIVA DE MARCA

> **"Elegir a Apolo es y será la mejor opción porque crecemos juntos"**

- No somos un proveedor pasivo; somos un socio estratégico
- Trabajamos codo a codo con nuestros aliados
- Reposición semanal constante de productos importados
- Contenido listo para usar todos los días
- Financiación accesible solo con DNI

---

**© 2026 Apolo Mayorista - Todos los derechos reservados**
