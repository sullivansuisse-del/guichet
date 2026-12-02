import logging
import os
import random
import time

from caisse import Caisse
from events import EtatCaisse, Retrait

logger = logging.getLogger(__name__)
N_AGENTS = 20
DEPOT = 10_000
TAUX_RESERVE = 0.25
T_MAX = 15
T_RUMEUR = 3
P_RUMEUR = 0.15
N_RUNS = 5
AGENCES = ["bourg", "marche", "zone_artisanale"]
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
_producer = None


def _get_producer():
    """Crée le producteur uniquement au premier événement publié."""
    global _producer
    if _producer is None:
        try:
            from confluent_kafka import Producer
        except ImportError as exc:
            raise RuntimeError("confluent-kafka absent : installez requirements.txt") from exc
        _producer = Producer({"bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS})
    return _producer


def _delivery_report(err, msg):
    if err is not None:
        logger.error("Échec de livraison Kafka pour %s: %s", msg.topic(), err)


def publier(topic, evt):
    producer = _get_producer()
    producer.produce(topic, evt.model_dump_json().encode("utf-8"), on_delivery=_delivery_report)
    producer.poll(0)


def vider_producteur():
    global _producer
    if _producer is not None:
        pending = _producer.flush(30)
        if pending:
            raise RuntimeError(f"{pending} message(s) Kafka non livrés après 30 secondes")


class DeposantRegles:
    def __init__(self, idx, agence, rng):
        self.idx, self.agence = idx, agence
        self.nom = f"d{idx}"
        self.depot = DEPOT
        self.rumeur = False
        self.seuil = rng.uniform(0.10, 0.40)

    def decider(self, t, taux_panique):
        if self.depot <= 0:
            return 0
        return self.depot if (self.rumeur or taux_panique > self.seuil) else 0


def executer(config, fabrique, n_runs=N_RUNS):
    if n_runs < 1:
        raise ValueError("n_runs doit être supérieur ou égal à 1")
    bilan = []
    for run in range(n_runs):
        debut = time.time()
        rng_ag = random.Random(100 + run)
        rng_seuils = random.Random(1000 + run)
        rng_ordre = random.Random(2000 + run)
        rng_rum = random.Random(3000 + run)
        caisse = Caisse(depots_total=N_AGENTS * DEPOT, taux_reserve=TAUX_RESERVE)
        agents = []
        for i in range(N_AGENTS):
            agent = fabrique(i, rng_ag.choice(AGENCES), rng_seuils)
            agent.run, agent.config = run, config
            agents.append(agent)
        entendent = {i for i in range(N_AGENTS) if rng_rum.random() < P_RUMEUR}
        taux_panique = 0.0
        t_eff = None
        for t in range(T_MAX):
            if t == T_RUMEUR:
                for agent in agents:
                    agent.rumeur = agent.idx in entendent
            nb_retraits = 0
            ordre = agents[:]
            rng_ordre.shuffle(ordre)
            for agent in ordre:
                if caisse.effondree:
                    break
                montant = agent.decider(t, taux_panique)
                if montant:
                    verse = caisse.retirer(montant)
                    agent.depot -= verse
                    nb_retraits += 1
                    if verse > 0:
                        publier("retraits", Retrait(temps_sim=t, run_id=run, config=config,
                            agent=agent.nom, agence=agent.agence, montant=verse))
            taux_panique = nb_retraits / N_AGENTS
            publier("etat_caisse", EtatCaisse(temps_sim=t, run_id=run, config=config,
                reserves=caisse.reserves, retraits_cumules=caisse.retraits_cumules))
            if caisse.effondree:
                t_eff = t
                break
        incidents = sum(getattr(agent, "incidents", 0) for agent in agents)
        duree = time.time() - debut
        etat = f"effondrement à t={t_eff}" if t_eff is not None else "tient"
        print(f"[{config}] run {run}: {etat} | retraits cumulés={caisse.retraits_cumules:.0f} "
              f"| incidents={incidents} | {duree:.1f}s")
        bilan.append(t_eff)
    vider_producteur()
    nb_effondrements = sum(value is not None for value in bilan)
    print(f"[{config}] BILAN : {nb_effondrements}/{n_runs} runs avec effondrement")
    return bilan


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    executer("regles", lambda i, agence, rng: DeposantRegles(i, agence, rng))
