from ..fetch import Client
from . import hm, ikas, inditex, zara

BRANDS = {
    "zara": lambda: zara.scrape(Client()),
    "bershka": lambda: inditex.scrape("bershka", Client()),
    "pullandbear": lambda: inditex.scrape("pullandbear", Client()),
    "hm": lambda: hm.scrape(Client()),
    "void": lambda: ikas.scrape("void", Client()),
    "thedad": lambda: ikas.scrape("thedad", Client()),
    "hypetr": lambda: ikas.scrape("hypetr", Client()),
}
