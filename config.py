"""
Configuration du comparateur de prix hôtels - Multi-établissements
"""

# Groupes d'hôtels à surveiller
HOTEL_GROUPS = {
    "velizy": {
        "name": "Vélizy-Villacoublay",
        "capacity": 75,
        "hotels": {
            "ibis_styles_velizy": {
                "name": "Ibis Styles Vélizy-Villacoublay",
                "short_name": "VOUS",
                "url_slug": "vol-de-nuit",
                "is_reference": True,
                "color": "#3B82F6",
                "breakfast_included": True,
                "breakfast_supplement": 0
            },
            "holiday_inn_velizy": {
                "name": "Holiday Inn Express Paris-Vélizy",
                "short_name": "HIE",
                "url_slug": "holiday-inn-express-paris-velizy",
                "is_reference": False,
                "color": "#10B981",
                "breakfast_included": True,
                "breakfast_supplement": 0
            },
            "ibis_meudon": {
                "name": "Ibis Meudon",
                "short_name": "Ibis M",
                "url_slug": "ibis-paris-meudon-velizy",
                "is_reference": False,
                "color": "#F59E0B",
                "breakfast_included": False,
                "breakfast_supplement": 24  # 12€ x 2 personnes
            }
        }
    },
    "bussy": {
        "name": "Bussy Saint-Georges",
        "capacity": 87,  # Mercure Bussy = 87 chambres
        "hotels": {
            "mercure_bussy": {
                "name": "Mercure Marne-la-Vallée Bussy St Georges",
                "short_name": "VOUS",
                "url_slug": "timarne",
                "is_reference": True,
                "color": "#3B82F6",
                "breakfast_included": False,  # Mercure = petit-déj en supplément
                "breakfast_supplement": 0  # On compare sans petit-déj pour ce groupe
            },
            "paxton_ferrieres": {
                "name": "Paxton Paris MLV",
                "short_name": "Paxton",
                "url_slug": "paxton-residence-spa",
                "is_reference": False,
                "color": "#10B981",
                "breakfast_included": False,
                "breakfast_supplement": 0
            },
            "novotel_collegien": {
                "name": "Novotel Marne La Vallée Collégien",
                "short_name": "Novotel",
                "url_slug": "marne-la-vallee-collegien",
                "is_reference": False,
                "color": "#F59E0B",
                "breakfast_included": False,
                "breakfast_supplement": 0
            }
        }
    }
}

# Mode de comparaison des prix
# True = on ajoute le supplément petit-déj aux hôtels qui ne l'incluent pas
# False = on compare les prix bruts (chambre seule)
COMPARE_WITH_BREAKFAST = True

# Paramètres de recherche
SEARCH_PARAMS = {
    "adults": 2,
    "rooms": 1,
    "nights": 1,
    "days_ahead": 30,
}

# Paramètres anti-bot
SCRAPING_CONFIG = {
    "min_delay": 3,
    "max_delay": 8,
    "headless": False,
    "timeout": 30000,
}

# User-agents Chrome réels
USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
]

# Chemins des fichiers
DATA_DIR = "data"
BOOKING_BASE_URL = "https://www.booking.com/hotel/fr"


def get_prices_file(group_id: str) -> str:
    """Retourne le chemin du fichier prices pour un groupe d'hôtels."""
    return f"data/{group_id}/prices.json"


def get_occupancy_file(group_id: str) -> str:
    """Retourne le chemin du fichier occupancy pour un groupe d'hôtels."""
    return f"data/{group_id}/occupancy.json"


def get_analysis_file(group_id: str) -> str:
    """Retourne le chemin du fichier analysis pour un groupe d'hôtels."""
    return f"data/{group_id}/analysis.json"


def get_booking_url(hotel_slug: str, checkin: str, checkout: str) -> str:
    """
    Génère l'URL Booking.com pour un hôtel et des dates données.
    """
    params = f"checkin={checkin}&checkout={checkout}&group_adults={SEARCH_PARAMS['adults']}&no_rooms={SEARCH_PARAMS['rooms']}&selected_currency=EUR"
    return f"{BOOKING_BASE_URL}/{hotel_slug}.fr.html?{params}"


# Rétrocompatibilité - HOTELS pointe vers le groupe par défaut (velizy)
HOTELS = HOTEL_GROUPS["velizy"]["hotels"]
