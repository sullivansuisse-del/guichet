# Guichet — simulation de panique bancaire

Projet pédagogique de simulation multi-agents d'une caisse bancaire. Il compare un comportement de déposants fondé sur des règles avec un comportement piloté par un modèle de langage local via Ollama. Les événements sont publiés dans Apache Kafka et peuvent être analysés ensuite.

> **Limite du modèle :** il s'agit d'une simulation simplifiée, pas d'un modèle bancaire réglementaire ni d'un outil de prévision financière. Les réserves disponibles représentent ici la capacité immédiate de paiement.

## Architecture

- `caisse.py` : réserves, dépôts et retraits, avec contrôles de cohérence.
- `events.py` : schémas Pydantic des événements Kafka.
- `simulation.py` : moteur commun et scénario de référence fondé sur des règles.
- `simulation_llm.py` : scénario avec agents LLM via Ollama.
- `analyse.py` : analyse des décisions LLM consommées depuis Kafka.
- `test_kafka.py` : test manuel de publication et consommation Kafka.
- `docker-compose.yml` : Kafka en mode KRaft et Kafka UI.

## Prérequis

- Python 3.10 ou supérieur.
- Docker avec le plugin Docker Compose.
- Ollama uniquement pour le scénario LLM.

## Installation

```bash
python -m venv .venv
```

Windows PowerShell :

```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux :

```bash
source .venv/bin/activate
```

Installer les dépendances :

```bash
python -m pip install -r requirements.txt
```

## Démarrer Kafka

```bash
docker compose up -d
docker compose ps
```

- Kafka : `localhost:9092`
- Kafka UI : http://localhost:8080

Les scripts utilisent `localhost:9092` par défaut. Pour changer l'adresse :

```powershell
$env:KAFKA_BOOTSTRAP_SERVERS = "localhost:9092"
```

```bash
export KAFKA_BOOTSTRAP_SERVERS="localhost:9092"
```

## Exécution

Scénario fondé sur des règles :

```bash
python simulation.py
```

Scénario LLM (démarrer Ollama et télécharger le modèle) :

```bash
ollama pull llama3.2:3b
python simulation_llm.py
```

Changer de modèle via `OLLAMA_MODEL`.

Analyser les décisions LLM après la simulation :

```bash
python analyse.py
python analyse.py --config llm_v2 --idle-timeout 15
```

Test manuel Kafka :

```bash
python test_kafka.py
```

## Événements Kafka

- `retraits` : retraits effectivement versés.
- `etat_caisse` : état des réserves à chaque tour.
- `decisions` : décisions des agents LLM.

Chaque événement comprend une version de schéma, le tour simulé, l'identifiant d'exécution, la configuration et un horodatage réel.

## Tests automatisés

Les tests unitaires ne nécessitent ni Kafka ni Ollama :

```bash
python -m unittest discover -s tests -v
```

## Limites connues

- La simulation ne modélise ni prêts, ni actifs illiquides, ni intervention d'une banque centrale, ni assurance des dépôts.
- Les rumeurs sont distribuées à un groupe d'agents au tour configuré ; leur propagation sociale n'est pas encore simulée.
- Les agents LLM sont probabilistes et leurs sorties structurées sont validées avant publication.
- Le scénario LLM dépend d'un serveur Ollama local et du modèle demandé.
