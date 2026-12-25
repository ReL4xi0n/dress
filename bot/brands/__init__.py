from ..fetch import Client, session_send
from . import aksesuarix, hm, ikas, inditex, shopify, ticimax, tsoft, zara

BRANDS = {
    "zara": lambda: zara.scrape(Client()),
    "bershka": lambda: inditex.scrape("bershka", Client()),
    "pullandbear": lambda: inditex.scrape("pullandbear", Client()),
    "hm": lambda: hm.scrape(Client()),
    "void": lambda: ikas.scrape("void", Client()),
    "thedad": lambda: ikas.scrape("thedad", Client()),
    "hypetr": lambda: ikas.scrape("hypetr", Client()),
    "aksesuarix": lambda: aksesuarix.scrape(Client(session_send(), delay=aksesuarix.DELAY)),
    "mattwear": lambda: ticimax.scrape("mattwear", Client()),
    "hafka": lambda: ticimax.scrape("hafka", Client()),
    "flawwear": lambda: ticimax.scrape("flawwear", Client()),
    "slatra": lambda: ticimax.scrape("slatra", Client()),
    "juniorcrime": lambda: shopify.scrape("juniorcrime", Client(session_send())),
    "soldoutclo": lambda: tsoft.scrape("soldoutclo", Client()),
}
