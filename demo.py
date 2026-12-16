"""Mode démo : l'application tourne sans clé Groq ni compte Google.

Activé par DEMO_MODE=1. L'image n'est pas envoyée au modèle : on renvoie
toujours la même extraction fictive, et les notes « envoyées » restent en
mémoire au lieu d'être écrites dans un Google Sheet. Tout ce que l'interface
affiche dans ce mode est étiqueté « démo ».
"""

from datetime import datetime

DEMO_EXTRACTION = {
    "type_document": "restaurant",
    "fournisseur": "Le Petit Bistrot (exemple)",
    "date": "12/03/2026",
    "montant_ttc": 42.50,
    "tva": 3.86,
    "devise": "EUR",
    "description": "Déjeuner client (données fictives)",
    "confiance": "haute",
}


class DemoExpenseAgent:
    """Remplace ExpenseAgent : renvoie une extraction fictive, sans appel au modèle."""

    def extract_from_bytes(self, image_bytes: bytes, media_type: str) -> dict:
        return dict(DEMO_EXTRACTION)


class DemoSheetsClient:
    """Remplace GoogleSheetsClient : garde les lignes en mémoire."""

    def __init__(self):
        self.rows = []

    def upload_image(self, image_bytes: bytes, media_type: str):
        return None

    def append_expense(self, data: dict, image_url: str = None) -> bool:
        self.rows.append({"horodatage": datetime.now().strftime("%d/%m/%Y %H:%M:%S"), **data})
        return True
