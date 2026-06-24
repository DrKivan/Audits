# Evidencia de uso de IA Generativa

> Documento que registra los prompts y respuestas utilizadas con IA generativa
> para apoyar la elaboración del mecanismo de auditoría estática IEEE 1028.

---

## Prompt 1 — Generación del checklist inicial

**Usuario:**

> Actúa como auditor de sistemas y experto en IEEE 1028.
> Necesito un checklist de pruebas estáticas para auditar una aplicación C#.
> El checklist debe evaluar:
> - estándares de codificación
> - seguridad básica
> - mantenibilidad
> - documentación
> - buenas prácticas DevOps
> Devuelve el checklist en formato tabla Markdown con ID, verificación, severidad y regla automatizable.

**Respuesta IA (resumida):**

La IA devolvió una tabla con 6 dominios y ~30 ítems. Esa base fue refinada manualmente
para:

- Añadir el dominio "Buenas prácticas C#" por separado (sugerido por la rúbrica).
- Ajustar severidades a la política de la empresa (crítico = frena merge).
- Mapear cada ítem a una regla `CAxxxx` de .NET Analyzers o a un código custom
  (`SEC-001`, `MAN-001`, etc.) ejecutable desde Python.

El resultado final está en `checklist.md`.

---

## Prompt 2 — Conversión del checklist en reglas automatizables

**Usuario:**

> Convierte el checklist anterior en reglas automatizables.
> Para cada ítem indica:
> 1. Si se puede resolver con Microsoft.CodeAnalysis.NetAnalyzers (regla CAxxxx) o
>    necesita un script custom.
> 2. Si es custom, dame el snippet en Python que detecte el problema en un archivo .cs.

**Respuesta IA (resumida):**

La IA clasificó los ítems en dos grupos:

- **Vía .NET Analyzers:** CHK-01-02, CHK-01-03, CHK-05-01, CHK-05-02, etc.
  (CA1707, CA2000, CA2007, etc.)
- **Vía Python custom:** CHK-02-01 (SEC-001), CHK-03-01 (MAN-001),
  CHK-04-01 (DOC-001), CHK-06-01 (DEV-001), CHK-06-02 (DEV-002),
  CHK-03-06 (LOG-001).

Los snippets sugeridos fueron la base de las funciones `check_input_validation()`,
`check_exception_handling()`, `check_documentation()`, `check_logging()`,
`check_tests()` y `check_logic_issues()` en `audit-script.py`.

---

## Prompt 3 — Diseño del script orquestador

**Usuario:**

> Tengo el checklist y las reglas. Ahora necesito un script en Python que:
> 1. Ejecute `dotnet build` con analyzers activos y parsee la salida.
> 2. Aplique las reglas custom de Python.
> 3. Genere `audit-report.md` con hallazgos, riesgos y recomendaciones.
> 4. Salga con código 1 si hay hallazgos críticos (para frenar el merge en GitHub Actions).
>
> Devuelve el script completo con docstrings y manejo de errores.

**Respuesta IA (resumida):**

La IA devolvió la estructura base de `audit-script.py` con:

- Función `run_dotnet_build()` que captura stdout/stderr.
- Parser regex para líneas con formato `file(line,col): error/warning code: msg`.
- Reglas custom separadas en funciones.
- Generación de Markdown estructurado.
- `sys.exit(1)` cuando hay hallazgos críticos.

Refinamientos manuales posteriores:

- Añadido modo estricto (`STRICT_MODE`) que también frena por hallazgos altos.
- Añadida deduplicación de hallazgos del analyzer (vía `seen` set).
- Añadida sección de "Análisis de Riesgos" y "Prevención sistémica" para
  alcanzar Nivel 4 de la rúbrica (Impacto real, prevención y visión sistémica).

---

## Prompt 4 — Pipeline de GitHub Actions

**Usuario:**

> Genera un workflow `audit.yml` para GitHub Actions que:
> - Se ejecute en push y pull_request a main/develop.
> - Configure .NET 8 y Python 3.11.
> - Ejecute `python audit-script.py`.
> - Suba `audit-report.md` como artefacto.
> - Comente el reporte automáticamente en el PR si aplica.
> - Frenel merge si el script sale con código distinto de cero.

**Respuesta IA (resumida):**

La IA devolvió la primera versión del workflow. Refinamientos manuales:

- Cambio de `actions/checkout@v3` a `@v4` (versión actual).
- Añadido paso explícito `dotnet add package Microsoft.CodeAnalysis.NetAnalyzers`
  para garantizar el paquete aun si el `.csproj` no lo referencia.
- Añadido `continue-on-error: false` explícito para documentar la intención.
- Añadido paso final que emite `::error::` para que el resultado se vea claramente
  en la UI de GitHub.

---

## Prompt 5 — Refinamiento del reporte

**Usuario:**

> Mejora el reporte Markdown generado por el script para que incluya:
> - Resumen ejecutivo con métricas.
> - Hallazgos agrupados por severidad.
> - Análisis de riesgos con matriz probabilidad-impacto.
> - Recomendaciones clasificadas en inmediatas, madurez y sistémicas.
> - Conclusiones que justifiquen el valor del mecanismo.

**Respuesta IA (resumida):**

La IA propuso la estructura actual del `audit-report.md` con 5 secciones. El
reporte final cumple con el Nivel 4 de la rúbrica "Pensamiento crítico (auditoría)":
lista defectos, analiza riesgos, propone mejoras y aporta visión sistémica.

---

## Notas sobre el uso de IA

- **Verificación humana:** todas las respuestas de la IA fueron revisadas y
  ajustadas al contexto específico de la actividad.
- **Aprendizaje:** la IA fue especialmente útil para acelerar la generación de
  boilerplate (regex, GitHub Actions syntax) y para sugerir categorías de
  riesgos.
- **Limitaciones detectadas:** la IA tendía a sobre-generalizar severidades;
  fue necesario alinearlas manualmente con la política "crítico = frena merge".
- **Trazabilidad:** los códigos de regla (`SEC-001`, `MAN-001`, etc.) permiten
  trazar cada hallazgo hasta su origen en el checklist o en el analyzer de .NET.
