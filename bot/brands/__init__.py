from ..fetch import Client, session_send
from ..shoes import only_shoes
from . import aksesuarix, hm, ikas, inditex, shopier, shopify, ticimax, tsoft, zara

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
    "lute": lambda: ikas.scrape("lute", Client()),
    "serline": lambda: ikas.scrape("serline", Client()),
    "weswear": lambda: ikas.scrape("weswear", Client()),
    "thatway": lambda: ikas.scrape("thatway", Client()),
    "ghostwear": lambda: ikas.scrape("ghostwear", Client()),
    "point2124": lambda: ikas.scrape("point2124", Client()),
    "mushroom": lambda: ikas.scrape("mushroom", Client()),
    "oath": lambda: shopify.scrape("oath", Client(session_send())),
    "voyant": lambda: shopify.scrape("voyant", Client(session_send())),
    "witth": lambda: shopify.scrape("witth", Client(session_send())),
    "vamos": lambda: shopify.scrape("vamos", Client(session_send(), delay=5)),  # sık istekte doğrulama sayfası açıyor
    # Ayakkabıcılar, bkz. bot/shoes.py
    "sneakerlife": lambda: only_shoes(ikas.scrape("sneakerlife", Client())),
    "lntstep": lambda: only_shoes(shopify.scrape("lntstep", Client(session_send()))),
    "lodblan": lambda: only_shoes(shopier.scrape("lodblan", Client(session_send(), delay=shopier.DELAY))),
    "bythreestars": lambda: only_shoes(shopier.scrape("bythreestars", Client(session_send(), delay=shopier.DELAY))),
}
