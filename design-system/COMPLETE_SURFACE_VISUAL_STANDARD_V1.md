# Complete Surface Visual Standard v1

## Purpose
This standard makes every interactive surface feel like one coherent product family without flattening the identity or workflow of individual applications. It applies to the desktop shell, application windows, workspaces, panels, catalogues, settings, editors, command palettes, forms, tables, dialogs, notifications and empty/loading/error states.

## Visual identity
- Structural foundation: near-black (#080808–#222222).
- Information: white (#FFFFFF) and quiet grey (#A6A6A6 / #E5E5E5).
- One action accent: yellow (#FFD400, hover #FFE45C).
- Do not give every application a different accent. Product personality comes from typography, information hierarchy, iconography, layout and domain-specific content.
- Avoid large yellow fills, glowing outlines on every surface, excessive glass blur, ornamental gradients and gratuitous animation.
- Keep user media, creative canvases, game art, waveform colors and imported content intact; shared shell chrome remains monochrome with yellow interaction states.

## Surface coverage contract
Every application must provide and visually validate all applicable surfaces:

| Surface | Required treatment |
|---|---|
| Home / overview | Clear primary task, restrained summary, visible recent or active work |
| Navigation / toolbar | Stable hierarchy, selected state and predictable commands |
| Catalogue / browser | Search, filters, sort, empty state, selected item and item actions |
| Workspace / editor | Task content has priority; chrome stays quiet and compact |
| Application window | Consistent titlebar, icon/name, close/minimize behavior, resize and focus |
| Panels / drawers | Contextual content, clear heading and independent scrolling when needed |
| Settings | Grouped sections; immediate vs saved state clearly indicated |
| Forms | Labels, helper text, validation, disabled, success and error states |
| Tables / file lists | Readable column hierarchy, selection, sorting, empty and overflow states |
| Dialogs / command palette | Focus management, Escape handling, keyboard operation and clear dismissal |
| Notifications / status | Explicit text plus icon or marker; never colour alone |
| Loading / empty / failure | Useful next step; no blank dead ends or fake progress |

## Layout and interaction
- Use a 4 px spacing base: 4, 8, 12, 16, 24 and 32 px.
- Window radius: 18–22 px; panel/card radius: 14–16 px; control radius: 8–10 px.
- Normal interactive targets should be at least 44 × 44 px where the host platform allows.
- Use one strong primary action per view. Secondary actions remain quiet.
- Keep panel hierarchy explicit: page → workspace → panel → control.
- At narrow widths, collapse columns and navigation before shrinking text or controls.
- Support 320 px through 4K layouts; avoid fixed-width assumptions and horizontal overflow.
- Keep focus visible, tab order logical, dialogs keyboard-safe and labels programmatically associated.

## Motion and performance
- Direct feedback: 100–140 ms.
- Panel transition: 160–200 ms.
- Context change: 200–260 ms.
- Use motion to confirm cause and effect, not to decorate idle screens.
- Respect reduced-motion preferences and provide immediate state change.
- Do not require blur, animation, video or a live network request for the interface to remain readable.
- Eco / low-power profiles can suppress nonessential effects.

## Native and web adapters
- Web surfaces load complete-surface-v1.css after product styles.
- Qt Widgets surfaces load complete-surface-v1.qss after product QSS.
- Native Win32, Tk and other toolkits map the same semantic tokens to native controls; do not imitate browser-only effects when the host cannot render them.
- The stylesheet is a foundation, not permission to replace application-specific layouts or change application behavior.

## Definition of done
A visual pass is complete only when every applicable surface has been opened and checked at normal, compact and narrow sizes; keyboard focus and dialogs work; text remains legible; the product workflow is intact; and there are no unstyled settings, utility windows, catalogues, confirmation dialogs or secondary panels hiding outside the main screen.

Do not mark an application fully redesigned based on its home screen or a static screenshot alone.
