---
name: github-issues-kanban
description: >-
  Mandatory repository workflow skill for managing proposals, technical
  discussions, planning, and team coordination through GitHub Issues as Kanban
  cards. Use this skill whenever proposing features, schema/ELT/DW changes,
  Metabase dashboards, architecture decisions, bug fixes, or any task to be
  discussed and tracked by the 4-person team.
---

# Flujo de Trabajo Obligatorio — GitHub Issues como Tarjetas Kanban

En este repositorio (`extefano/tpi-bootcamp-devlight-5.0`), **todas las propuestas, discusiones técnicas, decisiones de diseño y tareas del equipo** se canalizan a través de **GitHub Issues**, funcionando cada Issue como una **tarjeta del tablero Kanban** del proyecto (`https://github.com/extefano/tpi-bootcamp-devlight-5.0/projects`).

## Cuándo aplicar esta skill (obligatorio)

Activá y seguí este procedimiento siempre que:
- Se proponga un cambio de arquitectura, modelo `dw`, transformación ELT/SQL, dashboard de Metabase o modificación de scripts.
- Exista una decisión técnica o de negocio que deba discutirse entre los integrantes del equipo.
- El usuario pida crear una tarea, registrar una idea, planificar un entregable o documentar un acuerdo del equipo.

## Procedimiento paso a paso

### 1. Revisar si ya existe una Issue relacionada
Antes de abrir una tarjeta nueva, consultá las Issues existentes para evitar duplicados:

```bash
gh issue list --state all --limit 30
```

Si ya existe una Issue sobre el mismo tema, **sumá la discusión o actualización como comentario** en lugar de crear otra:

```bash
gh issue comment <numero> --body "<aporte o decisión>"
```

### 2. Crear la Issue con formato de tarjeta Kanban
Si el tema es nuevo, creá una Issue clara, acotada y accionable con `gh issue create`:

```bash
gh issue create \
  --title "[Propuesta] <Título corto e imperativo>" \
  --label "enhancement" \
  --body "<cuerpo siguiendo la plantilla>"
```

#### Plantilla estándar de Issue
Usá siempre esta estructura para que la tarjeta se pueda discutir y validar rápido en el Kanban:

```markdown
## Contexto / Problema
Qué necesidad o problema resuelve esta tarjeta.

## Propuesta
Qué cambio concreto se propone (tablas, scripts SQL, vistas, dashboards, etc.).

## Puntos a discutir en comentarios
- Pregunta o decisión abierta 1
- Pregunta o decisión abierta 2

## Criterios de aceptación (Checklist)
- [ ] Criterio verificable 1
- [ ] Criterio verificable 2
```

### 3. Etiquetas sugeridas
- `enhancement`: nuevas propuestas, tablas `dw`, vistas o mejoras.
- `question`: dudas abiertas o definiciones de negocio/KPIs a consensuar.
- `documentation`: guías, arquitectura y documentación del equipo.
- `bug`: errores en SQL, carga de datos, permisos o gráficos.

### 4. Discusión y acuerdos en comentarios
- Todo intercambio técnico relevante (ventajas, trade-offs, cambios de alcance, asignación de responsables) se registra en los **comentarios de la Issue**.
- Cuando el equipo llega a un acuerdo, cerrar el debate con un comentario breve que resuma la **decisión final** antes de pasar la tarjeta a *En progreso*.

### 5. Integración con Kanban, ramas y Pull Requests
1. **Vincular al Project Kanban:** agregar la Issue al tablero Kanban del repositorio (en GitHub → barra lateral de la Issue → **Projects**, o con `gh project item-add` si el token tiene scope `project`).
2. **Ciclo de vida de la tarjeta:** `Backlog / Por hacer` → `En discusión` → `En progreso` → `En revisión (PR)` → `Hecho`.
3. **Ramas y PRs:** crear ramas referenciando el número de Issue (ej. `feat/issue-12-dim-geografia`) e incluir `Closes #<numero>` (o `Refs #<numero>`) en la descripción del Pull Request para mover automáticamente la tarjeta al cerrarse.

## Verificación

Al crear o actualizar una Issue:
1. Confirmá que `gh issue create` o `gh issue comment` devolvió la URL de la Issue sin errores.
2. Compartí el enlace directo y número de Issue (`#<numero>`) al usuario, indicando si hace falta asociarla manualmente al tablero Kanban desde la interfaz de GitHub.
