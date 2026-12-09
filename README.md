# ClientHub

Aplicación web CRM con frontend en HTML/CSS/JS, backend en Python y base de datos en **Microsoft SQL Server**.

---

## 1. Requisitos previos (en la PC donde se vaya a abrir)

1. **Python 3** (3.10 o superior) — [python.org](https://www.python.org/downloads/)
   - Durante la instalación en Windows, marcar **"Add Python to PATH"**.
2. **Microsoft SQL Server** (Express, Developer o estándar) corriendo en el equipo.
3. **ODBC Driver 18 for SQL Server** — normalmente se instala con SQL Server o SSMS; si no está instalado, descargarlo desde Microsoft (*Microsoft ODBC Driver 18 for SQL Server*).
4. **Paquete `pyodbc`** de Python (se instala en el paso 2).

---

## 2. Cómo ejecutar el proyecto paso a paso

1. Descarga/descomprime la carpeta `ClientHub` y abre una terminal (PowerShell o CMD) **dentro de la carpeta `ClientHub`** (donde está `server.py`).

2. Instala la librería de conexión a SQL Server:
   ```powershell
   pip install pyodbc
   ```

3. Indica el nombre de tu instancia de SQL Server (si es distinta a `.\HUMBERTO`):
   - Si usas **SQL Server Express**:
     ```powershell
     $env:CLIENTHUB_SQL_SERVER=".\SQLEXPRESS"
     ```
   - Si usas la **instancia predeterminada**:
     ```powershell
     $env:CLIENTHUB_SQL_SERVER="localhost"
     ```
   - Si usas la instancia `.\HUMBERTO`, no hace falta definir esta variable.

   *(Opcional)* Si tu SQL Server usa usuario y contraseña (autenticación SQL) en lugar de autenticación de Windows:
   ```powershell
   $env:CLIENTHUB_SQL_USER="tu_usuario"
   $env:CLIENTHUB_SQL_PASSWORD="tu_password"
   ```

4. Inicia el servidor:
   ```powershell
   python server.py
   ```
   Al arrancar, el sistema **crea automáticamente** en tu SQL Server:
   - La base de datos `ClientHub` (si no existe)
   - Todas las tablas (`dbo.users`, `dbo.clients`, `dbo.inter`, `dbo.resets`, `dbo.sessions`)
   - El usuario administrador inicial

5. Abre tu navegador y entra a:
   ```
   http://127.0.0.1:8000
   ```

---

## 3. Credenciales iniciales

- **Correo**: `admin@clienthub.com`
- **Contraseña**: `admin123`
- También puedes crear cuentas nuevas desde la pantalla de inicio en **«¿No tienes cuenta? Regístrate»**.

> **Nota sobre datos existentes:** La base de datos se crea vacía (solo con el administrador) la primera vez que se ejecuta en un SQL Server nuevo. Si necesitas compartir clientes/registros ya cargados con otra persona, genera un respaldo `.bak` de la base `ClientHub` desde SSMS y restáuralo en el SQL Server del otro equipo.

---

## 4. Cómo ejecutar las pruebas automatizadas

Para comprobar que la base de datos, autenticación, clientes, seguimiento y permisos funcionan correctamente:

```powershell
python -m unittest tests/test_api.py -v
```
*(Las pruebas crean una base temporal `ClientHub_Test_...` en SQL Server y la eliminan al terminar).*

---

## 5. Estructura del proyecto

```
ClientHub/
├── index.html               Punto de entrada del frontend
├── server.py                Servidor HTTP + API REST
├── README.md                Esta guía
├── db/
│   ├── schema.sql           Esquema relacional T-SQL para SQL Server
│   └── database.py          Conexión pyodbc, inicialización y hash PBKDF2
├── tests/
│   └── test_api.py          Pruebas de integración de API y SQL Server
├── css/                     Estilos generales y por pantalla
└── js/
    ├── config/constants.js  Estados, tipos, colores y modo demostración
    ├── data/store.js        Capa de datos conectada a la API (/api/*)
    ├── services/            Sesión, tema y recuperación de contraseña
    ├── ui/components.js     Toast y modales
    ├── utils/helpers.js     Utilidades de formato y DOM
    ├── views/               Pantallas (login, panel, clientes, detalle, seguimiento, reportes, usuarios, config)
    ├── router.js            Navegación y acciones
    ├── state.js             Estado global de la UI
    └── main.js              Arranque y restauración de sesión
```

> No cambies el orden de los `<script>` en `index.html`.

---

## 6. Solución de problemas comunes

- **`pyodbc` no encontrado**: ejecuta `pip install pyodbc`.
- **Error de conexión a SQL Server**: verifica en *Servicios* (`services.msc`) que tu servicio de SQL Server esté **En ejecución** y que `CLIENTHUB_SQL_SERVER` coincida con el nombre de tu instancia (ej. `.\SQLEXPRESS` o `localhost`).
- **Error de driver ODBC**: verifica tener instalado `ODBC Driver 18 for SQL Server` (o define `$env:CLIENTHUB_SQL_DRIVER="ODBC Driver 17 for SQL Server"` si tienes la versión 17).
