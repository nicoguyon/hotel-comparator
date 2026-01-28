#!/bin/bash
#
# Comparateur de Prix Hôtels - Multi-établissements
# Script d'exécution unique
#
# Usage: ./run.sh [group_id]
#   group_id: velizy (défaut) ou bussy
#

set -e

cd "$(dirname "$0")"

GROUP=${1:-velizy}

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
if [ "$GROUP" = "velizy" ]; then
    echo "║     COMPARATEUR DE PRIX HÔTELS - VÉLIZY                   ║"
elif [ "$GROUP" = "bussy" ]; then
    echo "║     COMPARATEUR DE PRIX HÔTELS - BUSSY SAINT-GEORGES      ║"
else
    echo "║     COMPARATEUR DE PRIX HÔTELS - $GROUP                   ║"
fi
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Activer l'environnement virtuel
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "⚠️  Création de l'environnement virtuel..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    playwright install chromium
    echo ""
fi

# Étape 1: Scraping des prix
echo "📊 Étape 1/3 : Scraping des prix Booking.com pour $GROUP..."
python3 scrape.py $GROUP

# Étape 2: Analyse croisée prix/occupation
echo ""
echo "📊 Étape 2/3 : Analyse croisée prix vs occupation..."
python3 analyze.py $GROUP

# Étape 3: Copie des données vers le web
echo ""
echo "📊 Étape 3/3 : Mise à jour des données web..."
mkdir -p web/app/data
if [ "$GROUP" = "velizy" ]; then
    cp data/velizy/prices.json web/app/data/prices.json
    cp data/velizy/occupancy.json web/app/data/occupancy.json
    cp data/velizy/analysis.json web/app/data/analysis.json
fi

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║     ✅ TERMINÉ !                                           ║"
echo "║     Données mises à jour pour: $GROUP                      ║"
echo "║     Dashboard: https://web-alpha-eight-30.vercel.app       ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
