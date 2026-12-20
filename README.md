# Gestor de tareas

Aplicación web de gestión de tareas con Django y Django REST Framework: autenticación JWT, interfaz HTML de registro e inicio de sesión y una API REST para usuarios y tareas.

## 1. Información general

| Concepto | Detalle |
| --- | --- |
| Lenguaje | Python 3.15.2 |
| Framework | Django 6.1.2 |
| API | Django REST Framework 3.18.3 |
| Autenticación | SimpleJWT 5.5.1 |
| Base de datos | SQLite (`db.sqlite3`) |
| Interfaz | Español |

Estas versiones describen el entorno en el que se ejecutaron las pruebas; no imponen actualizaciones. Selenium WebDriver 4.53.0 y Chrome for Testing 158.0.8127.36 son los usados por la batería (sección 6).

Paquetes: `gestor_tareas/` (configuración y enrutado raíz) y `tareas/` (modelos, API, plantillas, JavaScript y pruebas). Las pruebas de navegador están en `selenium_tests/`.

## 2. Instalación y ejecución

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py runserver
```

Interfaz web: <http://localhost:8000/>. Todos los comandos Django de este documento usan el intérprete del entorno virtual (`.\venv\Scripts\python.exe`).

## 3. Base de datos y credenciales

`db.sqlite3` está versionado y se comparte entre ejecuciones locales. El modelo `Usuario` extiende `AbstractUser` y añade `rol` (`administrador` o `usuario`); la autorización se basa en ese campo, no en los permisos internos de Django. Migraciones: `0001_initial` y `0002_usuario_nombre_completo` (aditiva, conserva usuarios y contraseñas).

| Uso | Usuario | Contraseña | Rol |
| --- | --- | --- | --- |
| Administración | `admin` | `admin` | `administrador` |
| Usuario estándar | `usuario2` | `usuario2` | `usuario` |

`admin` se recrea en cada `migrate` mediante una señal `post_migrate`; `usuario2` solo existe en la BD de desarrollo. Idioma `es`, zona horaria `UTC`, backend de correo en consola (no envía correos reales) y panel de administración en `/admin/`.

> **Advertencia:** credenciales solo de desarrollo. Las pruebas Selenium crean usuarios reales en `db.sqlite3`: no las ejecutes contra una BD de producción y haz una copia de seguridad antes.

## 4. API

Rutas bajo `/api/` salvo las indicadas como raíz.

| Método | Ruta | Descripción |
| --- | --- | --- |
| POST | `/api/token/` | Tokens JWT (SimpleJWT). |
| POST | `/api/token/refresh/` | Renovación del token de acceso. |
| POST | `/api/login/` | Inicio de sesión personalizado: devuelve tokens y datos del usuario. |
| POST | `/api/logout/` | Invalida el token de actualización (lista negra). |
| GET | `/api/perfil/` | Datos del usuario autenticado. |
| GET | `/api/admin/usuarios/` | Listado de usuarios (solo administradores). |
| GET, PATCH | `/api/admin/usuarios/<id>/` | Consulta y modificación de rol o estado. |
| GET | `/api/admin-restringido/` | Endpoint de ejemplo exclusivo para administradores. |
| GET, POST | `/api/tareas/` | Listado y creación de tareas. |
| GET, PUT, PATCH, DELETE | `/api/tareas/<id>/` | Detalle, modificación y eliminación. |
| — | `/`, `/registro/`, `/tareas/`, `/api/perfil-vista/` | Pantallas HTML: login, registro, tareas y perfil. |

Reglas principales:

- JWT de acceso de 15 minutos y actualización de 1 día, con rotación y lista negra. El cliente guarda los tokens en `localStorage`, renueva el access una sola vez ante un 401 y blacklistea el refresh al cerrar sesión.
- Registro (`/registro/` → `POST /api/register/`): nombre completo, correo y contraseña. Correo único sin distinguir mayúsculas; contraseña de 8 a 20 caracteres; todos los errores se devuelven juntos y la disponibilidad del correo se comprueba al final. `nombre_completo` admite valores repetidos; el `username` interno se genera a partir del nombre con sufijos `_1`, `_2`… y es el que se usa para iniciar sesión.
- Administradores ven todas las tareas y pueden asignarlas a usuarios **activos** con `usuario_id`. Los usuarios estándar solo ven y gestionan las suyas; si envían `usuario_id` reciben 403.
- Detalle, PATCH y DELETE filtran por propietario: incluso un administrador obtiene 404 en tareas ajenas. `usuario` es de solo lectura en el serializer, así que PATCH no puede reasignar la tarea.

## 5. Pruebas con Django

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py test
```

La suite tiene **54 pruebas**:

| Archivo | Pruebas | Contenido |
| --- | --- | --- |
| `tareas/tests.py` | 19 | Administración de usuarios, registro y permisos de tareas. |
| `tareas/tests_cu01.py` | 35 | 27 casos del CU-01 (CP-01 a CP-27) y 8 pruebas de compatibilidad. |

Las pruebas se ejecutan sobre una base de datos de prueba aislada: no modifican `db.sqlite3`. Django escribe el progreso en `stderr`, por lo que en PowerShell puede aparecer un estilo de error aunque el resultado final sea `OK`; verifica esa línea, no el formato del mensaje. `selenium_tests/test_selenium.py` no ejecuta nada al importarse, así que no interfiere con `manage.py test`.

## 6. Pruebas con Selenium (CU-01)

### 6.1. Qué cubre

Los 27 casos del caso de uso **Registro de usuarios**, según caja negra de la Unidad 2: particiones de equivalencia (CP-01 a CP-12), valores límite (CP-13 a CP-18) y causa-efecto (CP-19 a CP-27). Cada caso abre `/registro/` en Chrome, completa los tres campos, pulsa "Crear cuenta", espera el mensaje y comprueba:

- el mensaje de éxito o error esperado;
- qué campos se informan como inválidos (texto `campo: mensaje` generado por el JavaScript de la plantilla);
- si el usuario se creó (o no) en la base de datos, consultando el ORM de Django.

Las entradas proceden de la planilla implementada en `tareas/tests_cu01.py` (nombres como `José Pérez`, correos como `jose@gmail` y contraseñas de 5, 7, 8, 9, 19, 20, 21 y 23 caracteres).

### 6.2. Requisitos

Entorno virtual y dependencias instaladas (`selenium` ya está en `requirements.txt`), servidor Django activo, Google Chrome (Selenium Manager descarga Chrome for Testing y `chromedriver` si faltan, en `%USERPROFILE%\.cache\selenium`) y permisos de escritura sobre `db.sqlite3`.

### 6.3. Flujo de ejecución

Con el servidor iniciado en una terminal (`.\venv\Scripts\python.exe manage.py runserver`), en otra terminal:

```powershell
# 1. Cuenta previa necesaria para CP-12 y CP-24; una sola vez, idempotente
.\venv\Scripts\python.exe -m selenium_tests.preparar_base

# 2. Ejecutar la batería (completa por omisión)
.\venv\Scripts\python.exe -m selenium_tests.test_selenium

# 3. Ver qué se eliminaría (solo muestra información)
.\venv\Scripts\python.exe -m selenium_tests.limpiar_datos_prueba

# 4. Confirmar la limpieza, solo después de revisar el paso 3
.\venv\Scripts\python.exe -m selenium_tests.limpiar_datos_prueba --confirmar
```

`preparar_base.py` asegura `jose@gmail.com` (`cuenta_previa_cu01`, contraseña `Ab1!Ab1!Ab1!`, rol `usuario`). Si ya existía, lo conserva sin tocar contraseña, rol ni estado y no lo marca como generado; si lo crea, guarda su identificador en `selenium_tests/.cuenta_previa_generada.txt` (ignorado por Git). Ese marcador es lo que permite a la limpieza distinguirlo de una cuenta preexistente.

Cada ejecución genera un sufijo `sel_AAAAMMDDHHMMSS_xxxxxx`: los correos de los casos aceptados son únicos por pasada, así que no hace falta restaurar la BD entre ejecuciones. La limpieza solo elimina correos con el formato exacto `jose.cpNN+sel_AAAAMMDDHHMMSS_xxxxxx@gmail.com` y, si existe el marcador, la cuenta previa; nunca administradores ni usuarios ajenos a la batería.

### 6.4. Configuración

`selenium_tests/configuracion.py` define `URL_REGISTRO` (`http://127.0.0.1:8000/registro/` por defecto), `TIEMPO_ESPERA` (10 segundos) y `crear_navegador()` (Chrome maximizado). Variables de entorno opcionales:

| Variable | Valor por defecto | Uso |
| --- | --- | --- |
| `SELENIUM_URL_BASE` | `http://127.0.0.1:8000` | Cambiar el servidor objetivo. |
| `SELENIUM_ESPERA` | `10` | Segundos máximos de espera. |
| `SELENIUM_HEADLESS` | sin valor | Si es `1`, Chrome corre sin ventana visible. |

Ejemplo en modo headless: `$env:SELENIUM_HEADLESS = '1'` antes del comando de ejecución. La sincronización usa `WebDriverWait` y esperas explícitas de Selenium, sin `time.sleep()`.

### 6.5. Ejecutar casos concretos

Los identificadores no distinguen mayúsculas y se separan con espacios:

```powershell
.\venv\Scripts\python.exe -m selenium_tests.test_selenium TODOS
.\venv\Scripts\python.exe -m selenium_tests.test_selenium CP-02
.\venv\Scripts\python.exe -m selenium_tests.test_selenium CP-12 CP-24
```

Un caso inexistente muestra un aviso y termina con código `2`. Si faltara la cuenta previa para CP-12 o CP-24, la batería lo advierte al arrancar.

### 6.6. Resultados

Para cada caso se muestra una entrada con los datos ingresados (contraseña enmascarada como `********`, como máximo su longitud), resultado esperado, obtenido y estado:

- **APROBADO**: mensaje, campos con error y estado de la BD coinciden con la planilla.
- **RECHAZADO**: la aplicación respondió de forma distinta; el bloque indica la diferencia.
- **ERROR DE EJECUCIÓN**: problema técnico (servidor caído, Chrome no disponible, timeout), no un error de validación.

Al final se imprime un resumen con totales y porcentaje de aprobación. Código de salida: `0` si todo se aprobó, `1` si hubo rechazos o errores, `2` si falló la configuración inicial. Cada pasada guarda un informe en `selenium_tests/resultados/ejecucion_<sufijo>.txt` (carpeta ignorada por Git, sin contraseñas).

### 6.7. Estructura

```text
selenium_tests/
├── __init__.py                 # Marca el paquete.
├── configuracion.py            # URL, espera, variables de entorno y Chrome.
├── datos_prueba.py             # Los 27 casos y el generador de sufijo.
├── funciones.py                # Formulario, errores por campo y consultas al ORM.
├── casos_prueba.py             # Ejecución de casos e informes.
├── test_selenium.py            # Punto de entrada.
├── preparar_base.py            # Cuenta previa de CP-12 y CP-24.
├── limpiar_datos_prueba.py     # Simulación y limpieza con --confirmar.
└── resultados/                 # Informes por ejecución (no versionado).
```

`.cuenta_previa_generada.txt` aparece solo cuando `preparar_base.py` creó la cuenta; tampoco se versiona.

### 6.8. Problemas frecuentes

| Síntoma | Acción |
| --- | --- |
| `No se pudo iniciar Chrome` | Instalar Chrome o revisar `%USERPROFILE%\.cache\selenium`. |
| `Timeout` esperando el mensaje | Confirmar `runserver` y, si hace falta, definir `SELENIUM_URL_BASE`. |
| CP-12/CP-24 rechazados por "correo no registrado" | Ejecutar `-m selenium_tests.preparar_base`. |
| `manage.py test` detecta un error en `selenium_tests` | Ejecutar siempre con `-m selenium_tests.test_selenium`. |
| La ventana de Chrome molesta | Definir `$env:SELENIUM_HEADLESS = '1'`. |
