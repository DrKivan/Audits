# Reporte de Auditoría Estática (IEEE 1028)

**Fecha de auditoría:** 2026-06-24 17:25:39
**Repositorio auditado:** DemoAuditApp
**Estándar de referencia:** IEEE Std 1028-2008 (Standard for Software Reviews and Audits)
**Herramientas:** Python 3.12.13 + Microsoft.CodeAnalysis.NetAnalyzers 8.0.0
**Modo estricto:** Activado

---

## 1. Resumen Ejecutivo

Se ejecutó una auditoría estática sobre el repositorio `DemoAuditApp` aplicando
técnicas de revisión formal según el estándar **IEEE 1028**. La auditoría combina
el análisis automatizado mediante **.NET Analyzers** (Roslyn) y **reglas
personalizadas implementadas en Python** que cubren los seis dominios del
checklist: estándares de código, seguridad básica, mantenibilidad, documentación,
buenas prácticas C# y cumplimiento DevOps.

El objetivo del mecanismo es proveer **evidencia de control preventivo** que
frenar el merge cuando se detecten defectos críticos o altos, sin por ello
detener el flujo DevOps más allá de lo estrictamente necesario. El pipeline de
GitHub Actions (`.github/workflows/audit.yml`) ejecuta este script en cada
`push` y `pull_request`, subiendo el reporte como artefacto y comentándolo
automáticamente en el PR cuando aplica.

### Métricas generales

| Métrica | Valor |
|---|---|
| Total de hallazgos | 8 |
| Críticos | 1 |
| Altos | 3 |
| Medios | 3 |
| Bajos | 1 |
| Archivos C# analizados | 1 |

### Veredicto

❌ **NO APTO PARA MERGE** — Se detectaron hallazgos críticos/altos que deben corregirse antes de desplegar.

---

## 2. Hallazgos Detallados

### Hallazgos CRÍTICOs (1)

| ID | Categoría | Archivo | Línea | Descripción | Recomendación |
|---|---|---|---|---|---|
| SEC-001 | Seguridad básica | Program.cs | 10 | Uso de `Console.ReadLine()` combinado con `int.Parse()` sin validación. Una entrada no numérica provocará `FormatException` no controlada. | Reemplazar por `int.TryParse(Console.ReadLine(), out int edad)` y manejar el caso `false`. |

### Hallazgos ALTOs (3)

| ID | Categoría | Archivo | Línea | Descripción | Recomendación |
|---|---|---|---|---|---|
| ENV-001 | Cumplimiento DevOps | N/A | N/A | No se pudo ejecutar `dotnet build`. .NET SDK no disponible. | Instalar .NET SDK 8.0 y verificar PATH. |
| MAN-001 | Mantenibilidad | Program.cs | N/A | No se encontraron bloques `try/catch` en código que realiza conversiones de tipos o lectura de entrada del usuario. | Envolver operaciones propensas a excepciones en bloques `try/catch` con excepciones específicas. |
| DEV-002 | Cumplimiento DevOps | N/A | N/A | No se encontraron proyectos ni archivos de pruebas unitarias. | Crear proyecto `DemoAuditApp.Tests` con xUnit y al menos 3 pruebas. |

### Hallazgos MEDIOs (3)

| ID | Categoría | Archivo | Línea | Descripción | Recomendación |
|---|---|---|---|---|---|
| DOC-001 | Documentación | Program.cs | N/A | No se encontraron comentarios de documentación XML (`/// <summary>`). | Añadir comentarios XML a todas las clases y métodos públicos. |
| DEV-001 | Buenas prácticas DevOps | Program.cs | N/A | No se detecta mecanismo de logging en la aplicación. | Integrar `ILogger` (Microsoft.Extensions.Logging) o Serilog. |
| LOG-001 | Mantenibilidad | Program.cs | 12 | Lógica débil: la condición `edad > 18` excluye a usuarios de exactamente 18 años. Probablemente debería ser `edad >= 18`. | Revisar el requisito funcional y ajustar el operador a `>=`. |

### Hallazgos BAJOs (1)

| ID | Categoría | Archivo | Línea | Descripción | Recomendación |
|---|---|---|---|---|---|
| DEV-003 | Cumplimiento DevOps | DemoAuditApp.csproj | N/A | `TreatWarningsAsErrors` no está activado. | Activar `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>` en Release. |

---

## 3. Análisis de Riesgos

### Riesgos identificados

1. **Riesgo de seguridad (Crítico):** La aplicación acepta entradas del usuario sin
   validación, lo que puede provocar excepciones no controladas o comportamientos
   inesperados. En un entorno de producción esto representa una superficie de
   ataque explotable y una puerta a fallos en cascada.

2. **Riesgo de disponibilidad (Alto):** La ausencia de manejo de excepciones puede
   derivar en caídas inesperadas de la aplicación ante entradas inválidas,
   afectando la disponibilidad del servicio y la experiencia del usuario final.

3. **Riesgo de calidad (Alto):** La inexistencia de pruebas unitarias impide
   detectar regresiones en futuras versiones, comprometiendo la confiabilidad del
   pipeline DevOps y dificultando los despliegues continuos.

4. **Riesgo operacional (Medio):** Sin logging no es posible realizar análisis
   post-mortem de incidentes, dificultando la observabilidad del sistema y
   extendiendo los tiempos de resolución (MTTR).

5. **Riesgo de mantenibilidad (Medio):** La lógica débil detectada
   (`edad > 18` en lugar de `edad >= 18`) puede provocar comportamiento
   erróneo silencioso, generando soporte imprevisto y pérdida de confianza del
   negocio.

### Matriz de riesgo

| Riesgo | Probabilidad | Impacto | Nivel | Mitigación |
|---|---|---|---|---|
| Excepción por entrada inválida | Alta | Alto | Crítico | `int.TryParse` + validación |
| Crash en producción | Media | Alto | Alto | `try/catch` + logging |
| Regresiones por falta de tests | Alta | Medio | Alto | Implementar xUnit |
| Baja observabilidad | Alta | Medio | Medio | Integrar `ILogger`/Serilog |
| Lógica de negocio incorrecta | Media | Medio | Medio | Revisión funcional + tests |

---

## 4. Recomendaciones

### Acciones inmediatas (pre-merge)

1. Reemplazar `int.Parse(Console.ReadLine())` por `int.TryParse(...)` con
   validación del caso `false`.
2. Envolver la lógica principal en un bloque `try/catch` con manejo específico
   de `FormatException` y `OverflowException`.
3. Documentar la clase `Program` y método `Main` con comentarios XML.
4. Crear proyecto `DemoAuditApp.Tests` con xUnit y al menos 3 pruebas
   (casos: edad válida, edad límite, entrada no numérica).

### Mejoras de madurez (post-merge)

1. Integrar Serilog con sink a Application Insights o Seq.
2. Activar `TreatWarningsAsErrors` permanentemente en el `.csproj` (config
   Release).
3. Configurar Code Coverage mínimo (≥ 70%) y publicar el reporte en el PR.
4. Añadir análisis de seguridad con `dotnet list package --vulnerable` en el
   pipeline.
5. Activar branch protection rules que requieran el check `Auditoria Estatica`.

### Prevención sistémica

1. Establecer políticas de branch protection que requieran la verificación del
   workflow `Auditoria Estatica` antes de habilitar el merge.
2. Incluir el checklist IEEE 1028 (este documento) en las plantillas de PR.
3. Realizar revisiones de código periódicas siguiendo IEEE 1028 Sección 5
   (Formal Review) con un cuórum mínimo de dos revisores.
4. Auditar mensualmente la efectividad de las reglas (falsos positivos vs.
   defectos reales detectados) y ajustar la configuración de analyzers.

---

## 5. Conclusiones

La aplicación auditada presenta múltiples defectos intencionales que evidencian
la utilidad del mecanismo de auditoría estática propuesto. La integración de
reglas personalizadas en Python con los analyzers oficiales de .NET permite
cubrir tanto el cumplimiento de estándares de código como controles específicos
de seguridad, mantenibilidad y DevOps que no son detectados por herramientas
genéricas.

El pipeline configurado en `.github/workflows/audit.yml` frenará el merge
mientras existan hallazgos críticos o altos, cumpliendo con el requerimiento de
**control preventivo** sin frenar el flujo DevOps más allá de lo necesario. La
arquitectura híbrida facilita la extensión del checklist agregando nuevas reglas
en Python sin depender de la publicación de un analyzer externo.

El uso de IA generativa (documentado en `prompts-ia.md`) fue clave para refinar
el checklist inicial, generar las reglas SEC/MAN/DOC/DEV y estructurar el
reporte siguiendo la rúbrica de evaluación de la actividad.
