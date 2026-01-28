# Comparateur Prix Hôtels - Guide Rapide

## Dashboard en ligne
**https://web-alpha-eight-30.vercel.app**

Utilise le menu déroulant pour basculer entre :
- **Vélizy-Villacoublay** (Ibis Styles)
- **Bussy Saint-Georges** (Mercure)

---

## Installation sur ton ordi

### 1. Prérequis
- Python 3.10+
- Node.js 18+
- Git

### 2. Cloner le projet
```bash
git clone https://github.com/nicoguyon/hotel-comparator.git
cd hotel-comparator
```

### 3. Installer l'environnement Python
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### 4. Installer les dépendances web (optionnel)
```bash
cd web && npm install && cd ..
```

---

## Mise à jour des prix

### Vélizy (toi)
```bash
./run.sh velizy
```

### Bussy Saint-Georges
```bash
./run.sh bussy
```

Le scraping prend environ 5 minutes (90 requêtes = 30 jours × 3 hôtels).

---

## Comprendre les couleurs

| Couleur | Signification |
|---------|---------------|
| 🟢 Vert | Tu es le moins cher |
| 🟡 Jaune | Tu es au milieu |
| 🔴 Rouge | Tu es le plus cher |

---

## Comprendre les alertes

⚠️ **Alerte** = Faible occupation + Tu n'es PAS le moins cher

➡️ **Action** : Baisser le prix pour stimuler les réservations

✅ **Pas d'alerte si tu es déjà le moins cher** (pas d'action possible)

---

## Mettre à jour l'occupation

1. Télécharge le PDF depuis le PMS (`*_AnnualAvailability_*.pdf`)
2. Ouvre le fichier `data/velizy/occupancy.json` (ou `bussy`)
3. Met à jour les valeurs pour chaque date :

```json
{
  "capacity": 75,
  "occupancy": {
    "2026-01-28": 61,
    "2026-01-29": 44,
    ...
  }
}
```

4. Relance l'analyse :
```bash
source venv/bin/activate
python3 analyze.py velizy
```

---

## Structure des fichiers

```
hotel-comparator/
├── run.sh              # Lance tout (scraping + analyse)
├── config.py           # Configuration des hôtels
├── data/
│   ├── velizy/         # Données Ibis Styles Vélizy
│   │   ├── prices.json
│   │   ├── occupancy.json
│   │   └── analysis.json
│   └── bussy/          # Données Mercure Bussy
└── web/                # Dashboard web
```

---

## Ajouter un concurrent

Modifie `config.py` et ajoute un nouvel hôtel dans le groupe concerné.

Tu as besoin :
- Du **nom** de l'hôtel
- Du **slug Booking** (la partie après `/hotel/fr/` dans l'URL)
- Si le **petit-déj est inclus** ou non

---

## Support

En cas de problème, contacte Nico ou relance simplement :
```bash
./run.sh velizy
```

---

**Fait avec Claude Code** 🤖
