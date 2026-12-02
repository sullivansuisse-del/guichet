import math


class Caisse:
    """Modèle simplifié d'une caisse bancaire à réserves fractionnaires."""

    def __init__(self, depots_total: float = 1_000_000, taux_reserve: float = 0.25):
        if not math.isfinite(depots_total) or depots_total < 0:
            raise ValueError("depots_total doit être un nombre fini positif ou nul")
        if not math.isfinite(taux_reserve) or not 0 <= taux_reserve <= 1:
            raise ValueError("taux_reserve doit être compris entre 0 et 1")
        self.depots = float(depots_total)
        self.reserves = self.depots * taux_reserve
        self.retraits_cumules = 0.0

    @property
    def effondree(self) -> bool:
        return self.reserves <= 0

    def retirer(self, montant: float) -> float:
        """Verse au maximum les réserves disponibles et retourne le montant versé."""
        if not math.isfinite(montant) or montant < 0:
            raise ValueError("montant doit être un nombre fini positif ou nul")
        verse = min(float(montant), self.reserves)
        self.reserves -= verse
        self.depots -= verse
        self.retraits_cumules += verse
        return verse
