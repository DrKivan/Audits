# Checklist de Prueba Estática — IEEE 1028

> **Estándar de referencia:** IEEE Std 1028-2008 (Standard for Software Reviews and Audits)
> **Aplicación auditada:** DemoAuditApp (C# / .NET 8)
> **Versión:** 1.0

---

## Introducción

Este checklist formaliza la auditoría estática del repositorio `DemoAuditApp` siguiendo la estructura de la Sección 5 (Software Review) y Sección 6 (Software Audit) de IEEE 1028. Cubre seis dominios de control que deben verificarse antes de aprobar un merge al branch principal. Cada ítem se identifica con un código (`CHK-XX-YY`) que luego se mapea a reglas automatizables en `audit-script.py` y a reglas de `Microsoft.CodeAnalysis.NetAnalyzers`.

**Códigos de severidad:**
- **C** = Crítico (frena el merge)
- **A** = Alto (frena el merge en esta entrega)
- **M** = Medio (advertencia, requiere plan de corrección)
- **B** = Bajo (mejora continua)

---

## 1. Estándares de Código

| ID | Verificación | Severidad | Regla automatizada |
|----|--------------|-----------|--------------------|
| CHK-01-01 | ¿El código compila sin errores? | C | `dotnet build` exit code = 0 |
| CHK-01-02 | ¿No hay warnings del compilador? | A | `Microsoft.CodeAnalysis.NetAnalyzers` (CAxxxx) |
| CHK-01-03 | ¿Se respeta la guía de estilo C# (PascalCase para públicos)? | M | CA1707 |
| CHK-01-04 | ¿Nombres de clases y métodos descriptivos? | M | CA1715, CA1716 |
| CHK-01-05 | ¿Sin miembros `public` innecesarios? | M | CA1024 |
| CHK-01-06 | ¿Uso de `var` solo cuando el tipo es evidente? | B | IDE0008 |
| CHK-01-07 | ¿Indentación consistente (4 espacios)? | B | EditorConfig + IDE0055 |

---

## 2. Seguridad Básica

| ID | Verificación | Severidad | Regla automatizada |
|----|--------------|-----------|--------------------|
| CHK-02-01 | ¿Toda entrada del usuario es validada antes de usarse? | C | `audit-script.py` → `SEC-001` |
| CHK-02-02 | ¿No se usa `Parse` sin `TryParse` en entrada externa? | C | `audit-script.py` → `SEC-002` |
| CHK-02-03 | ¿No hay contraseñas/secrets hardcodeados? | C | CA3076, búsqueda de patrones |
| CHK-02-04 | ¿No se usa `eval` ni reflexión insegura? | A | CA3001, CA3003 |
| CHK-02-05 | ¿Validación de rangos numéricos? | A | `audit-script.py` → `SEC-003` |
| CHK-02-06 | ¿Sanitización antes de logging? | M | CA3008 |

---

## 3. Mantenibilidad

| ID | Verificación | Severidad | Regla automatizada |
|----|--------------|-----------|--------------------|
| CHK-03-01 | ¿Manejo de excepciones en operaciones propensas a fallos? | A | `audit-script.py` → `MAN-001` |
| CHK-03-02 | ¿Bloques `try/catch` específicos (no `catch (Exception)` genérico)? | M | CA1031 |
| CHK-03-03 | ¿Sin código duplicado (DRY)? | M | Analizador manual |
| CHK-03-04 | ¿Complejidad ciclomática < 10 por método? | M | CA1502 |
| CHK-03-05 | ¿Métodos < 50 líneas? | M | CA1502 + umbral propio |
| CHK-03-06 | ¿Lógica de negocio sin bugs evidentes (off-by-one, etc.)? | A | `audit-script.py` → `LOG-001` |
| CHK-03-07 | ¿Sin `TODO`/`HACK`/`FIXME` sin ticket asociado? | B | Búsqueda textual |

---

## 4. Documentación

| ID | Verificación | Severidad | Regla automatizada |
|----|--------------|-----------|--------------------|
| CHK-04-01 | ¿Todo método/clase pública tiene comentario XML `<summary>`? | M | `audit-script.py` → `DOC-001` |
| CHK-04-02 | ¿El archivo de proyecto tiene `<Description>`? | B | Inspección .csproj |
| CHK-04-03 | ¿Existe README.md con instrucciones de build/run? | M | Verificación de archivo |
| CHK-04-04 | ¿El CHANGELOG está actualizado? | B | Verificación de archivo |
| CHK-04-05 | ¿Comentarios explican el "por qué", no el "qué"? | B | Revisión manual |

---

## 5. Buenas Prácticas C#

| ID | Verificación | Severidad | Regla automatizada |
|----|--------------|-----------|--------------------|
| CHK-05-01 | ¿Uso de `using` statements para IDisposable? | A | CA2000 |
| CHK-05-02 | ¿No hay `async void` fuera de event handlers? | A | CA2007 |
| CHK-05-03 | ¿Strings comparados con `OrdinalIgnoreCase` cuando aplica? | M | CA1307 |
| CHK-05-04 | ¿Cultura especificada en operaciones de parseo/formato? | M | CA1304, CA1305 |
| CHK-05-05 | ¿Uso de `nameof()` en lugar de strings para argumentos? | B | CA2208 |
| CHK-05-06 | ¿Sin `Console.WriteLine` en lógica de negocio (solo UI)? | M | Búsqueda textual |

---

## 6. Cumplimiento DevOps

| ID | Verificación | Severidad | Regla automatizada |
|----|--------------|-----------|--------------------|
| CHK-06-01 | ¿Existen pruebas unitarias (xUnit/NUnit/MSTest)? | A | `audit-script.py` → `DEV-002` |
| CHK-06-02 | ¿Code Coverage ≥ 70%? | A | `dotnet test --collect:"XPlat Code Coverage"` |
| CHK-06-03 | ¿Pipeline CI/CD ejecuta auditoría en cada PR? | C | Verificación `audit.yml` |
| CHK-06-04 | ¿Pipeline frena el merge ante hallazgos críticos? | C | `audit-script.py` exit 1 |
| CHK-06-05 | ¿Se genera reporte automático como artefacto? | M | `actions/upload-artifact` |
| CHK-06-06 | ¿Logging estructurado integrado (ILogger/Serilog)? | M | `audit-script.py` → `DEV-001` |
| CHK-06-07 | ¿Análisis de vulnerabilidades en dependencias? | M | `dotnet list package --vulnerable` |
| CHK-06-08 | ¿Versionado semántico en paquetes publicados? | B | Inspección .csproj |

---

## Mapeo de reglas a herramientas

| Origen | Reglas | Herramienta |
|--------|--------|-------------|
| .NET Analyzers | CAxxxx, IDEyyyy | `Microsoft.CodeAnalysis.NetAnalyzers` (vía `dotnet build`) |
| Custom Python | SEC, MAN, DOC, LOG, DEV | `audit-script.py` (parseo + heurísticas) |
| CI/CD | Flujo de pipeline | `.github/workflows/audit.yml` |

---

## Criterio de aprobación

- **0 hallazgos críticos** + **0 hallazgos altos** → ✅ Merge aprobado
- **Cualquier hallazgo crítico** → ❌ Merge bloqueado
- **Hallazgos altos en esta entrega** → ❌ Merge bloqueado (política inicial estricta)
- **Solo hallazgos medios/bajos** → ⚠️ Merge condicionado con plan de corrección
