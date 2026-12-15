/* IVHS Unified Typography System — UTS-30 native C adapter.
 * The header exposes family preferences only; it does not install or embed fonts.
 * The host font API must perform availability checks and retain a script-safe fallback.
 */
#ifndef IVHS_TYPOGRAPHY_V1_H
#define IVHS_TYPOGRAPHY_V1_H

#ifdef __cplusplus
extern "C" {
#endif

#define IVHS_TYPOGRAPHY_VERSION "1.0.0"
#define IVHS_TYPOGRAPHY_FAMILY_COUNT 30

#if defined(_WIN32)
#define IVHS_FONT_PLATFORM_UI_FALLBACK "Segoe UI"
#define IVHS_FONT_PLATFORM_MONO_FALLBACK "Consolas"
#else
#define IVHS_FONT_PLATFORM_UI_FALLBACK "Noto Sans"
#define IVHS_FONT_PLATFORM_MONO_FALLBACK "Noto Sans Mono"
#endif

#define IVHS_FONT_UI "Inter"
#define IVHS_FONT_BODY "Source Sans 3"
#define IVHS_FONT_ENGINEERING "IBM Plex Sans"
#define IVHS_FONT_DISPLAY "Archivo Black"
#define IVHS_FONT_EDITORIAL "Literata"
#define IVHS_FONT_CONDENSED "Oswald"
#define IVHS_FONT_SLAB "Bitter"
#define IVHS_FONT_CODE "JetBrains Mono"
#define IVHS_FONT_DATA "IBM Plex Mono"
#define IVHS_FONT_HANDWRITTEN "Caveat"
#define IVHS_FONT_SIGNATURE "Marck Script"
#define IVHS_FONT_BRAND "Lobster"
#define IVHS_FONT_BRUSH "Comforter Brush"

typedef enum ivhs_typography_role {
    IVHS_TYPO_ROLE_UI = 0,
    IVHS_TYPO_ROLE_BODY,
    IVHS_TYPO_ROLE_ENGINEERING,
    IVHS_TYPO_ROLE_DISPLAY,
    IVHS_TYPO_ROLE_EDITORIAL,
    IVHS_TYPO_ROLE_CONDENSED,
    IVHS_TYPO_ROLE_SLAB,
    IVHS_TYPO_ROLE_CODE,
    IVHS_TYPO_ROLE_DATA,
    IVHS_TYPO_ROLE_HANDWRITTEN,
    IVHS_TYPO_ROLE_SIGNATURE,
    IVHS_TYPO_ROLE_BRAND,
    IVHS_TYPO_ROLE_BRUSH
} ivhs_typography_role;

static inline const char *ivhs_typography_family(ivhs_typography_role role)
{
    switch (role) {
    case IVHS_TYPO_ROLE_UI: return IVHS_FONT_UI;
    case IVHS_TYPO_ROLE_BODY: return IVHS_FONT_BODY;
    case IVHS_TYPO_ROLE_ENGINEERING: return IVHS_FONT_ENGINEERING;
    case IVHS_TYPO_ROLE_DISPLAY: return IVHS_FONT_DISPLAY;
    case IVHS_TYPO_ROLE_EDITORIAL: return IVHS_FONT_EDITORIAL;
    case IVHS_TYPO_ROLE_CONDENSED: return IVHS_FONT_CONDENSED;
    case IVHS_TYPO_ROLE_SLAB: return IVHS_FONT_SLAB;
    case IVHS_TYPO_ROLE_CODE: return IVHS_FONT_CODE;
    case IVHS_TYPO_ROLE_DATA: return IVHS_FONT_DATA;
    case IVHS_TYPO_ROLE_HANDWRITTEN: return IVHS_FONT_HANDWRITTEN;
    case IVHS_TYPO_ROLE_SIGNATURE: return IVHS_FONT_SIGNATURE;
    case IVHS_TYPO_ROLE_BRAND: return IVHS_FONT_BRAND;
    case IVHS_TYPO_ROLE_BRUSH: return IVHS_FONT_BRUSH;
    default: return IVHS_FONT_PLATFORM_UI_FALLBACK;
    }
}

#ifdef __cplusplus
}
#endif

#endif /* IVHS_TYPOGRAPHY_V1_H */
