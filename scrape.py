#!/usr/bin/env python3
"""
Script de scraping des prix Booking.com avec Playwright + Stealth
Supporte plusieurs groupes d'hôtels
"""

import json
import random
import re
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

from config import (
    HOTEL_GROUPS,
    SCRAPING_CONFIG,
    USER_AGENTS,
    SEARCH_PARAMS,
    COMPARE_WITH_BREAKFAST,
    get_booking_url,
    get_prices_file
)


def extract_price(page) -> float | None:
    """
    Extrait le prix depuis la page Booking.com.
    Essaie plusieurs sélecteurs car Booking change souvent son HTML.
    """
    selectors = [
        '[data-testid="price-and-discounted-price"]',
        '.hprt-price-price-wrapper .prco-valign-middle-helper',
        '.bui-price-display__value',
        '.prco-inline-block-maker-helper',
        '.js-rack-rate-price',
        '.bui-f-font-display_two',
        '[class*="price"] [class*="display"]',
    ]

    for selector in selectors:
        try:
            elements = page.query_selector_all(selector)
            for el in elements:
                text = el.inner_text()
                match = re.search(r'(\d+(?:[,\.]\d{2})?)\s*€|€\s*(\d+(?:[,\.]\d{2})?)', text)
                if match:
                    price_str = match.group(1) or match.group(2)
                    price = float(price_str.replace(',', '.'))
                    if price > 20 and price < 1000:
                        return price
        except Exception:
            continue

    try:
        html = page.content()
        matches = re.findall(r'(\d{2,3})\s*€', html)
        prices = [int(m) for m in matches if 40 < int(m) < 500]
        if prices:
            return float(max(set(prices), key=prices.count))
    except Exception:
        pass

    return None


def scrape_hotel_prices(hotel_id: str, hotel_config: dict, dates: list[tuple[str, str]], browser_context) -> dict:
    """Scrape les prix d'un hôtel pour toutes les dates données."""
    prices = {}
    page = browser_context.new_page()
    stealth = Stealth()
    stealth.apply_stealth_sync(page)

    print(f"\n{'='*60}")
    print(f"Scraping: {hotel_config['name']}")
    print(f"{'='*60}")

    for i, (checkin, checkout) in enumerate(dates):
        url = get_booking_url(hotel_config['url_slug'], checkin, checkout)
        print(f"  [{i+1}/{len(dates)}] {checkin}...", end=" ", flush=True)

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=SCRAPING_CONFIG['timeout'])
            time.sleep(2)

            try:
                page.click('[aria-label="Dismiss sign in information."]', timeout=2000)
            except Exception:
                pass

            try:
                page.click('button[aria-label="Fermer"]', timeout=1000)
            except Exception:
                pass

            page.evaluate("window.scrollBy(0, 500)")
            time.sleep(1)

            price = extract_price(page)

            if price:
                prices[checkin] = price
                print(f"✓ {price}€")
            else:
                print("✗ Prix non trouvé")
                prices[checkin] = None

        except Exception as e:
            print(f"✗ Erreur: {str(e)[:50]}")
            prices[checkin] = None

        delay = random.uniform(SCRAPING_CONFIG['min_delay'], SCRAPING_CONFIG['max_delay'])
        time.sleep(delay)

    page.close()
    return prices


def generate_dates(days_ahead: int) -> list[tuple[str, str]]:
    """Génère les dates de checkin/checkout pour les X prochains jours."""
    dates = []
    today = datetime.now().date()

    for i in range(days_ahead):
        checkin = today + timedelta(days=i)
        checkout = checkin + timedelta(days=1)
        dates.append((checkin.strftime("%Y-%m-%d"), checkout.strftime("%Y-%m-%d")))

    return dates


def save_prices(all_prices: dict, filename: str):
    """Sauvegarde les prix dans un fichier JSON."""
    data = {
        "last_update": datetime.now().isoformat(),
        "is_test_data": False,
        "hotels": all_prices
    }

    Path(filename).parent.mkdir(parents=True, exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"\n✓ Données sauvegardées dans {filename}")


def main(group_id: str = "velizy"):
    """Point d'entrée principal."""
    if group_id not in HOTEL_GROUPS:
        print(f"❌ Groupe inconnu: {group_id}")
        print(f"   Groupes disponibles: {', '.join(HOTEL_GROUPS.keys())}")
        sys.exit(1)

    group = HOTEL_GROUPS[group_id]
    hotels = group["hotels"]
    prices_file = get_prices_file(group_id)

    print("\n" + "="*60)
    print(f"  COMPARATEUR PRIX HÔTELS - {group['name'].upper()}")
    print("="*60)

    dates = generate_dates(SEARCH_PARAMS['days_ahead'])
    print(f"\nPériode: {dates[0][0]} → {dates[-1][0]} ({len(dates)} jours)")
    print(f"Hôtels: {len(hotels)}")
    print(f"Total requêtes: {len(dates) * len(hotels)}")

    all_prices = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=SCRAPING_CONFIG['headless'],
            args=['--disable-blink-features=AutomationControlled']
        )

        context = browser.new_context(
            user_agent=random.choice(USER_AGENTS),
            viewport={'width': 1920, 'height': 1080},
            locale='fr-FR',
            timezone_id='Europe/Paris'
        )

        for hotel_id, hotel_config in hotels.items():
            prices = scrape_hotel_prices(hotel_id, hotel_config, dates, context)

            breakfast_supplement = hotel_config.get('breakfast_supplement', 0)
            if COMPARE_WITH_BREAKFAST and breakfast_supplement > 0:
                print(f"  → Ajout supplément petit-déj: +{breakfast_supplement}€ par nuit")
                prices = {
                    date: (price + breakfast_supplement if price else None)
                    for date, price in prices.items()
                }

            all_prices[hotel_id] = {
                "name": hotel_config['name'],
                "short_name": hotel_config['short_name'],
                "url_slug": hotel_config['url_slug'],
                "is_reference": hotel_config.get('is_reference', False),
                "color": hotel_config['color'],
                "breakfast_included": hotel_config.get('breakfast_included', True),
                "breakfast_supplement": breakfast_supplement,
                "prices": prices
            }

        browser.close()

    save_prices(all_prices, prices_file)

    print("\n" + "="*60)
    print("  RÉSUMÉ")
    print("="*60)

    for hotel_id, data in all_prices.items():
        valid_prices = [p for p in data['prices'].values() if p is not None]
        if valid_prices:
            avg = sum(valid_prices) / len(valid_prices)
            print(f"  {data['short_name']:10} : {len(valid_prices)}/{len(dates)} prix | Moyenne: {avg:.0f}€")
        else:
            print(f"  {data['short_name']:10} : Aucun prix récupéré")

    print("\n✓ Scraping terminé!")
    return all_prices


if __name__ == "__main__":
    group = sys.argv[1] if len(sys.argv) > 1 else "velizy"
    main(group)
