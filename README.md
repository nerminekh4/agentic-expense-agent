# Agentic Expense Agent

**On photographie un ticket ; l'IA remplit la note de frais et l'envoie à la comptabilité.**

Un salarié prend en photo son justificatif depuis son téléphone (restaurant, train, hôtel…). Un modèle de vision lit l'image et remplit le formulaire : fournisseur, date, montant TTC, TVA, devise, description, type de dépense et un niveau de confiance. Le salarié corrige ce qu'il faut, puis envoie : la ligne arrive dans le Google Sheet partagé avec la comptabilité.

Application déployée sur Render : https://agentic-expense-agent.onrender.com/

![Le parcours complet en mode démo : le ticket, les champs extraits, l'envoi](docs/img/parcours-complet.png)

## Comment ça marche

```mermaid
flowchart LR
    A[Photo du ticket<br/>téléphone] --> B[FastAPI<br/>contrôle type et taille]
    B --> C[Llama 4 Scout<br/>vision, via Groq]
    C -->|JSON strict| D[Formulaire HTMX<br/>modifiable]
    D -->|le salarié valide| E[Google Sheets<br/>Notes de frais]
    D -.->|si quota disponible| F[Google Drive<br/>image du justificatif]
```

1. **Lire** : l'image est envoyée au modèle avec un prompt système (`context.txt`) et la structure JSON attendue (`prompt.txt`). La réponse est forcée en JSON (`response_format`), puis normalisée champ par champ (`backend.py`).
2. **Vérifier** : les valeurs pré-remplissent un formulaire. Rien ne part sans validation humaine.
3. **Envoyer** : la ligne est ajoutée au Sheet avec un horodatage (`sheets.py`). L'image est archivée sur Drive quand c'est possible (voir la limitation plus bas).

Ce projet prolonge [handcrafted-google-lens](https://github.com/nerminekh4/handcrafted-google-lens), ma première brique : photo → description par un LLM de vision. Ici, la même idée devient un vrai flux de travail, avec validation et intégration.

## Essayer sans clé : le mode démo

```bash
pip install fastapi "uvicorn[standard]" python-multipart python-dotenv
DEMO_MODE=1 uvicorn app:app --reload
```

Dans ce mode, aucune clé Groq ni aucun compte Google n'est nécessaire : l'image n'est pas envoyée au modèle, l'extraction renvoyée est un **exemple fictif** et la note « envoyée » reste en mémoire. Un bandeau l'indique sur chaque écran. Un ticket d'exemple est fourni dans `docs/img/ticket-exemple.png`.

<img src="docs/img/mobile-extraction.png" alt="Sur téléphone : les champs extraits, prêts à corriger" width="300">

## Stack technique

| Composant     | Technologie |
|---------------|-------------|
| Modèle IA     | `meta-llama/llama-4-scout-17b-16e-instruct` via le SDK Groq |
| Backend       | Python · FastAPI |
| Frontend      | HTML · HTMX · CSS · JS natif (pensé pour le téléphone) |
| Intégration   | Google Sheets API (`gspread`) + Google Drive API |
| Déploiement   | Render (`Procfile`) |

## Structure du projet

```
agentic-expense-agent/
├── app.py            # Serveur FastAPI : routes, formulaire, mode démo
├── backend.py        # ExpenseAgent : extraction IA depuis une image
├── sheets.py         # GoogleSheetsClient : Sheets + Drive
├── demo.py           # Remplaçants fictifs pour DEMO_MODE=1
├── context.txt       # Prompt système du modèle (rôle de l'agent)
├── prompt.txt        # Prompt utilisateur (structure JSON attendue)
├── requirements.txt
├── .env.example
├── docs/img/         # Captures et ticket d'exemple
└── static/
    ├── index.html    # Interface HTMX
    ├── style.css
    └── app.js        # Aperçu de l'image, événements HTMX
```

## Installation complète

```bash
git clone https://github.com/nerminekh4/agentic-expense-agent.git
cd agentic-expense-agent
python3 -m venv venv
source venv/bin/activate   # sous Windows : venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env       # puis remplir les valeurs
uvicorn app:app --reload
```

Puis ouvrir http://127.0.0.1:8000

Variables (voir `.env.example`) :

- `GROQ_API_KEY` : clé API obtenue sur https://console.groq.com/keys
- `GOOGLE_SHEET_ID` : identifiant du Google Sheet (voir ci-dessous)
- `GOOGLE_SERVICE_ACCOUNT_JSON` : chemin local vers le fichier JSON du compte de service (jamais commité, voir `.gitignore`)
- ou `GOOGLE_SERVICE_ACCOUNT_JSON_B64` : le même JSON encodé en base64, pratique pour le déploiement

## Configuration Google Cloud

1. Créer un projet sur https://console.cloud.google.com
2. Activer les API **Google Sheets API** et **Google Drive API**
   (APIs & Services > Library)
3. Créer un **compte de service** (APIs & Services > Credentials > Create
   Credentials > Service account), rôle **Editor**
4. Télécharger la clé JSON du compte de service et la placer dans le projet
   (sans la commiter — elle est ignorée via `*.json` dans `.gitignore`)
5. Créer un Google Sheet, renommer la première feuille en `Notes de frais`, et
   créer la ligne d'en-têtes suivante :

   ```
   Horodatage | Type | Fournisseur | Date | Montant TTC (€) | TVA (€) | Devise | Description | Confiance | Image
   ```

6. Partager ce Sheet avec l'adresse email du compte de service (visible dans le
   fichier JSON, champ `client_email`), avec le rôle **Éditeur**
7. Copier l'ID du Sheet depuis l'URL (la chaîne entre `/d/` et `/edit`) dans
   `GOOGLE_SHEET_ID`

## Exemple de JSON retourné par le modèle

```json
{
  "type_document": "restaurant",
  "fournisseur": "Bistrot Paul",
  "date": "12/03/2025",
  "montant_ttc": 42.50,
  "tva": 7.08,
  "devise": "EUR",
  "description": "Déjeuner d'affaires",
  "confiance": "haute"
}
```

## Limitation connue — stockage des images sur Google Drive

L'application tente d'uploader chaque image de justificatif sur Google Drive via
le compte de service, puis d'insérer l'URL obtenue dans la colonne `Image` du
Sheet.

**Sur un compte Google personnel (Gmail gratuit, hors Google Workspace)**, les
comptes de service n'ont **aucun quota de stockage propre** sur Drive depuis
2021. L'upload échoue alors avec une erreur `403 storageQuotaExceeded`.

Le code gère ce cas de façon défensive : l'erreur est interceptée, journalisée
côté serveur, et la ligne est tout de même ajoutée au Sheet avec une colonne
`Image` vide — sans faire planter l'application.

### Solutions possibles en production

- **Google Workspace + Shared Drive** : si l'organisation dispose d'un Shared
  Drive, le compte de service peut y uploader des fichiers normalement (il
  suffit de cibler ce Drive comme parent du fichier).
- **Délégation OAuth utilisateur** : utiliser des credentials OAuth liés à un
  compte utilisateur réel (qui dispose d'un quota de stockage) pour les appels
  à l'API Drive, via un flow d'autorisation effectué une fois (`token.json`
  mis en cache).
- **Stockage alternatif** : héberger les images sur un autre service de
  stockage (S3, Cloudinary, etc.) et insérer l'URL publique correspondante dans
  le Sheet.
