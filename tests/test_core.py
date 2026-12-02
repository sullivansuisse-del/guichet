import random
import unittest
from pydantic import ValidationError

from caisse import Caisse
from events import DecisionLLM, EtatCaisse, Retrait
from simulation import DeposantRegles


class TestCaisse(unittest.TestCase):
    def test_retrait_normal(self):
        caisse = Caisse(1000, 0.25)
        self.assertEqual(caisse.retirer(100), 100)
        self.assertEqual(caisse.reserves, 150)
        self.assertEqual(caisse.depots, 900)

    def test_retrait_limite_aux_reserves(self):
        caisse = Caisse(1000, 0.25)
        self.assertEqual(caisse.retirer(500), 250)
        self.assertTrue(caisse.effondree)

    def test_refuse_montant_negatif(self):
        with self.assertRaises(ValueError):
            Caisse().retirer(-1)

    def test_refuse_taux_reserve_invalide(self):
        with self.assertRaises(ValueError):
            Caisse(1000, 1.1)


class TestEvents(unittest.TestCase):
    def test_retrait_valide(self):
        event = Retrait(temps_sim=0, agent="a1", agence="centre", montant=10)
        self.assertEqual(event.montant, 10)

    def test_decision_refuse_probabilite_hors_intervalle(self):
        with self.assertRaises(ValidationError):
            DecisionLLM(temps_sim=0, agent="llm0", croyance_chute=1.5,
                        anticipation_autres=0.2, action="garder", justification="test")

    def test_evenement_caisse_refuse_reserve_negative(self):
        with self.assertRaises(ValidationError):
            EtatCaisse(temps_sim=0, reserves=-1, retraits_cumules=0)


class TestAgentRegles(unittest.TestCase):
    def test_agent_ne_retire_pas_sans_rumeur_ni_panique(self):
        agent = DeposantRegles(0, "centre", random.Random(1))
        self.assertEqual(agent.decider(0, 0), 0)


if __name__ == "__main__":
    unittest.main()
