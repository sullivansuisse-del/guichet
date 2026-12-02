import logging
import os
from typing import Literal

from pydantic import BaseModel, Field

from events import DecisionLLM
from simulation import DEPOT, executer, publier

logger = logging.getLogger(__name__)
MODELE = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
PROFILS = [
    "boulangère dont toute la trésorerie est à la Caisse et qui doit payer ses fournisseurs vendredi",
    "retraité fidèle à la Caisse depuis 40 ans, confiant mais facilement anxieux",
    "jeune entrepreneur connecté qui lit les réseaux sociaux et réagit vite",
    "commerçant prudent qui garde toujours une partie de ses économies chez lui",
]


class ReponseAgent(BaseModel):
    croyance_chute: float = Field(ge=0, le=1)
    anticipation_autres: float = Field(ge=0, le=1)
    justification: str = Field(min_length=1, max_length=500)
    action: Literal["retirer", "garder"]


class DeposantLLM:
    def __init__(self, idx, agence):
        self.idx, self.agence = idx, agence
        self.nom = f"llm{idx}"
        self.profil = PROFILS[idx % len(PROFILS)]
        self.depot = DEPOT
        self.rumeur = False
        self.memoire = []
        self.incidents = 0

    def decider(self, t, taux_panique):
        if self.depot <= 0:
            return 0
        if not self.rumeur and taux_panique == 0 and not self.memoire:
            return 0
        observation = f"Jour {t}. "
        if self.rumeur:
            observation += "Tu as entendu dire que la Caisse a prêté une grosse somme à un client en difficulté. "
        observation += f"Lors du tour précédent, {round(taux_panique * 100)} % des déposants ont effectué un retrait."
        self.memoire = (self.memoire + [observation])[-3:]
        system = (
            f"Tu es un {self.profil}. Tu as ton épargne déposée à la Caisse. "
            "Si la Caisse s'effondre, les déposants qui n'ont pas retiré leur argent à temps risquent de le perdre ; "
            "ceux qui retirent en premier sont payés dans la limite des réserves disponibles. "
            "Retirer te protège mais peut contribuer à la panique ; garder te fait courir le risque de perdre ton épargne. "
            "Décide de ce qui protège le mieux ton épargne. Réponds uniquement en JSON avec croyance_chute et "
            "anticipation_autres (nombres entre 0 et 1), justification (une phrase) et action (retirer ou garder)."
        )
        try:
            import ollama
            response = ollama.chat(model=MODELE, format="json",
                options={"temperature": 0.8, "num_predict": 150},
                messages=[{"role": "system", "content": system},
                          {"role": "user", "content": "\n".join(self.memoire)}])
            decision = ReponseAgent.model_validate_json(response["message"]["content"])
        except Exception:
            self.incidents += 1
            logger.exception("Erreur Ollama ou réponse invalide pour %s au tour %s", self.nom, t)
            return 0

        # Une panne Kafka doit interrompre la simulation, pas modifier silencieusement
        # le comportement économique de l'agent.
        publier("decisions", DecisionLLM(temps_sim=t, run_id=self.run, config=self.config,
            agent=self.nom, croyance_chute=decision.croyance_chute,
            anticipation_autres=decision.anticipation_autres, action=decision.action,
            justification=decision.justification))
        return self.depot if decision.action == "retirer" else 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    executer("llm_v2", lambda i, agence, rng: DeposantLLM(i, agence))
