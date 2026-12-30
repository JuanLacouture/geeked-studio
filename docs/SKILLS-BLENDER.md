# Skills de Blender y herramientas investigadas

Revisado el 30 de diciembre de 2026. El estudio **no necesita ninguna**: trae su propio motor.
Sirven para ir más lejos. Revisa siempre el contenido de una skill antes de instalarla.

| Proyecto | Qué aporta | Notas |
|---|---|---|
| [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | 28 skills y 45 herramientas sin interfaz: modelado, rigs, luz, render | MIT, unas 8 500 estrellas, compatible con Blender 5.3. **La más completa** |
| [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) | Controlar un Blender abierto desde Claude | GPL-3.0, unas 42 700 estrellas |
| [kevinbadi/blender-skills](https://github.com/kevinbadi/blender-skills) | Producto y cámara | Necesita MCP; sin licencia declarada |

```text
/plugin marketplace add EL4CTEO/blender-skills
/plugin install blender-agent-skills@blender-agent-skills
```

En ClawHub, `vignesh8164/blender-animation` aparece marcada como sospechosa: evítala.

## Oídos para Claude

Existen varios proyectos con esa idea, por ejemplo
[claude-listen-audio](https://github.com/digituvacom/claude-listen-audio),
[audio-understand](https://github.com/siha1317-netizen/audio-understand) y
[claude-ears](https://github.com/Fahad-Sajeem/claude-ears). Los encontramos pero no los
auditamos. Este estudio incluye una versión propia y pequeña: la skill `oidos`.

## Por qué un motor propio

- **Un comando, sin ventanas**: se puede dejar trabajando.
- **Repetible**: el mismo storyboard da siempre el mismo video.
- **Rápido**: solo vuelve a renderizar los planos que cambian.
- **Editable por Claude**: un archivo de texto dirige todo el video.
