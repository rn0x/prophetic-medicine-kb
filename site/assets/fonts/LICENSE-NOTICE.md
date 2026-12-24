# Fonts — license notice

The font families bundled in this folder are self-hosted WOFF2 copies used only for the
typographic presentation of the showcase site and its generated graphics. All are licensed
under the **SIL Open Font License, Version 1.1** and are not part of the dataset.

| File | Family | Copyright | License |
|---|---|---|---|
| `amiri-400.woff2`, `amiri-700.woff2` | Amiri (Regular / Bold) | © 2010–2025 Khaled Hosny, Amiri Project Authors | SIL OFL 1.1 — https://openfontlicense.org |
| `plex-arabic-400.woff2`, `plex-arabic-600.woff2` | IBM Plex Sans Arabic (Regular / SemiBold) | © 2017 IBM Corp. | SIL OFL 1.1 — https://openfontlicense.org |
| `pmkb-honorifics.woff2` | Noto Naskh Arabic (subset: U+FD40–FD45, U+FDFF only) | © 2014–2025 The Noto Project Authors | SIL OFL 1.1 — https://openfontlicense.org |

Notes:
- The original Fontsource "arabic" subsets of Amiri and IBM Plex Sans Arabic omitted the ASCII
  parentheses (U+0028 / U+0029), which broke bidi mirroring of `(...)` in right-to-left text.
  The four files above were rebuilt as project subsets from the upstream regular/bold TTFs
  (Google Fonts repository: `ofl/amiri`, `ofl/ibmplexsansarabic`), covering Arabic, basic Latin
  and punctuation (both parentheses, brackets, guillemets) and Arabic presentation forms.
- `pmkb-honorifics.woff2` is a tiny subset of Noto Naskh Arabic containing only the Arabic
  ligature honorifics (U+FD40–U+FD45, U+FDFF) that Amiri does not include; it is applied only
  to those code points through a CSS `unicode-range` rule.
- Subsetting/modification of OFL fonts is permitted; the fonts remain under SIL OFL 1.1 and
  are not sold on their own.

Sources:
- https://github.com/aliftype/amiri
- https://github.com/IBM/plex
- https://github.com/notofonts/arabic
- https://github.com/google/fonts/tree/main/ofl/amiri
- https://github.com/google/fonts/tree/main/ofl/ibmplexsansarabic
- https://github.com/google/fonts/tree/main/ofl/notonaskharabic
