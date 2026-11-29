"""V8.3-only authentic colour additions backed by LEGO element catalogue photos.

The LDraw RGB swatches define display appearance. Each positive entry below
identifies a manufacturer element photo, independently reviewed for the right
mould and colour family. No current stock is implied. See the V8.3 report.
"""

from app.conversion.colors import COLORS_BY_KEY, LEGO_COLOR_CATALOGUE, LegoColor
from app.conversion.part_catalogue import LegoPart

SUPPLEMENT = (
    LegoColor("dark_tan", "ldraw:28", "Dark Tan", (137, 125, 98), 28, 69),
    LegoColor("light_nougat", "ldraw:78", "Light Nougat", (255, 201, 149), 78, 90),
    LegoColor("medium_nougat", "ldraw:84", "Medium Nougat", (170, 125, 85), 84, 150),
    LegoColor("nougat", "ldraw:92", "Nougat", (187, 128, 90), 92, 28),
    LegoColor("sand_red", "ldraw:335", "Sand Red", (136, 96, 94), 335, 58),
    LegoColor("dark_orange", "ldraw:484", "Dark Orange", (145, 80, 28), 484, 68),
)
# Columns are in SUPPLEMENT order. Zero means no reviewed evidence for that pair.
ELEMENTS = {
    "3001": (4497066, 0, 6135191, 0, 4166636, 6212082),
    "3002": (0, 0, 0, 0, 0, 6536259),
    "3003": (4497068, 6297283, 6058085, 0, 4166634, 6212081),
    "3004": (4521914, 6369189, 4569382, 6330371, 4164238, 4579659),
    "3005": (6001824, 6369191, 6057986, 6330369, 0, 6254484),
    "3010": (6001822, 6378419, 6047565, 6530044, 0, 6223040),
    "3020": (4267874, 6560053, 6093494, 6074312, 0, 4535928),
    "3021": (6015192, 6357789, 6334099, 0, 0, 6359717),
    "3022": (6047415, 0, 6056383, 0, 0, 4615606),
    "3023": (4528604, 6369188, 6218360, 6330401, 4188133, 4570877),
    "3024": (4549436, 6357797, 6215606, 6330584, 0, 6186012),
    "3622": (0, 6357794, 6192922, 0, 0, 6263221),
    "3623": (6132768, 6501239, 6590759, 0, 0, 6186007),
    "3710": (4626904, 6440965, 6167700, 6550606, 0, 6074892),
    "4286": (6015454, 0, 6403913, 0, 4143692, 6610300),
    "11477": (6101254, 0, 6167646, 0, 0, 0),
    "15068": (0, 6480363, 6312473, 0, 0, 0),
    "3040b": (0, 0, 6058135, 0, 0, 0),
}
PALETTE_VERSION = "offline-v83-lego-element-photos-20261124"
PALETTE = (*LEGO_COLOR_CATALOGUE, *SUPPLEMENT)
REFINEMENT_COLORS_BY_KEY = {**COLORS_BY_KEY, **{color.key: color for color in SUPPLEMENT}}
ELEMENT_BY_PAIR = {
    (part_id, color.color_id): element
    for part_id, elements in ELEMENTS.items()
    for color, element in zip(SUPPLEMENT, elements, strict=True)
    if element
}


def verified(part: LegoPart, color: LegoColor) -> bool:
    return (
        part.supports_color_id(color.color_id) or (part.part_id, color.color_id) in ELEMENT_BY_PAIR
    )
