import re
import unicodedata
from urllib.parse import urlparse

import pycountry


COUNTRY_ALIASES = {
    "united states of america": "United States",
    "united states": "United States",
    "u s a": "United States",
    "usa": "United States",
    "u s": "United States",
    "united kingdom": "United Kingdom",
    "great britain": "United Kingdom",
    "britain": "United Kingdom",
    "uk": "United Kingdom",
    "deutschland": "Germany",
    "germany": "Germany",
    "schweiz": "Switzerland",
    "switzerland": "Switzerland",
    "nederland": "Netherlands",
    "the netherlands": "Netherlands",
    "netherlands": "Netherlands",
    "france": "France",
    "australia": "Australia",
    "new zealand": "New Zealand",
    "canada": "Canada",
    "ireland": "Ireland",
    "india": "India",
    "singapore": "Singapore",
    "spain": "Spain",
    "italy": "Italy",
    "portugal": "Portugal",
    "belgium": "Belgium",
    "austria": "Austria",
    "sweden": "Sweden",
    "norway": "Norway",
    "denmark": "Denmark",
    "finland": "Finland",
    "poland": "Poland",
    "czechia": "Czechia",
    "czech republic": "Czechia",
    "brazil": "Brazil",
    "mexico": "Mexico",
    "south africa": "South Africa",
    "japan": "Japan",
    "south korea": "South Korea",
    "china": "China",
    "united arab emirates": "United Arab Emirates",
    "uae": "United Arab Emirates",
}

CITY_COUNTRIES = {
    "london": "United Kingdom",
    "hatfield": "United Kingdom",
    "berlin": "Germany",
    "munich": "Germany",
    "munchen": "Germany",
    "parsdorf": "Germany",
    "gilching": "Germany",
    "rostock": "Germany",
    "munster": "Germany",
    "hanover": "Germany",
    "hannover": "Germany",
    "bottrop": "Germany",
    "hamburg": "Germany",
    "amsterdam": "Netherlands",
    "leiden": "Netherlands",
    "haarlem": "Netherlands",
    "hilversum": "Netherlands",
    "eindhoven": "Netherlands",
    "the hague": "Netherlands",
    "boxtel": "Netherlands",
    "gouda": "Netherlands",
    "woerden": "Netherlands",
    "de lier": "Netherlands",
    "paris": "France",
    "nantes": "France",
    "angers": "France",
    "le mans": "France",
    "zurich": "Switzerland",
    "bern": "Switzerland",
    "lausanne": "Switzerland",
    "basel": "Switzerland",
    "zug": "Switzerland",
    "luzern": "Switzerland",
    "lucerne": "Switzerland",
    "geneva": "Switzerland",
    "wettingen": "Switzerland",
    "baden": "Switzerland",
    "steinhausen": "Switzerland",
    "sydney": "Australia",
}

DOMAIN_COUNTRIES = {
    ".co.uk": "United Kingdom",
    ".uk": "United Kingdom",
    ".de": "Germany",
    ".fr": "France",
    ".nl": "Netherlands",
    ".ch": "Switzerland",
    ".au": "Australia",
    ".ca": "Canada",
}


def _normalize(value):
    normalized = unicodedata.normalize("NFKD", str(value or ""))
    normalized = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", " ", normalized).strip()


def all_country_names():
    return sorted((country.name for country in pycountry.countries), key=str.casefold)


def _country_lookup():
    lookup = {}
    for country in pycountry.countries:
        for attribute in ("name", "official_name", "common_name"):
            name = getattr(country, attribute, None)
            if name:
                lookup[_normalize(name)] = country.name
    for alias, country in COUNTRY_ALIASES.items():
        lookup[_normalize(alias)] = country
    return lookup


COUNTRY_LOOKUP = _country_lookup()


def country_for_job(job):
    location = _normalize(job.get("location"))
    if "worldwide" in location:
        return "Worldwide"
    if "remote" in location and "europe" in location:
        return "Europe (remote)"

    for alias, country in sorted(COUNTRY_LOOKUP.items(), key=lambda item: len(item[0]), reverse=True):
        if re.search(rf"\b{re.escape(_normalize(alias))}\b", location):
            return country

    for city, country in CITY_COUNTRIES.items():
        if re.search(rf"\b{re.escape(city)}\b", location):
            return country

    if "remote" in location:
        return "Remote (country not specified)"

    host = urlparse(str(job.get("url") or "")).hostname or ""
    for domain, country in DOMAIN_COUNTRIES.items():
        if host.endswith(domain):
            return country
    return "Location not specified"
