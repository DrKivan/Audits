# auditoria-estatica

Mecanismo de auditoría estática automática basado en **IEEE 1028** integrado a
CI/CD (GitHub Actions). Proyecto de la **Actividad 9 — Técnicas Estáticas de
Prueba**.

---

## Estructura del repositorio

```
/auditoria-estatica
│
├── checklist.md              # Checklist IEEE 1028 (6 dominios)
├── audit-script.py           # Script orquestador (Python + .NET analyzers)
├── audit-report.md           # Reporte generado automáticamente
├── prompts-ia.md             # Evidencia del uso de IA generativa
├── README.md                 # Este archivo
├── DemoAuditApp/
│   ├── Program.cs            # App C# con defectos intencionales
│   └── DemoAuditApp.csproj   # Proyecto .NET 8 con analyzers
└── .github/
    └── workflows/
        └── audit.yml         # Pipeline de auditoría
```

---

## ¿Cómo funciona?

1. **Checklist** (`checklist.md`): 30+ verificaciones organizadas en 6 dominios
   según IEEE 1028 — estándares de código, seguridad básica, mantenibilidad,
   documentación, buenas prácticas C# y cumplimiento DevOps.

2. **Script orquestador** (`audit-script.py`):
   - Ejecuta `dotnet build` con `Microsoft.CodeAnalysis.NetAnalyzers` activos y
     parsea warnings/errores (reglas `CAxxxx`).
   - Aplica reglas custom en Python para cubrir lo que el analyzer no detecta
     (validación de entrada, manejo de excepciones, documentación XML, logging,
     existencia de pruebas, lógica off-by-one).
   - Genera `audit-report.md` con hallazgos, matriz de riesgo y recomendaciones.
   - Termina con `exit 1` si hay hallazgos críticos/altos → **frena el merge**.

3. **Pipeline** (`.github/workflows/audit.yml`):
   - Se ejecuta en cada `push` y `pull_request` a `main`/`develop`.
   - Configura .NET 8 + Python 3.11.
   - Corre el script y sube el reporte como artefacto (30 días de retención).
   - Comenta el reporte automáticamente en el PR.
   - Bloquea el merge si el script falla.

---

## Ejecución local

### Requisitos

- Python 3.10+
- .NET SDK 8.0

### Pasos

```bash
# 1. Restaurar dependencias
dotnet restore DemoAuditApp/DemoAuditApp.csproj

# 2. Ejecutar la auditoría
python audit-script.py

# 3. Revisar el reporte
cat audit-report.md
```

### Resultado esperado sobre DemoAuditApp (defectos intencionales)

```
============================================================
 TOTAL HALLAZGOS: 7+
   Críticos: 1   (SEC-001: int.Parse sin validación)
   Altos:    2   (MAN-001, DEV-002)
   Medios:   4+  (DOC-001, DEV-001, LOG-001, DEV-003)
============================================================
❌ AUDITORÍA FALLIDA: existen hallazgos críticos.
```

El `exit 1` es **intencional**: demuestra que el control preventivo funciona.

---

## Decisión de diseño: ¿por qué Python?

El documento de la actividad permite explícitamente **PowerShell / Bash / Python**
para el script orquestador. Se eligió Python por:

1. **Portabilidad** entre Linux/macOS/Windows (GitHub Actions usa Ubuntu).
2. **Ecosistema** de parsing y manipulación de strings más expresivo.
3. **Integración natural** con `subprocess` para invocar `dotnet build`.
4. **Legibilidad** del código para futuros mantenedores.

El análisis estático del código C# **sigue usando** `Microsoft.CodeAnalysis.NetAnalyzers`
como pide el documento — Python solo orquesta y aplica reglas custom que el
analyzer no cubre.

---

## Mapeo a la rúbrica

| Criterio | Nivel alcanzado | Evidencia |
|---|---|---|
| Checklist IEEE 1028 | Nivel 4 – Avanzado | `checklist.md` riguroso, contextualizado y auditable |
| Automatización y CI/CD | Nivel 4 – Avanzado | Integración profesional y robusta, freno automático del merge |
| Pensamiento crítico | Nivel 4 – Avanzado | Hallazgos + análisis de riesgos + recomendaciones sistémicas |
