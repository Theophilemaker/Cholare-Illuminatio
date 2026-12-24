"""The ten themes that come with CIMS. The table `themes` keeps them, and a leader can switch them on and off or add others.

Thirteen colours make a theme. `primary` is the dark colour of the sidebar, the header and the footer: white text and the accent stand on it.
`accent` is the bright colour of the main buttons: the primary colour is the text on it. `secondary` is the colour of links and active things.
"""
KEYS = ("primary", "secondary", "accent", "background", "surface", "card", "border", "text", "muted", "success", "warning", "danger", "information")
CATEGORIES = ("classic", "professional", "warm", "nature", "minimal")
GOOD, WARN, BAD, INFO = "#17713F", "#8A5A00", "#B3261E", "#1D5FA8"  # on light cards
D = ("#7FDBA6", "#F3C766", "#FF9C93", "#93C5FD")  # on dark cards


def t(primary, secondary, accent, background, surface, card, border, text, muted, success=GOOD, warning=WARN, danger=BAD, information=INFO) -> dict:
    return dict(zip(KEYS, (primary, secondary, accent, background, surface, card, border, text, muted, success, warning, danger, information)))


# code, name, description, category, light, dark
THEMES = [
    ("navy-gold", "Premium Navy & Gold", "The official colours of Chorale Illuminatio.", "classic",
     t("#071C46", "#1D3FBF", "#F5B51B", "#F7F8FC", "#EEF2FB", "#FFFFFF", "#DFE4EF", "#0B1B3F", "#52607F"),
     t("#071C46", "#A9C0FF", "#F5B51B", "#081226", "#152750", "#0F1E3D", "#26375F", "#E8EDF9", "#A9B5D1", *D)),
    ("midnight-executive", "Midnight Executive", "Dark navy and slate with a quiet gold.", "professional",
     t("#0F172A", "#334E8C", "#D9B45B", "#F1F4F9", "#E4E9F2", "#FFFFFF", "#D3DAE6", "#111A2E", "#4E5B73"),
     t("#0B1120", "#9DB4E8", "#D9B45B", "#060A14", "#1A2437", "#101828", "#2B3850", "#E6EAF2", "#A3AEC2", *D)),
    ("corporate-blue", "Corporate Blue", "Clear blue, white and grey for office work.", "professional",
     t("#0B3A75", "#1557B0", "#7CC4FF", "#F5F7FA", "#E6EEF8", "#FFFFFF", "#D6DEE8", "#14243A", "#4F5D70"),
     t("#0A2F60", "#8CC0FF", "#7CC4FF", "#0A1320", "#17293F", "#101E30", "#29405C", "#E6EEF7", "#A5B5C8", *D)),
    ("elegant-ivory", "Elegant Ivory", "Warm ivory paper with champagne gold.", "warm",
     t("#3A2A16", "#7A3E00", "#E3C078", "#FBF5E8", "#F4E9D2", "#FFFCF5", "#E4D5B7", "#33261A", "#6B5738", "#2F6630", "#7D5200", "#9C2A18", "#2B5C86"),
     t("#2B1F11", "#EBC98B", "#E3C078", "#17110A", "#33271A", "#221A11", "#4A3A27", "#F5EBDA", "#C6B498", *D)),
    ("emerald-professional", "Emerald Professional", "Deep emerald and clean white.", "nature",
     t("#064E3B", "#0B6B50", "#F2C94C", "#F4F9F7", "#E1F1EA", "#FFFFFF", "#CFE2DA", "#0E2A22", "#48635A"),
     t("#053D2F", "#7FE0BC", "#F2C94C", "#06140F", "#123328", "#0B231B", "#1F4A3B", "#E3F3EC", "#9FBFB2", *D)),
    ("royal-purple", "Royal Purple", "Purple and violet for feast days.", "classic",
     t("#3B1A6E", "#6A2FC4", "#E3B6FF", "#F9F6FD", "#EEE6FA", "#FFFFFF", "#DFD3EF", "#23123F", "#5F5277"),
     t("#2E1457", "#CDB0FF", "#E3B6FF", "#110A1D", "#2A1C44", "#1C1230", "#41305F", "#EFE8FA", "#B9AACF", *D)),
    ("minimal-slate", "Minimal Slate", "Slate, silver and white. Nothing distracts.", "minimal",
     t("#334155", "#3B5470", "#E2E8F0", "#F8FAFC", "#EDF1F5", "#FFFFFF", "#DAE0E8", "#1E293B", "#52606F"),
     t("#1E293B", "#B6C6DA", "#E2E8F0", "#0D131C", "#212C3B", "#161F2C", "#344255", "#E8EDF3", "#A6B2C1", *D)),
    ("ocean-breeze", "Ocean Breeze", "Deep teal and fresh cyan.", "nature",
     t("#0B4650", "#0B6777", "#67E3F0", "#F2FAFB", "#DDF1F4", "#FFFFFF", "#C9E0E4", "#0C2A30", "#456067"),
     t("#083840", "#7ADCEA", "#67E3F0", "#051316", "#10323A", "#0A2329", "#1F4A53", "#E0F3F6", "#9CBDC4", *D)),
    ("rose-elegance", "Rose Elegance", "Burgundy with soft rose.", "warm",
     t("#5E1430", "#A01F52", "#F9B4C6", "#FDF6F8", "#F9E6EC", "#FFFFFF", "#EED3DB", "#34101E", "#75535F"),
     t("#4A0F26", "#FFADC4", "#F9B4C6", "#1A0A10", "#3A1A27", "#27111A", "#57303F", "#FAE8EE", "#CFA9B6", *D)),
    ("graphite-modern", "Graphite Modern", "Charcoal with a bright orange.", "minimal",
     t("#26292E", "#A34400", "#FF9F45", "#F6F6F7", "#EAEBED", "#FFFFFF", "#D9DBDF", "#1D2024", "#575C64"),
     t("#1B1D21", "#FFB677", "#FF9F45", "#0F1012", "#2A2D32", "#1A1C1F", "#3B3F46", "#ECEDEF", "#AEB3BB", *D)),
]


def light(c: str) -> float:
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contrast(a: str, b: str) -> float:
    x, y = sorted((light(a), light(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def weak(c: dict) -> str:
    """The first pair of colours that is hard to read (WCAG AA, 4.5 to 1), or an empty text."""
    pairs = [(k, on) for on in ("background", "surface", "card") for k in ("text", "muted", "secondary", "success", "warning", "danger", "information")]
    for a, b in pairs + [("accent", "primary")]:
        if contrast(c[a], c[b]) < 4.5:
            return f"{a} on {b}"
    return "" if contrast("#FFFFFF", c["primary"]) >= 7 else "white on primary"
