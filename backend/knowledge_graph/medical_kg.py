"""
Lightweight medical knowledge graph using NetworkX.

In the real app this would be Neo4j. The interface is kept thin so swapping
backends is mostly a matter of replacing the query functions below.

Node types: symptom, disease, specialist
Edge types: symptom_of (symptom -> disease), treated_by (disease -> specialist),
            refer_to (disease -> specialist), urgency_modifier (disease -> urgency_info)
"""

import networkx as nx
from dataclasses import dataclass


@dataclass
class KGNode:
    id: str
    label: str
    node_type: str  # "symptom" | "disease" | "specialist"
    icd10: str = ""
    urgency: str = ""  # for disease nodes: emergency/urgent/routine


@dataclass
class KGEdge:
    from_id: str
    to_id: str
    edge_type: str
    weight: float  # 0-1, rough probability / association strength


# ── Seed data ────────────────────────────────────────────────────────────────

NODES: list[KGNode] = [
    # symptoms
    KGNode("chest_pain", "Chest Pain", "symptom", "R07"),
    KGNode("shortness_of_breath", "Shortness of Breath", "symptom", "R06.0"),
    KGNode("palpitations", "Palpitations", "symptom", "R00.2"),
    KGNode("severe_headache", "Severe Headache", "symptom", "R51"),
    KGNode("headache", "Headache", "symptom", "R51"),
    KGNode("dizziness", "Dizziness", "symptom", "R42"),
    KGNode("fever", "Fever", "symptom", "R50.9"),
    KGNode("nausea", "Nausea", "symptom", "R11.0"),
    KGNode("vomiting", "Vomiting", "symptom", "R11.1"),
    KGNode("abdominal_pain", "Abdominal Pain", "symptom", "R10"),
    KGNode("back_pain", "Back Pain", "symptom", "M54"),
    KGNode("joint_pain", "Joint Pain", "symptom", "M25.5"),
    KGNode("fatigue", "Fatigue", "symptom", "R53"),
    KGNode("cough", "Cough", "symptom", "R05"),
    KGNode("wheezing", "Wheezing", "symptom", "R06.2"),
    KGNode("rash", "Rash", "symptom", "R21"),
    KGNode("numbness", "Numbness / Tingling", "symptom", "R20"),
    KGNode("weakness", "Weakness", "symptom", "R53.1"),
    KGNode("confusion", "Confusion", "symptom", "R41.3"),
    KGNode("swelling_legs", "Leg Swelling / Edema", "symptom", "R60"),
    KGNode("blood_urine", "Blood in Urine", "symptom", "R31"),
    KGNode("neck_stiffness", "Neck Stiffness", "symptom", "M43.6"),
    KGNode("loss_of_consciousness", "Loss of Consciousness", "symptom", "R55"),
    KGNode("difficulty_breathing", "Difficulty Breathing", "symptom", "R06.0"),
    KGNode("crushing_chest_pain", "Crushing Chest Pain", "symptom", "R07.9"),
    KGNode("jaw_pain", "Jaw / Arm Pain", "symptom", "R07"),
    KGNode("sweating", "Profuse Sweating", "symptom", "R61"),

    # diseases
    KGNode("myocardial_infarction", "Heart Attack (MI)", "disease", "I21", "emergency"),
    KGNode("unstable_angina", "Unstable Angina", "disease", "I20.0", "emergency"),
    KGNode("stable_angina", "Stable Angina", "disease", "I20.9", "urgent"),
    KGNode("heart_failure", "Heart Failure", "disease", "I50", "urgent"),
    KGNode("pulmonary_embolism", "Pulmonary Embolism", "disease", "I26", "emergency"),
    KGNode("aortic_dissection", "Aortic Dissection", "disease", "I71.0", "emergency"),
    KGNode("pneumonia", "Pneumonia", "disease", "J18.9", "urgent"),
    KGNode("asthma_attack", "Asthma Attack", "disease", "J45.901", "urgent"),
    KGNode("copd_exacerbation", "COPD Exacerbation", "disease", "J44.1", "urgent"),
    KGNode("stroke", "Stroke (CVA)", "disease", "I63", "emergency"),
    KGNode("tia", "TIA / Mini-Stroke", "disease", "G45.9", "emergency"),
    KGNode("meningitis", "Meningitis", "disease", "G03.9", "emergency"),
    KGNode("migraine", "Migraine", "disease", "G43", "routine"),
    KGNode("tension_headache", "Tension Headache", "disease", "G44.2", "routine"),
    KGNode("appendicitis", "Appendicitis", "disease", "K37", "emergency"),
    KGNode("pancreatitis", "Pancreatitis", "disease", "K85.9", "emergency"),
    KGNode("peptic_ulcer", "Peptic Ulcer", "disease", "K27", "urgent"),
    KGNode("ibs", "Irritable Bowel Syndrome", "disease", "K58", "routine"),
    KGNode("gerd", "GERD / Acid Reflux", "disease", "K21.0", "routine"),
    KGNode("kidney_stone", "Kidney Stone", "disease", "N20.0", "urgent"),
    KGNode("uti", "Urinary Tract Infection", "disease", "N39.0", "routine"),
    KGNode("anaphylaxis", "Anaphylaxis", "disease", "T78.2", "emergency"),
    KGNode("dvt", "Deep Vein Thrombosis", "disease", "I82.4", "urgent"),
    KGNode("hypertensive_crisis", "Hypertensive Crisis", "disease", "I16.1", "emergency"),
    KGNode("sepsis", "Sepsis", "disease", "A41.9", "emergency"),

    # specialists
    KGNode("emergency_medicine", "Emergency Medicine / ER", "specialist"),
    KGNode("cardiology", "Cardiology", "specialist"),
    KGNode("pulmonology", "Pulmonology", "specialist"),
    KGNode("gastroenterology", "Gastroenterology", "specialist"),
    KGNode("neurology", "Neurology", "specialist"),
    KGNode("urology", "Urology", "specialist"),
    KGNode("general_practice", "General Practice / Primary Care", "specialist"),
    KGNode("dermatology", "Dermatology", "specialist"),
    KGNode("infectious_disease", "Infectious Disease", "specialist"),
    KGNode("vascular_surgery", "Vascular Surgery", "specialist"),
]

EDGES: list[KGEdge] = [
    # Cardiac
    KGEdge("chest_pain", "myocardial_infarction", "symptom_of", 0.35),
    KGEdge("crushing_chest_pain", "myocardial_infarction", "symptom_of", 0.75),
    KGEdge("jaw_pain", "myocardial_infarction", "symptom_of", 0.55),
    KGEdge("sweating", "myocardial_infarction", "symptom_of", 0.45),
    KGEdge("shortness_of_breath", "myocardial_infarction", "symptom_of", 0.4),
    KGEdge("chest_pain", "unstable_angina", "symptom_of", 0.4),
    KGEdge("chest_pain", "stable_angina", "symptom_of", 0.3),
    KGEdge("chest_pain", "aortic_dissection", "symptom_of", 0.15),
    KGEdge("palpitations", "heart_failure", "symptom_of", 0.3),
    KGEdge("swelling_legs", "heart_failure", "symptom_of", 0.6),
    KGEdge("shortness_of_breath", "heart_failure", "symptom_of", 0.45),
    KGEdge("shortness_of_breath", "pulmonary_embolism", "symptom_of", 0.5),
    KGEdge("chest_pain", "pulmonary_embolism", "symptom_of", 0.35),
    KGEdge("myocardial_infarction", "emergency_medicine", "refer_to", 1.0),
    KGEdge("myocardial_infarction", "cardiology", "refer_to", 0.9),
    KGEdge("unstable_angina", "emergency_medicine", "refer_to", 1.0),
    KGEdge("stable_angina", "cardiology", "refer_to", 0.9),
    KGEdge("heart_failure", "cardiology", "refer_to", 0.8),
    KGEdge("pulmonary_embolism", "emergency_medicine", "refer_to", 1.0),
    KGEdge("aortic_dissection", "emergency_medicine", "refer_to", 1.0),
    KGEdge("aortic_dissection", "vascular_surgery", "refer_to", 0.9),

    # Neurological
    KGEdge("severe_headache", "stroke", "symptom_of", 0.2),
    KGEdge("severe_headache", "meningitis", "symptom_of", 0.25),
    KGEdge("severe_headache", "hypertensive_crisis", "symptom_of", 0.2),
    KGEdge("headache", "migraine", "symptom_of", 0.55),
    KGEdge("headache", "tension_headache", "symptom_of", 0.6),
    KGEdge("neck_stiffness", "meningitis", "symptom_of", 0.7),
    KGEdge("fever", "meningitis", "symptom_of", 0.3),
    KGEdge("confusion", "stroke", "symptom_of", 0.4),
    KGEdge("weakness", "stroke", "symptom_of", 0.45),
    KGEdge("numbness", "stroke", "symptom_of", 0.4),
    KGEdge("numbness", "tia", "symptom_of", 0.35),
    KGEdge("dizziness", "tia", "symptom_of", 0.2),
    KGEdge("loss_of_consciousness", "stroke", "symptom_of", 0.35),
    KGEdge("stroke", "emergency_medicine", "refer_to", 1.0),
    KGEdge("stroke", "neurology", "refer_to", 0.95),
    KGEdge("tia", "emergency_medicine", "refer_to", 1.0),
    KGEdge("meningitis", "emergency_medicine", "refer_to", 1.0),
    KGEdge("migraine", "neurology", "refer_to", 0.7),
    KGEdge("migraine", "general_practice", "refer_to", 0.5),
    KGEdge("tension_headache", "general_practice", "refer_to", 0.8),

    # Respiratory
    KGEdge("shortness_of_breath", "asthma_attack", "symptom_of", 0.45),
    KGEdge("wheezing", "asthma_attack", "symptom_of", 0.75),
    KGEdge("cough", "pneumonia", "symptom_of", 0.4),
    KGEdge("fever", "pneumonia", "symptom_of", 0.45),
    KGEdge("shortness_of_breath", "pneumonia", "symptom_of", 0.5),
    KGEdge("wheezing", "copd_exacerbation", "symptom_of", 0.55),
    KGEdge("asthma_attack", "emergency_medicine", "refer_to", 0.8),
    KGEdge("asthma_attack", "pulmonology", "refer_to", 0.7),
    KGEdge("pneumonia", "pulmonology", "refer_to", 0.7),
    KGEdge("pneumonia", "general_practice", "refer_to", 0.6),
    KGEdge("copd_exacerbation", "pulmonology", "refer_to", 0.8),

    # GI
    KGEdge("abdominal_pain", "appendicitis", "symptom_of", 0.25),
    KGEdge("fever", "appendicitis", "symptom_of", 0.3),
    KGEdge("nausea", "appendicitis", "symptom_of", 0.3),
    KGEdge("abdominal_pain", "pancreatitis", "symptom_of", 0.2),
    KGEdge("nausea", "pancreatitis", "symptom_of", 0.35),
    KGEdge("vomiting", "pancreatitis", "symptom_of", 0.35),
    KGEdge("abdominal_pain", "peptic_ulcer", "symptom_of", 0.3),
    KGEdge("nausea", "gerd", "symptom_of", 0.35),
    KGEdge("abdominal_pain", "ibs", "symptom_of", 0.3),
    KGEdge("appendicitis", "emergency_medicine", "refer_to", 1.0),
    KGEdge("pancreatitis", "emergency_medicine", "refer_to", 0.9),
    KGEdge("pancreatitis", "gastroenterology", "refer_to", 0.7),
    KGEdge("peptic_ulcer", "gastroenterology", "refer_to", 0.8),
    KGEdge("gerd", "gastroenterology", "refer_to", 0.5),
    KGEdge("gerd", "general_practice", "refer_to", 0.7),

    # Urological
    KGEdge("blood_urine", "kidney_stone", "symptom_of", 0.5),
    KGEdge("back_pain", "kidney_stone", "symptom_of", 0.25),
    KGEdge("blood_urine", "uti", "symptom_of", 0.5),
    KGEdge("fever", "uti", "symptom_of", 0.3),
    KGEdge("kidney_stone", "emergency_medicine", "refer_to", 0.7),
    KGEdge("kidney_stone", "urology", "refer_to", 0.8),
    KGEdge("uti", "general_practice", "refer_to", 0.9),

    # Vascular
    KGEdge("swelling_legs", "dvt", "symptom_of", 0.45),
    KGEdge("dvt", "emergency_medicine", "refer_to", 0.85),
    KGEdge("dvt", "vascular_surgery", "refer_to", 0.6),

    # Sepsis / Anaphylaxis
    KGEdge("fever", "sepsis", "symptom_of", 0.2),
    KGEdge("confusion", "sepsis", "symptom_of", 0.3),
    KGEdge("rash", "anaphylaxis", "symptom_of", 0.4),
    KGEdge("difficulty_breathing", "anaphylaxis", "symptom_of", 0.6),
    KGEdge("sepsis", "emergency_medicine", "refer_to", 1.0),
    KGEdge("anaphylaxis", "emergency_medicine", "refer_to", 1.0),
]


class MedicalKG:
    def __init__(self) -> None:
        self.g: nx.DiGraph = nx.DiGraph()
        self._build()

    def _build(self) -> None:
        for node in NODES:
            self.g.add_node(node.id, **node.__dict__)
        for edge in EDGES:
            self.g.add_edge(edge.from_id, edge.to_id, **edge.__dict__)

    def find_related_diseases(
        self, symptom_terms: list[str], top_k: int = 5
    ) -> list[dict]:
        """
        Given free-text symptom names, find disease nodes with highest
        combined association weight. Fuzzy-matches node labels.
        """
        symptom_nodes = self._match_symptom_nodes(symptom_terms)
        disease_scores: dict[str, float] = {}

        for s_node in symptom_nodes:
            if s_node not in self.g:
                continue
            for neighbor in self.g.successors(s_node):
                node_data = self.g.nodes[neighbor]
                if node_data.get("node_type") == "disease":
                    edge_data = self.g[s_node][neighbor]
                    disease_scores[neighbor] = (
                        disease_scores.get(neighbor, 0.0) + edge_data.get("weight", 0.0)
                    )

        ranked = sorted(disease_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
        return [
            {
                "disease_id": d_id,
                "label": self.g.nodes[d_id]["label"],
                "urgency": self.g.nodes[d_id].get("urgency", "unknown"),
                "score": round(score, 3),
                "icd10": self.g.nodes[d_id].get("icd10", ""),
            }
            for d_id, score in ranked
        ]

    def get_specialist_recommendations(self, disease_ids: list[str]) -> list[dict]:
        seen: dict[str, float] = {}
        for d_id in disease_ids:
            if d_id not in self.g:
                continue
            for neighbor in self.g.successors(d_id):
                node_data = self.g.nodes[neighbor]
                if node_data.get("node_type") == "specialist":
                    edge_data = self.g[d_id][neighbor]
                    w = edge_data.get("weight", 0.0)
                    seen[neighbor] = max(seen.get(neighbor, 0.0), w)

        ranked = sorted(seen.items(), key=lambda x: x[1], reverse=True)[:3]
        return [
            {
                "specialist_id": s_id,
                "label": self.g.nodes[s_id]["label"],
                "urgency_weight": round(w, 3),
            }
            for s_id, w in ranked
        ]

    def get_subgraph_for_display(self, symptom_terms: list[str]) -> dict:
        """Returns nodes + edges for the frontend graph visualizer."""
        symptom_nodes = self._match_symptom_nodes(symptom_terms)
        diseases = self.find_related_diseases(symptom_terms, top_k=4)
        disease_ids = [d["disease_id"] for d in diseases]
        specialists = self.get_specialist_recommendations(disease_ids)
        specialist_ids = [s["specialist_id"] for s in specialists]

        all_node_ids = symptom_nodes + disease_ids + specialist_ids
        nodes = []
        edges = []

        for n_id in all_node_ids:
            if n_id in self.g:
                nd = self.g.nodes[n_id]
                nodes.append({"id": n_id, "label": nd.get("label", n_id), "type": nd.get("node_type", "")})

        for u, v in self.g.edges():
            if u in all_node_ids and v in all_node_ids:
                ed = self.g[u][v]
                edges.append({"from": u, "to": v, "type": ed.get("edge_type", ""), "weight": ed.get("weight", 0)})

        return {"nodes": nodes, "edges": edges}

    def _match_symptom_nodes(self, terms: list[str]) -> list[str]:
        matched = []
        term_lower = [t.lower() for t in terms]
        for node_id, data in self.g.nodes(data=True):
            if data.get("node_type") != "symptom":
                continue
            label_lower = data.get("label", "").lower()
            if any(t in label_lower or label_lower in t or node_id in t for t in term_lower):
                matched.append(node_id)
        return matched


# module-level instance
_kg: MedicalKG | None = None


def get_kg() -> MedicalKG:
    global _kg
    if _kg is None:
        _kg = MedicalKG()
    return _kg
