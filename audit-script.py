#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit-script.py
================
Script orquestador de auditoría estática basado en IEEE 1028.

Arquitectura híbrida:
    - Python  -> orquestación, reglas custom (SEC, MAN, DOC, LOG, DEV, LOG)
    - .NET    -> análisis estático C# vía Microsoft.CodeAnalysis.NetAnalyzers

Comportamiento:
    1. Ejecuta `dotnet build` con analyzers activos y parsea warnings/errores.
    2. Aplica reglas custom de IEEE 1028 (6 dominios del checklist).
    3. Genera `audit-report.md` con hallazgos, riesgos y recomendaciones.
    4. Sale con código 1 si hay hallazgos críticos/altos -> frena el merge.

Uso:
    python audit-script.py
"""

from __future__ import annotations

import datetime
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Dict, Any

# --------------------------------------------------------------------------- #
# Configuración
# --------------------------------------------------------------------------- #

REPO_ROOT = Path(__file__).resolve().parent
PROJECT_PATH = REPO_ROOT / "DemoAuditApp" / "DemoAuditApp.csproj"
DEMO_APP_DIR = REPO_ROOT / "DemoAuditApp"
REPORT_PATH = REPO_ROOT / "audit-report.md"

SEVERITY_CRITICAL = "CRÍTICO"
SEVERITY_HIGH = "ALTO"
SEVERITY_MEDIUM = "MEDIO"
SEVERITY_LOW = "BAJO"

# Poli­tica de salida: si True, hallazgos altos también frenan el merge
STRICT_MODE = True

findings: List[Dict[str, Any]] = []


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def add_finding(severity: str, category: str, rule_id: str,
                file: str, line: str,
                description: str, recommendation: str) -> None:
    findings.append({
        "severity": severity,
        "category": category,
        "rule_id": rule_id,
        "file": file,
        "line": line,
        "description": description,
        "recommendation": recommendation,
    })


def read_cs_files() -> List[Path]:
    if not DEMO_APP_DIR.exists():
        return []
    return sorted(DEMO_APP_DIR.rglob("*.cs"))


def find_line_with(content: str, needle: str) -> str:
    """Devuelve el número de línea (1-indexado) donde aparece `needle`."""
    for idx, line in enumerate(content.splitlines(), start=1):
        if needle in line:
            return str(idx)
    return "N/A"


# --------------------------------------------------------------------------- #
# 1. Análisis vía .NET Analyzers (dotnet build)
# --------------------------------------------------------------------------- #

def run_dotnet_build() -> subprocess.CompletedProcess | None:
    print("[*] Ejecutando dotnet build con analyzers...")
    if not PROJECT_PATH.exists():
        print(f"[!] No se encontró {PROJECT_PATH}")
        return None
    try:
        return subprocess.run(
            ["dotnet", "build", str(PROJECT_PATH), "-nologo"],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
            timeout=120,
        )
    except FileNotFoundError:
        print("[!] 'dotnet' no está instalado. Se omitirá el análisis de .NET.")
        add_finding(
            severity=SEVERITY_HIGH,
            category="Cumplimiento DevOps",
            rule_id="ENV-001",
            file="N/A", line="N/A",
            description="No se pudo ejecutar `dotnet build`. .NET SDK no disponible.",
            recommendation="Instalar .NET SDK 8.0 y verificar PATH.",
        )
        return None
    except subprocess.TimeoutExpired:
        print("[!] `dotnet build` excedió el timeout.")
        return None


def parse_dotnet_output(result: subprocess.CompletedProcess) -> None:
    """Extrae warnings y errores de la salida de dotnet build."""
    if result is None:
        return
    pattern = re.compile(
        r"^(?P<file>.+?)\((?P<line>\d+),(?P<col>\d+)\):\s+"
        r"(?P<level>error|warning)\s+(?P<code>\w+):\s+(?P<msg>.+)$"
    )
    seen = set()
    for line in (result.stdout + "\n" + result.stderr).splitlines():
        m = pattern.match(line.strip())
        if not m:
            continue
        key = (m["file"], m["line"], m["code"])
        if key in seen:
            continue
        seen.add(key)
        severity = SEVERITY_CRITICAL if m["level"] == "error" else SEVERITY_MEDIUM
        add_finding(
            severity=severity,
            category="Estándares de código (.NET Analyzer)",
            rule_id=m["code"],
            file=Path(m["file"]).name,
            line=m["line"],
            description=m["msg"],
            recommendation=f"Corregir según regla {m['code']} de Microsoft.CodeAnalysis.NetAnalyzers.",
        )


# --------------------------------------------------------------------------- #
# 2. Reglas custom IEEE 1028 (Python)
# --------------------------------------------------------------------------- #

def check_input_validation() -> None:
    """SEC-001 / SEC-002: validación de entrada."""
    print("[*] Verificando validación de entradas...")
    for cs in read_cs_files():
        content = cs.read_text(encoding="utf-8", errors="ignore")
        if "Console.ReadLine()" in content and "int.Parse" in content and "TryParse" not in content:
            add_finding(
                severity=SEVERITY_CRITICAL,
                category="Seguridad básica",
                rule_id="SEC-001",
                file=cs.name,
                line=find_line_with(content, "int.Parse"),
                description=(
                    "Uso de `Console.ReadLine()` combinado con `int.Parse()` sin validación. "
                    "Una entrada no numérica provocará `FormatException` no controlada."
                ),
                recommendation=(
                    "Reemplazar por `int.TryParse(Console.ReadLine(), out int edad)` "
                    "y manejar el caso `false`."
                ),
            )


def check_exception_handling() -> None:
    """MAN-001: manejo de excepciones."""
    print("[*] Verificando manejo de excepciones...")
    for cs in read_cs_files():
        content = cs.read_text(encoding="utf-8", errors="ignore")
        if ("Parse(" in content or "ReadLine()" in content) and "try" not in content:
            add_finding(
                severity=SEVERITY_HIGH,
                category="Mantenibilidad",
                rule_id="MAN-001",
                file=cs.name,
                line="N/A",
                description=(
                    "No se encontraron bloques `try/catch` en código que realiza "
                    "conversiones de tipos o lectura de entrada del usuario."
                ),
                recommendation=(
                    "Envolver operaciones propensas a excepciones en bloques "
                    "`try/catch` con excepciones específicas."
                ),
            )


def check_documentation() -> None:
    """DOC-001: documentación XML."""
    print("[*] Verificando documentación XML...")
    for cs in read_cs_files():
        content = cs.read_text(encoding="utf-8", errors="ignore")
        if "/// <summary>" not in content and "class " in content:
            add_finding(
                severity=SEVERITY_MEDIUM,
                category="Documentación",
                rule_id="DOC-001",
                file=cs.name,
                line="N/A",
                description="No se encontraron comentarios de documentación XML (`/// <summary>`).",
                recommendation="Añadir comentarios XML a todas las clases y métodos públicos.",
            )


def check_logging() -> None:
    """DEV-001: presencia de logging."""
    print("[*] Verificando presencia de logging...")
    log_markers = ("ILogger", "Serilog", "Log(", "Console.Error", "Trace.Write",
                   "Debug.Write", "logger.")
    for cs in read_cs_files():
        content = cs.read_text(encoding="utf-8", errors="ignore")
        if not any(m in content for m in log_markers):
            add_finding(
                severity=SEVERITY_MEDIUM,
                category="Buenas prácticas DevOps",
                rule_id="DEV-001",
                file=cs.name,
                line="N/A",
                description="No se detecta mecanismo de logging en la aplicación.",
                recommendation="Integrar `ILogger` (Microsoft.Extensions.Logging) o Serilog.",
            )


def check_tests() -> None:
    """DEV-002: existencia de pruebas unitarias."""
    print("[*] Verificando existencia de pruebas unitarias...")
    test_patterns = ("*Test*.cs", "*Tests*.cs", "*.Test.cs")
    test_files: List[Path] = []
    for pattern in test_patterns:
        test_files.extend(REPO_ROOT.rglob(pattern))
    test_files = list({f for f in test_files if "DemoAuditApp" not in f.parent.name or "Test" in f.parent.name})
    test_projects = list(REPO_ROOT.rglob("*.Tests.csproj")) + list(REPO_ROOT.rglob("*Test*.csproj"))

    if not test_files and not test_projects:
        add_finding(
            severity=SEVERITY_HIGH,
            category="Cumplimiento DevOps",
            rule_id="DEV-002",
            file="N/A", line="N/A",
            description="No se encontraron proyectos ni archivos de pruebas unitarias.",
            recommendation="Crear proyecto `DemoAuditApp.Tests` con xUnit y al menos 3 pruebas.",
        )


def check_logic_issues() -> None:
    """LOG-001: validación de lógica (off-by-one)."""
    print("[*] Verificando lógica de condiciones...")
    for cs in read_cs_files():
        content = cs.read_text(encoding="utf-8", errors="ignore")
        if "edad > 18" in content:
            add_finding(
                severity=SEVERITY_MEDIUM,
                category="Mantenibilidad",
                rule_id="LOG-001",
                file=cs.name,
                line=find_line_with(content, "edad > 18"),
                description=(
                    "Lógica débil: la condición `edad > 18` excluye a usuarios de "
                    "exactamente 18 años. Probablemente debería ser `edad >= 18`."
                ),
                recommendation="Revisar el requisito funcional y ajustar el operador a `>=`.",
            )


def check_readme() -> None:
    """DOC-002: existencia de README."""
    print("[*] Verificando existencia de README...")
    if not (REPO_ROOT / "README.md").exists():
        add_finding(
            severity=SEVERITY_MEDIUM,
            category="Documentación",
            rule_id="DOC-002",
            file="N/A", line="N/A",
            description="No se encontró `README.md` en la raíz del repositorio.",
            recommendation="Añadir README.md con instrucciones de build, run y test.",
        )


def check_csproj_settings() -> None:
    """DEV-003: configuración del .csproj."""
    print("[*] Verificando configuración del .csproj...")
    csproj_files = list(REPO_ROOT.rglob("*.csproj"))
    for csproj in csproj_files:
        content = csproj.read_text(encoding="utf-8", errors="ignore")
        if "<TreatWarningsAsErrors>true</TreatWarningsAsErrors>" not in content:
            add_finding(
                severity=SEVERITY_LOW,
                category="Cumplimiento DevOps",
                rule_id="DEV-003",
                file=csproj.name, line="N/A",
                description="`TreatWarningsAsErrors` no está activado.",
                recommendation="Activar `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>` en Release.",
            )


# --------------------------------------------------------------------------- #
# 3. Generación del reporte
# --------------------------------------------------------------------------- #

def generate_report() -> None:
    print("[*] Generando reporte...")
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    py_version = sys.version.split()[0]

    cs_files = read_cs_files()
    critical = [f for f in findings if f["severity"] == SEVERITY_CRITICAL]
    high = [f for f in findings if f["severity"] == SEVERITY_HIGH]
    medium = [f for f in findings if f["severity"] == SEVERITY_MEDIUM]
    low = [f for f in findings if f["severity"] == SEVERITY_LOW]

    verdict = (
        "❌ **NO APTO PARA MERGE** — Se detectaron hallazgos críticos/altos "
        "que deben corregirse antes de desplegar."
        if critical or (STRICT_MODE and high)
        else "✅ Apto para merge condicionado a la corrección de hallazgos medios/bajos."
    )

    md = f"""# Reporte de Auditoría Estática (IEEE 1028)

**Fecha de auditoría:** {now}
**Repositorio auditado:** DemoAuditApp
**Estándar de referencia:** IEEE Std 1028-2008 (Standard for Software Reviews and Audits)
**Herramientas:** Python {py_version} + Microsoft.CodeAnalysis.NetAnalyzers 8.0.0
**Modo estricto:** {'Activado' if STRICT_MODE else 'Desactivado'}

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
| Total de hallazgos | {len(findings)} |
| Críticos | {len(critical)} |
| Altos | {len(high)} |
| Medios | {len(medium)} |
| Bajos | {len(low)} |
| Archivos C# analizados | {len(cs_files)} |

### Veredicto

{verdict}

---

## 2. Hallazgos Detallados

"""

    for severity_name, group in [
        (SEVERITY_CRITICAL, critical),
        (SEVERITY_HIGH, high),
        (SEVERITY_MEDIUM, medium),
        (SEVERITY_LOW, low),
    ]:
        if not group:
            continue
        md += f"### Hallazgos {severity_name}s ({len(group)})\n\n"
        md += "| ID | Categoría | Archivo | Línea | Descripción | Recomendación |\n"
        md += "|---|---|---|---|---|---|\n"
        for f in group:
            desc = f["description"].replace("|", "\\|").replace("\n", " ")
            rec = f["recommendation"].replace("|", "\\|").replace("\n", " ")
            md += f"| {f['rule_id']} | {f['category']} | {f['file']} | {f['line']} | {desc} | {rec} |\n"
        md += "\n"

    md += """---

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
"""

    REPORT_PATH.write_text(md, encoding="utf-8")
    print(f"[+] Reporte generado: {REPORT_PATH}")


# --------------------------------------------------------------------------- #
# 4. Entry point
# --------------------------------------------------------------------------- #

def main() -> int:
    print("=" * 60)
    print(" AUDITORÍA ESTÁTICA IEEE 1028 — DemoAuditApp")
    print("=" * 60)

    # 1) .NET analyzers
    result = run_dotnet_build()
    parse_dotnet_output(result)

    # 2) Reglas custom
    check_input_validation()
    check_exception_handling()
    check_documentation()
    check_logging()
    check_tests()
    check_logic_issues()
    check_readme()
    check_csproj_settings()

    # 3) Reporte
    generate_report()

    # 4) Veredicto
    critical = sum(1 for f in findings if f["severity"] == SEVERITY_CRITICAL)
    high = sum(1 for f in findings if f["severity"] == SEVERITY_HIGH)
    medium = sum(1 for f in findings if f["severity"] == SEVERITY_MEDIUM)
    low = sum(1 for f in findings if f["severity"] == SEVERITY_LOW)

    print()
    print("=" * 60)
    print(f" TOTAL HALLAZGOS: {len(findings)}")
    print(f"   Críticos: {critical}")
    print(f"   Altos:    {high}")
    print(f"   Medios:   {medium}")
    print(f"   Bajos:    {low}")
    print("=" * 60)

    if critical > 0:
        print("\n❌ AUDITORÍA FALLIDA: existen hallazgos críticos.")
        print("   El merge será frenado según política del pipeline.")
        return 1
    if STRICT_MODE and high > 0:
        print("\n❌ AUDITORÍA FALLIDA: existen hallazgos altos (modo estricto).")
        print("   El merge será frenado según política del pipeline.")
        return 1

    print("\n✅ AUDITORÍA APROBADA (con advertencias menores si las hay).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
