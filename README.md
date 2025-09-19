# ERP Documents - Sistema de Gestión de Documentos

Sistema de gestión de documentos empresariales con flujos de validación y almacenamiento en AWS S3.

## Descripción General

Esta aplicación Django REST Framework permite a las empresas gestionar documentos con flujos de validación personalizables. Los documentos se almacenan en AWS S3 y el sistema maneja la autenticación JWT, validaciones jerárquicas y URLs pre-firmadas para subida y descarga segura.

## Características Principales

- **Gestión de Documentos**: Subida, descarga y almacenamiento seguro en AWS S3
- **Flujos de Validación**: Sistema configurable de aprobación por pasos con múltiples usuarios
- **Autenticación JWT**: Sistema de autenticación basado en tokens
- **URLs Pre-firmadas**: Subida y descarga directa a/desde S3 sin exponer credenciales
- **Validación Jerárquica**: Los usuarios de mayor jerarquía pueden aprobar pasos anteriores automáticamente

## Tecnologías Utilizadas

- **Backend**: Django 5.2.6 + Django REST Framework 3.16.1
- **Base de Datos**: PostgreSQL con psycopg2-binary
- **Almacenamiento**: AWS S3 con boto3
- **Autenticación**: JWT con django-rest-framework-simplejwt
- **Variables de Entorno**: python-dotenv

## Configuración del Entorno

### 1. Clonar el Repositorio

```bash
git clone <repository-url>
cd erp_documents
```

### 2. Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar Variables de Entorno

Crear archivo `.env` en la raíz del proyecto:

```env
# AWS S3 Configuration
AWS_ACCESS_KEY_ID=tu_access_key
AWS_SECRET_ACCESS_KEY=tu_secret_key
AWS_STORAGE_BUCKET_NAME=tu_bucket_name
AWS_REGION=us-east-1
PRESIGNED_URL_EXPIRATION=3600

# Database Configuration
DB_NAME=nombre_base_datos
DB_USER=usuario_db
DB_PASSWORD=password_db
DB_HOST=127.0.0.1
DB_PORT=5432
```

### 4. Configurar Base de Datos

```bash
python manage.py migrate
```

### 5. Crear Datos de Prueba

```bash
python script.py
```

## Estructura del Proyecto

```
erp_documents/
├── documents/                 # App principal de documentos
│   ├── models.py             # Modelos de datos
│   ├── views.py              # Vistas de la API
│   ├── urls.py               # URLs de la app
│   └── services/             # Lógica de negocio
│       ├── document.py       # Servicio de documentos
│       ├── storage.py        # Servicio de almacenamiento S3
│       ├── validation.py     # Servicio de validación
│       └── document_validation.py # Servicio de validación de documentos
├── erp_documents/            # Configuración del proyecto
│   ├── settings.py           # Configuración de Django
│   ├── urls.py               # URLs principales
│   └── utils/
│       └── uuid.py           # Utilidades para UUID
├── requirements.txt          # Dependencias
├── manage.py                 # Comando de gestión de Django
└── script.py                 # Script para crear datos de prueba
```

## Modelos de Datos

### User
Modelo de usuario personalizado que extiende AbstractUser:
- `id`: UUID (Primary Key)
- `username`: Nombre de usuario único
- `email`: Email único
- `first_name`, `last_name`: Nombre y apellido
- `created_at`: Fecha de creación

### Company
Entidad empresa:
- `id`: UUID (Primary Key)
- `name`: Nombre de la empresa

### BusinessEntity
Entidad de negocio genérica usando Generic Foreign Keys:
- `content_type`: Tipo de contenido
- `object_id`: ID del objeto referenciado
- `content_object`: Objeto genérico

### Document
Documento principal:
- `id`: UUID (Primary Key)
- `company`: Referencia a Company
- `entity`: Referencia a BusinessEntity
- `name`: Nombre del documento
- `mime_type`: Tipo MIME
- `size_bytes`: Tamaño en bytes
- `bucket_key`: Clave en S3
- `validation_status`: Estado de validación (P/A/R)
- `created_by`: Usuario creador
- `created_at`: Fecha de creación

### ValidationFlow
Flujo de validación:
- `document`: Relación 1:1 con Document
- `enabled`: Si está habilitado

### ValidationStep
Paso de validación:
- `flow`: Referencia a ValidationFlow
- `order`: Orden del paso
- `approver`: Usuario aprobador
- `status`: Estado del paso (P/A/R)

### ValidationAction
Acción de validación:
- `step`: Referencia a ValidationStep
- `actor`: Usuario que ejecuta la acción
- `action`: Tipo de acción (A/R)
- `reason`: Razón de la acción
- `timestamp`: Momento de la acción

## API Endpoints

### Autenticación

#### Obtener Token
```http
POST /api/token/
Content-Type: application/json

{
  "username": "tu_usuario",
  "password": "tu_password"
}
```

**Respuesta:**
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

#### Refrescar Token
```http
POST /api/token/refresh/
Content-Type: application/json

{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

### Gestión de Documentos

#### Crear Documento
```http
POST /api/documents/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "company_id": "50b4faec-02df-4c5f-a330-bc3cf6beb811",
  "entity": {
    "entity_type": "company",
    "entity_id": "50b4faec-02df-4c5f-a330-bc3cf6beb811"
  },
  "document": {
    "name": "documento.pdf",
    "mime_type": "application/pdf",
    "size_bytes": 123456,
    "bucket_key": "companies/50b4faec-02df-4c5f-a330-bc3cf6beb811/docs/documento.pdf"
  },
  "validation_flow": {
    "enabled": true,
    "steps": [
      {
        "order": 1,
        "approver_user_id": "6948294d-152b-42aa-9fb9-5671d0464723"
      },
      {
        "order": 2,
        "approver_user_id": "d7f83fb9-1177-4206-983d-e51ef011af83"
      }
    ]
  }
}
```

**Respuesta:**
```json
{
  "document_id": "fcede0e1-bfa2-4b5e-a770-81de7fe9acf6",
  "upload_url": "https://s3.amazonaws.com/bucket/key?AWSAccessKeyId=...",
  "bucket_key": "companies/50b4faec-02df-4c5f-a330-bc3cf6beb811/docs/documento.pdf",
  "message": "Document metadata saved. Use upload_url to upload file.",
  "validation_status": "P"
}
```

#### Descargar Documento
```http
GET /api/documents/{document_id}/download/
Authorization: Bearer <access_token>
```

**Respuesta:**
```json
{
  "download_url": "https://s3.amazonaws.com/bucket/key?AWSAccessKeyId=..."
}
```

#### Aprobar Documento
```http
POST /api/documents/{document_id}/approve/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "actor_user_id": "1399bb01-11e4-470f-8572-d19a60a54f9b",
  "reason": "Cumple con todos los requisitos."
}
```

**Respuesta:**
```json
{
  "message": "Document approved successfully"
}
```

#### Rechazar Documento
```http
POST /api/documents/{document_id}/reject/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "actor_user_id": "1399bb01-11e4-470f-8572-d19a60a54f9b",
  "reason": "Documento ilegible, requiere mejor calidad."
}
```

**Respuesta:**
```json
{
  "message": "Document rejected successfully"
}
```

## Flujo de Validación

### Características del Sistema de Validación

1. **Flujo Opcional**: La validación puede estar habilitada o deshabilitada por documento
2. **Pasos Ordenados**: Los pasos tienen un orden específico (1, 2, 3, etc.)
3. **Validación Jerárquica**: Un usuario de mayor jerarquía puede aprobar pasos anteriores automáticamente
4. **Estados**: Cada paso puede estar en estado Pendiente (P), Aprobado (A) o Rechazado (R)
5. **Auditoría**: Todas las acciones quedan registradas con timestamp y razón

### Lógica de Aprobación

Cuando un usuario aprueba un documento:
1. Se verifica que el usuario sea un aprobador válido
2. Se aprueban automáticamente todos los pasos anteriores pendientes
3. Se aprueba el paso del usuario actual
4. Si no quedan pasos pendientes, el documento se marca como aprobado

### Lógica de Rechazo

Cuando un usuario rechaza un documento:
1. Se verifica que el usuario sea un aprobador válido
2. El documento se marca inmediatamente como rechazado
3. El flujo de validación se detiene

## Ejemplos de Uso

### 1. Flujo Completo de Subida de Documento

```bash
# 1. Obtener token de autenticación
curl -X POST http://127.0.0.1:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "usuario_prueba1", "password": "password123"}'

# 2. Crear documento con flujo de validación
curl -X POST http://127.0.0.1:8000/api/documents/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "company_id": "50b4faec-02df-4c5f-a330-bc3cf6beb811",
    "entity": {
      "entity_type": "company",
      "entity_id": "50b4faec-02df-4c5f-a330-bc3cf6beb811"
    },
    "document": {
      "name": "contrato.pdf",
      "mime_type": "application/pdf",
      "size_bytes": 234567,
      "bucket_key": "companies/50b4faec-02df-4c5f-a330-bc3cf6beb811/docs/contrato.pdf"
    },
    "validation_flow": {
      "enabled": true,
      "steps": [
        {"order": 1, "approver_user_id": "6948294d-152b-42aa-9fb9-5671d0464723"},
        {"order": 2, "approver_user_id": "d7f83fb9-1177-4206-983d-e51ef011af83"}
      ]
    }
  }'

# 3. Subir archivo usando la upload_url recibida
curl -X PUT "<upload_url_from_response>" \
  -H "Content-Type: application/pdf" \
  --data-binary @contrato.pdf
```

### 2. Flujo de Aprobación

```bash
# Aprobar documento como primer aprobador
curl -X POST http://127.0.0.1:8000/api/documents/fcede0e1-bfa2-4b5e-a770-81de7fe9acf6/approve/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "actor_user_id": "6948294d-152b-42aa-9fb9-5671d0464723",
    "reason": "Documento revisado y aprobado"
  }'
```

### 3. Descarga de Documento

```bash
# Obtener URL de descarga
curl -X GET http://127.0.0.1:8000/api/documents/fcede0e1-bfa2-4b5e-a770-81de7fe9acf6/download/ \
  -H "Authorization: Bearer <access_token>"

# Descargar archivo usando la download_url recibida
curl -X GET "<download_url_from_response>" -o documento_descargado.pdf
```

## Códigos de Error Comunes

| Código | Descripción |
|--------|-------------|
| 400 | Datos de entrada inválidos |
| 401 | Token de autenticación requerido o inválido |
| 404 | Documento, usuario o entidad no encontrada |
| 409 | Conflicto (documento duplicado) |
| 500 | Error interno del servidor |

## Seguridad

- **Autenticación JWT**: Todos los endpoints requieren autenticación
- **URLs Pre-firmadas**: Acceso temporal y seguro a S3
- **Validación de UUID**: Verificación de formato de identificadores
- **Transacciones Atómicas**: Consistencia en operaciones de validación
- **Variables de Entorno**: Configuración sensible protegida

## Desarrollo y Testing

### Ejecutar Servidor de Desarrollo

```bash
python manage.py runserver
```

### Crear Datos de Prueba

El script `script.py` crea usuarios y empresas de prueba:

```bash
python script.py
```

### Usuarios de Prueba Creados

Después de ejecutar `script.py`, tendrás disponibles los siguientes usuarios:

| Usuario | Password | ID |
|---------|----------|-----|
| usuario_prueba1 | password123 | 1399bb01-11e4-470f-8572-d19a60a54f9b |
| usuario_prueba2 | password123 | 6948294d-152b-42aa-9fb9-5671d0464723 |
| usuario_prueba3 | password123 | d7f83fb9-1177-4206-983d-e51ef011af83 |

### Empresa de Prueba

| Empresa | ID |
|---------|-----|
| Empresa de Prueba | 50b4faec-02df-4c5f-a330-bc3cf6beb811 |

## Configuración de AWS S3

Para usar el sistema de almacenamiento, necesitas:

1. **Bucket S3**: Crear un bucket en AWS S3
2. **Credenciales IAM**: Usuario con permisos de lectura/escritura en el bucket
3. **Políticas de CORS**: Configurar CORS si necesitas acceso desde navegador
