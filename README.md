# Guichet — simulation de panique bancaire

Projet de simulation multi-agents d'une caisse bancaire. Il compare un comportement de déposants fondé sur des règles avec un comportement piloté par un modèle de langage local (Ollama). Les événements sont publiés dans Apache Kafka et peuvent être analysés ensuite.

## Contenu

- `caisse.py` : réserves, dépôts et retraits de la caisse.
- `events.py` : modèles Pydantic des événements.
- `simulation.py` : simulation de référence fondée sur des règles.
- `simulation_llm.py` : simulation avec agents LLM via Ollama.
- `analyse.py` : analyse des décisions LLM consommées depuis Kafka.
- `test_kafka.py` : test manuel de publication/consommation Kafka.
- `docker-compose.yml` : Kafka et Kafka UI.

## Prérequis

- Python 3.10 ou supérieur.
- Docker avec le plugin Docker Compose.
- Ollama uniquement pour le scénario LLM.

## Installation

```bash
python -m venv .venv
# Windows PowerShell
.venv\\Scripts\\Activate.ps1
# macOS / Linux
source .venv/bin/activate
pip install -r requirements.txt
```

Démarrer Kafka et Kafka UI :

```bash
docker compose up -d
```

Kafka est exposé sur `localhost:9092` et Kafka UI sur [http://localhost:8080](http://localhost:8080).

## Exécution

Simulation avec règles :

```bash
python simulation.py
```

Simulation avec agents LLM (installer/démarrer Ollama puis récupérer le modèle) :

```bash
ollama pull llama3.2:3b
python simulation_llm.py
```

Analyse des décisions LLM après une simulation :

```bash
python analyse.py
```

Test manuel Kafka :

```bash
python test_kafka.py
```

## Configuration

Les paramètres de simulation (nombre d'agents, dépôt initial, taux de réserve, durée, fréquence des rumeurs et nombre d'exécutions) sont définis en constantes dans `simulation.py`. Le modèle Ollama est défini par `MODELE` dans `simulation_llm.py`.

## Notes

- Les scripts Python se connectent à Kafka sur `localhost:9092`.
- Les données sont publiées dans les topics `retraits`, `etat_caisse` et `decisions`.
- Le projet est livré ici comme code source ; les dépendances et services doivent être installés/démarrés localement.
- Le dossier `__pycache__` et les fichiers compilés Python ne sont pas versionnés.
