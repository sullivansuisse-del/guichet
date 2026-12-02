import json
import sys
import types
import unittest
from unittest.mock import patch

import simulation
from simulation import DeposantRegles
from simulation_llm import DeposantLLM


class FakeProducer:
    def __init__(self):
        self.messages = []

    def produce(self, topic, value, on_delivery=None):
        self.messages.append((topic, value))

    def poll(self, timeout):
        return 0

    def flush(self, timeout):
        return 0


class TestSimulation(unittest.TestCase):
    def tearDown(self):
        simulation._producer = None

    def test_execution_regles_publie_des_evenements(self):
        fake = FakeProducer()
        simulation._producer = fake
        result = simulation.executer(
            "test", lambda i, agence, rng: DeposantRegles(i, agence, rng), n_runs=1
        )
        self.assertEqual(len(result), 1)
        self.assertTrue(fake.messages)
        self.assertTrue(all(topic in {"retraits", "etat_caisse"} for topic, _ in fake.messages))
        for _, payload in fake.messages:
            json.loads(payload.decode("utf-8"))

    def test_agent_llm_valide_reponse_structuree(self):
        module = types.SimpleNamespace(chat=lambda **kwargs: {
            "message": {"content": json.dumps({
                "croyance_chute": 0.7,
                "anticipation_autres": 0.6,
                "justification": "La rumeur augmente le risque.",
                "action": "retirer",
            })}
        })
        agent = DeposantLLM(0, "centre")
        agent.run, agent.config, agent.rumeur = 0, "test", True
        published = []
        with patch.dict(sys.modules, {"ollama": module}), patch(
            "simulation_llm.publier", side_effect=lambda topic, event: published.append((topic, event))
        ):
            amount = agent.decider(1, 0.2)
        self.assertEqual(amount, agent.depot)
        self.assertEqual(len(published), 1)
        self.assertEqual(published[0][0], "decisions")
        self.assertEqual(agent.incidents, 0)

    def test_agent_llm_rejette_reponse_invalide(self):
        module = types.SimpleNamespace(chat=lambda **kwargs: {
            "message": {"content": '{"croyance_chute": 4, "anticipation_autres": 0.5, "justification": "x", "action": "retirer"}'}
        })
        agent = DeposantLLM(1, "centre")
        agent.run, agent.config, agent.rumeur = 0, "test", True
        with patch.dict(sys.modules, {"ollama": module}), patch("simulation_llm.publier"):
            self.assertEqual(agent.decider(1, 0.2), 0)
        self.assertEqual(agent.incidents, 1)


if __name__ == "__main__":
    unittest.main()
