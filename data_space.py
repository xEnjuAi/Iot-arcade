"""Solar-system facts. color = BGR."""

BODIES = [
    dict(name="Sun", kind="Star", color=(40, 190, 255), r=34, diameter="1,391,000 km", dist="-", year="-",
         day="about 25 Earth days", moons="-", temp="5,500 C (surface)",
         text="Our Sun is a star at the centre of the solar system, holding 99.86% of all its mass. "
              "Its light takes about 8 minutes to reach Earth."),
    dict(name="Mercury", kind="Planet", color=(150, 150, 165), r=7, diameter="4,879 km", dist="57.9 million km",
         year="88 Earth days", day="59 Earth days", moons="0", temp="-180 to 430 C",
         text="The smallest planet and the closest to the Sun. It has almost no air, so days are scorching "
              "and nights are freezing. A year here lasts only 88 Earth days!"),
    dict(name="Venus", kind="Planet", color=(110, 190, 235), r=11, diameter="12,104 km", dist="108.2 million km",
         year="225 Earth days", day="243 Earth days", moons="0", temp="about 465 C",
         text="The hottest planet, wrapped in thick clouds of carbon dioxide. It spins backwards, and one day "
              "on Venus is longer than its whole year."),
    dict(name="Earth", kind="Planet", color=(200, 130, 50), r=12, diameter="12,742 km", dist="149.6 million km",
         year="365.25 days", day="24 hours", moons="1", temp="average 15 C",
         text="Our home - the only world we know with life. About 71% of its surface is covered by water, "
              "and the Moon keeps its tides moving."),
    dict(name="Mars", kind="Planet", color=(70, 90, 215), r=9, diameter="6,779 km", dist="227.9 million km",
         year="687 Earth days", day="24.6 hours", moons="2", temp="average -65 C",
         text="The Red Planet gets its colour from rusty iron dust. It has Olympus Mons, the tallest volcano "
              "in the solar system, about 22 km high."),
    dict(name="Jupiter", kind="Gas giant", color=(130, 175, 215), r=24, diameter="139,820 km", dist="778.6 million km",
         year="11.9 Earth years", day="9.9 hours", moons="90+", temp="-110 C (clouds)",
         text="The biggest planet - more than 1,300 Earths would fit inside. Its Great Red Spot is a storm "
              "larger than Earth that has raged for centuries."),
    dict(name="Saturn", kind="Gas giant", color=(130, 200, 225), r=21, diameter="116,460 km", dist="1,433 million km",
         year="29.4 Earth years", day="10.7 hours", moons="200+", temp="-140 C (clouds)",
         text="Famous for its bright rings of ice and rock. Saturn is so light for its size that it would "
              "float if you could find a bathtub big enough!"),
    dict(name="Uranus", kind="Ice giant", color=(210, 215, 120), r=15, diameter="50,724 km", dist="2,872 million km",
         year="84 Earth years", day="17.2 hours", moons="28+", temp="about -195 C",
         text="An ice giant that spins on its side like a rolling ball. Methane in its air gives it a "
              "pale blue-green colour."),
    dict(name="Neptune", kind="Ice giant", color=(200, 120, 60), r=15, diameter="49,244 km", dist="4,495 million km",
         year="165 Earth years", day="16.1 hours", moons="16", temp="about -200 C",
         text="The windiest planet, with storms racing past 2,000 km/h. It is dark, cold and a deep blue, "
              "and far from the Sun."),
]
