"""The periodic table: names, masses, categories, grid positions, electron shells."""

_RAW = """H Hydrogen 1.008|He Helium 4.0026|Li Lithium 6.94|Be Beryllium 9.0122|B Boron 10.81|C Carbon 12.011
N Nitrogen 14.007|O Oxygen 15.999|F Fluorine 18.998|Ne Neon 20.180|Na Sodium 22.990|Mg Magnesium 24.305
Al Aluminium 26.982|Si Silicon 28.085|P Phosphorus 30.974|S Sulfur 32.06|Cl Chlorine 35.45|Ar Argon 39.948
K Potassium 39.098|Ca Calcium 40.078|Sc Scandium 44.956|Ti Titanium 47.867|V Vanadium 50.942|Cr Chromium 51.996
Mn Manganese 54.938|Fe Iron 55.845|Co Cobalt 58.933|Ni Nickel 58.693|Cu Copper 63.546|Zn Zinc 65.38
Ga Gallium 69.723|Ge Germanium 72.630|As Arsenic 74.922|Se Selenium 78.971|Br Bromine 79.904|Kr Krypton 83.798
Rb Rubidium 85.468|Sr Strontium 87.62|Y Yttrium 88.906|Zr Zirconium 91.224|Nb Niobium 92.906|Mo Molybdenum 95.95
Tc Technetium 98|Ru Ruthenium 101.07|Rh Rhodium 102.91|Pd Palladium 106.42|Ag Silver 107.87|Cd Cadmium 112.41
In Indium 114.82|Sn Tin 118.71|Sb Antimony 121.76|Te Tellurium 127.60|I Iodine 126.90|Xe Xenon 131.29
Cs Caesium 132.91|Ba Barium 137.33|La Lanthanum 138.91|Ce Cerium 140.12|Pr Praseodymium 140.91|Nd Neodymium 144.24
Pm Promethium 145|Sm Samarium 150.36|Eu Europium 151.96|Gd Gadolinium 157.25|Tb Terbium 158.93|Dy Dysprosium 162.50
Ho Holmium 164.93|Er Erbium 167.26|Tm Thulium 168.93|Yb Ytterbium 173.05|Lu Lutetium 174.97|Hf Hafnium 178.49
Ta Tantalum 180.95|W Tungsten 183.84|Re Rhenium 186.21|Os Osmium 190.23|Ir Iridium 192.22|Pt Platinum 195.08
Au Gold 196.97|Hg Mercury 200.59|Tl Thallium 204.38|Pb Lead 207.2|Bi Bismuth 208.98|Po Polonium 209
At Astatine 210|Rn Radon 222|Fr Francium 223|Ra Radium 226|Ac Actinium 227|Th Thorium 232.04|Pa Protactinium 231.04
U Uranium 238.03|Np Neptunium 237|Pu Plutonium 244|Am Americium 243|Cm Curium 247|Bk Berkelium 247
Cf Californium 251|Es Einsteinium 252|Fm Fermium 257|Md Mendelevium 258|No Nobelium 259|Lr Lawrencium 266
Rf Rutherfordium 267|Db Dubnium 268|Sg Seaborgium 269|Bh Bohrium 270|Hs Hassium 277|Mt Meitnerium 278
Ds Darmstadtium 281|Rg Roentgenium 282|Cn Copernicium 285|Nh Nihonium 286|Fl Flerovium 289|Mc Moscovium 290
Lv Livermorium 293|Ts Tennessine 294|Og Oganesson 294"""

CATEGORIES = {
    "alkali": ("Alkali metal", (86, 86, 235)),
    "alkaline": ("Alkaline earth metal", (70, 150, 245)),
    "transition": ("Transition metal", (190, 170, 90)),
    "post": ("Post-transition metal", (160, 175, 140)),
    "metalloid": ("Metalloid", (120, 190, 130)),
    "nonmetal": ("Nonmetal", (110, 200, 90)),
    "halogen": ("Halogen", (200, 190, 70)),
    "noble": ("Noble gas", (210, 120, 190)),
    "lanthanide": ("Lanthanide", (190, 120, 90)),
    "actinide": ("Actinide", (170, 90, 150)),
}
CAT_TEXT = {
    "alkali": "Soft, shiny and super reactive - they fizz or even explode in water!",
    "alkaline": "Silvery metals that are less reactive than the alkali metals.",
    "transition": "Strong, shiny metals that conduct heat and electricity well.",
    "post": "Softer metals found to the right of the transition metals.",
    "metalloid": "Part metal, part nonmetal - the key ingredients of electronics.",
    "nonmetal": "Essential for life; many are gases or brittle solids.",
    "halogen": "Very reactive nonmetals that love to form salts.",
    "noble": "Calm gases that almost never react with anything.",
    "lanthanide": "Rare-earth metals used in magnets, screens and lasers.",
    "actinide": "Heavy radioactive metals - uranium powers nuclear plants.",
}
_SETS = {
    "alkali": {"Li", "Na", "K", "Rb", "Cs", "Fr"},
    "alkaline": {"Be", "Mg", "Ca", "Sr", "Ba", "Ra"},
    "post": {"Al", "Ga", "In", "Sn", "Tl", "Pb", "Bi", "Po", "Nh", "Fl", "Mc", "Lv"},
    "metalloid": {"B", "Si", "Ge", "As", "Sb", "Te"},
    "nonmetal": {"H", "C", "N", "O", "P", "S", "Se"},
    "halogen": {"F", "Cl", "Br", "I", "At", "Ts"},
    "noble": {"He", "Ne", "Ar", "Kr", "Xe", "Rn", "Og"},
}
GASES = {"H", "He", "N", "O", "F", "Ne", "Cl", "Ar", "Kr", "Xe", "Rn"}
LIQUIDS = {"Br", "Hg"}

FACTS = {
    "H": "The most common element in the universe - stars shine by fusing it.",
    "He": "Lighter than air! It makes balloons float and voices squeaky.",
    "Li": "Lithium powers the batteries in phones and laptops.",
    "C": "All known life is built on carbon. Diamonds and pencil graphite are both pure carbon!",
    "N": "About 78% of the air you breathe is nitrogen.",
    "O": "You need it to breathe. It makes up about 21% of the air.",
    "Ne": "Neon glows bright red-orange inside glass signs.",
    "Na": "Sodium explodes in water! Table salt is sodium plus chlorine.",
    "Mg": "Burns with a dazzling white flame and sits at the heart of chlorophyll.",
    "Al": "Soda cans are aluminium - the most common metal in Earth's crust.",
    "Si": "Computer chips are made from silicon.",
    "Cl": "Chlorine keeps swimming pools clean.",
    "K": "Bananas contain potassium.",
    "Ca": "Calcium builds your strong bones and teeth.",
    "Ti": "As strong as steel but much lighter.",
    "Fe": "Iron in your blood carries oxygen. Earth's core is mostly iron.",
    "Cu": "Copper wires carry electricity. The Statue of Liberty is copper turned green.",
    "Ag": "Silver conducts electricity better than any other metal.",
    "Au": "Gold never rusts, so ancient gold still shines.",
    "Hg": "The only metal that is liquid at room temperature.",
    "Pb": "Very heavy and toxic - it is no longer used in paint or pipes.",
    "U": "Uranium fuels nuclear power plants.",
}

MASS_NUMBER_FIX = {  # most common isotope where rounding the average mass is wrong
    "Ni": 58, "Cu": 63, "Zn": 64, "Ge": 74, "Se": 80, "Br": 79, "Zr": 90, "Mo": 98, "Ru": 102, "Ag": 107,
    "Cd": 114, "Sn": 120, "Te": 130, "Xe": 132, "Ba": 138, "Nd": 142, "Sm": 152, "Eu": 153, "Gd": 158,
    "Dy": 164, "Er": 166, "Yb": 174, "Hf": 180, "Re": 187, "Os": 192, "Ir": 193, "Hg": 202, "Tl": 205,
    "Pb": 208, "Ar": 40, "Ca": 40, "Mg": 24, "Cl": 35, "Fe": 56, "Ti": 48, "Li": 7, "B": 11,
}

# One electron moves (aufbau exceptions)
_ADJ = {24: {"4s": -1, "3d": 1}, 29: {"4s": -1, "3d": 1}, 41: {"5s": -1, "4d": 1}, 42: {"5s": -1, "4d": 1},
        44: {"5s": -1, "4d": 1}, 45: {"5s": -1, "4d": 1}, 46: {"5s": -2, "4d": 2}, 47: {"5s": -1, "4d": 1},
        57: {"4f": -1, "5d": 1}, 58: {"4f": -1, "5d": 1}, 64: {"4f": -1, "5d": 1}, 78: {"6s": -1, "5d": 1},
        79: {"6s": -1, "5d": 1}, 89: {"5f": -1, "6d": 1}, 90: {"5f": -2, "6d": 2}, 91: {"5f": -1, "6d": 1},
        92: {"5f": -1, "6d": 1}, 93: {"5f": -1, "6d": 1}, 96: {"5f": -1, "6d": 1}, 103: {"6d": -1, "7p": 1}}
_ORDER = ["1s", "2s", "2p", "3s", "3p", "4s", "3d", "4p", "5s", "4d", "5p", "6s", "4f", "5d", "6p", "7s", "5f", "6d", "7p"]
_CAP = {"s": 2, "p": 6, "d": 10, "f": 14}


class Element:
    def __init__(self, z, sym, name, mass):
        self.z, self.symbol, self.name, self.mass = z, sym, name, mass
        self.category = next((c for c, s in _SETS.items() if sym in s), None)
        if self.category is None:
            self.category = ("lanthanide" if 57 <= z <= 71 else "actinide" if 89 <= z <= 103 else "transition")
        n = MASS_NUMBER_FIX.get(sym, int(round(mass + 1e-9)))
        self.mass_number = max(n, z)
        self.neutrons = self.mass_number - z
        self.row, self.col = self._grid()
        self.state = ("Gas" if sym in GASES else "Liquid" if sym in LIQUIDS else
                      "Unknown (made in labs)" if z >= 104 else "Solid")

    def _grid(self):
        z = self.z
        if z == 1: return 0, 0
        if z == 2: return 0, 17
        if z <= 4: return 1, z - 3
        if z <= 10: return 1, 12 + z - 5
        if z <= 12: return 2, z - 11
        if z <= 18: return 2, 12 + z - 13
        if z <= 36: return 3, z - 19
        if z <= 54: return 4, z - 37
        if z <= 56: return 5, z - 55
        if z <= 71: return 7, 2 + z - 57
        if z <= 86: return 5, 3 + z - 72
        if z <= 88: return 6, z - 87
        if z <= 103: return 8, 2 + z - 89
        return 6, 3 + z - 104

    @property
    def group_period(self):
        return self.row if self.row < 7 else None

    @property
    def fact(self):
        return FACTS.get(self.symbol) or CAT_TEXT[self.category]


ELEMENTS = []
for _i, _item in enumerate(_RAW.replace("\n", "|").split("|"), start=1):
    _s, _n, _m = _item.split()
    ELEMENTS.append(Element(_i, _s, _n, float(_m)))
BY_Z = {e.z: e for e in ELEMENTS}
assert len(ELEMENTS) == 118


def subshells(count, z=None):
    """Electron count -> {'1s': 2, ...}. Applies known exceptions when count == z."""
    occ, left = {}, count
    for sub in _ORDER:
        if left <= 0:
            break
        n = min(_CAP[sub[1]], left)
        occ[sub] = n
        left -= n
    if z is not None and count == z and z in _ADJ:
        for sub, d in _ADJ[z].items():
            occ[sub] = occ.get(sub, 0) + d
    return {k: v for k, v in occ.items() if v > 0}


def shells(count, z=None):
    """Electrons per shell, e.g. 8 -> [2, 6]."""
    per = {}
    for sub, n in subshells(count, z).items():
        per[int(sub[0])] = per.get(int(sub[0]), 0) + n
    return [per[k] for k in sorted(per)]


def config_string(z):
    return " ".join(f"{k}{v}" for k, v in sorted(subshells(z, z).items(), key=lambda kv: (int(kv[0][0]), "spdf".index(kv[0][1]))))
