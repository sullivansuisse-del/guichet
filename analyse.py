import argparse
import json
import logging
import time
import uuid
from collections import Counter, defaultdict

from confluent_kafka import Consumer

logger = logging.getLogger(__name__)


def analyser(bootstrap_servers="localhost:9092", config="llm_v2", delai_inactivite=10):
    consumer = Consumer({"bootstrap.servers": bootstrap_servers,
        "group.id": f"analyse-{uuid.uuid4()}", "auto.offset.reset": "earliest",
        "enable.auto.commit": False})
    decisions = []
    dernier_message = time.monotonic()
    try:
        consumer.subscribe(["decisions"])
        while time.monotonic() - dernier_message < delai_inactivite:
            message = consumer.poll(1.0)
            if message is None:
                continue
            if message.error():
                logger.warning("Erreur de lecture Kafka: %s", message.error())
                continue
            dernier_message = time.monotonic()
            try:
                event = json.loads(message.value().decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                logger.warning("Événement JSON invalide ignoré")
                continue
            if event.get("config") == config:
                decisions.append(event)
    finally:
        consumer.close()
    if not decisions:
        print(f"Aucune décision trouvée pour la configuration {config!r}.")
        return decisions
    actions = Counter(event.get("action", "inconnue") for event in decisions)
    print(len(decisions), "décisions", actions)
    print("croyance moyenne", round(sum(e["croyance_chute"] for e in decisions) / len(decisions), 3))
    print("anticipation moyenne", round(sum(e["anticipation_autres"] for e in decisions) / len(decisions), 3))
    par_profil = defaultdict(Counter)
    for event in decisions:
        agent = event.get("agent", "")
        try:
            profil = int(agent[3:]) % 4
        except (TypeError, ValueError):
            profil = "inconnu"
        par_profil[profil][event.get("action", "inconnue")] += 1
    print("par profil (0=boulangère, 1=retraité, 2=entrepreneur, 3=commerçant):", dict(par_profil))
    incoherentes = sum(e.get("croyance_chute", 0) >= 0.8 and e.get("action") == "garder" for e in decisions)
    print("incohérentes (croyance>=0.8 mais garder):", incoherentes, "/", len(decisions))
    for event in sorted(decisions, key=lambda e: e.get("croyance_chute", 0), reverse=True)[:5]:
        print(event.get("croyance_chute"), event.get("action"), "|", event.get("justification", ""))
    return decisions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyse des décisions des agents LLM")
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--config", default="llm_v2")
    parser.add_argument("--idle-timeout", type=int, default=10)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    analyser(args.bootstrap_servers, args.config, args.idle_timeout)
