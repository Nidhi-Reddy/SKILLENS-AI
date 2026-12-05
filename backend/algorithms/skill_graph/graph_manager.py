import networkx as nx
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.database.models import SkillNodeDB, SkillEdgeDB
from backend.models.schemas import SkillNodeSchema, SkillEdgeSchema

class SkillGraphManager:
    """Directed Weighted Skill Graph Manager backed by NetworkX and persistent DB."""

    def __init__(self, db_session: Optional[Session] = None):
        self.graph = nx.DiGraph()
        self.db = db_session
        if self.db:
            self.load_from_db()

    def add_node(self, node_id: str, name: str, category: str, node_type: str = "SKILL", description: str = "") -> SkillNodeSchema:
        node_id = node_id.strip()
        self.graph.add_node(
            node_id,
            name=name,
            category=category,
            node_type=node_type,
            description=description
        )
        
        if self.db:
            db_node = self.db.query(SkillNodeDB).filter(SkillNodeDB.id == node_id).first()
            if not db_node:
                db_node = SkillNodeDB(
                    id=node_id,
                    name=name,
                    category=category,
                    node_type=node_type,
                    description=description
                )
                self.db.add(db_node)
                self.db.commit()
                
        return SkillNodeSchema(id=node_id, name=name, category=category, node_type=node_type, description=description)

    def add_edge(self, source_id: str, target_id: str, edge_type: str = "REQUIRES", weight: float = 1.0) -> SkillEdgeSchema:
        source_id = source_id.strip()
        target_id = target_id.strip()
        
        if source_id not in self.graph:
            self.add_node(source_id, source_id, "General", "SKILL")
        if target_id not in self.graph:
            self.add_node(target_id, target_id, "General", "SKILL")

        self.graph.add_edge(source_id, target_id, edge_type=edge_type, weight=weight)
        
        if self.db:
            db_edge = self.db.query(SkillEdgeDB).filter(
                SkillEdgeDB.source_id == source_id,
                SkillEdgeDB.target_id == target_id,
                SkillEdgeDB.edge_type == edge_type
            ).first()
            if not db_edge:
                db_edge = SkillEdgeDB(
                    source_id=source_id,
                    target_id=target_id,
                    edge_type=edge_type,
                    weight=weight
                )
                self.db.add(db_edge)
                self.db.commit()
                
        return SkillEdgeSchema(source_id=source_id, target_id=target_id, edge_type=edge_type, weight=weight)

    def load_from_db(self):
        if not self.db: return
        nodes = self.db.query(SkillNodeDB).all()
        for n in nodes:
            self.graph.add_node(
                n.id,
                name=n.name,
                category=n.category,
                node_type=n.node_type,
                description=n.description or ""
            )
        edges = self.db.query(SkillEdgeDB).all()
        for e in edges:
            self.graph.add_edge(
                e.source_id,
                e.target_id,
                edge_type=e.edge_type,
                weight=e.weight
            )

    def get_neighbors(self, node_id: str, radius: int = 1) -> List[Dict[str, Any]]:
        if node_id not in self.graph:
            return []
        
        nodes_at_radius = nx.single_source_shortest_path_length(self.graph.to_undirected(), node_id, cutoff=radius)
        results = []
        for n, dist in nodes_at_radius.items():
            if n == node_id: continue
            data = self.graph.nodes[n]
            # Edge data
            edge_data = {}
            if self.graph.has_edge(node_id, n):
                edge_data = self.graph.get_edge_data(node_id, n)
            elif self.graph.has_edge(n, node_id):
                edge_data = self.graph.get_edge_data(n, node_id)
                
            results.append({
                "node_id": n,
                "name": data.get("name", n),
                "category": data.get("category", "General"),
                "node_type": data.get("node_type", "SKILL"),
                "distance": dist,
                "edge_type": edge_data.get("edge_type", "RELATED_TO"),
                "weight": edge_data.get("weight", 1.0)
            })
        return results

    def find_paths(self, source_id: str, target_id: str) -> List[List[str]]:
        if source_id not in self.graph or target_id not in self.graph:
            return []
        try:
            paths = list(nx.all_shortest_paths(self.graph.to_undirected(), source_id, target_id))
            return paths
        except nx.NetworkXNoPath:
            return []

    def get_related_skills(self, skill_name: str) -> List[str]:
        neighbors = self.get_neighbors(skill_name, radius=1)
        return [n["name"] for n in neighbors]

    def get_prerequisites(self, skill_name: str) -> List[str]:
        prereqs = []
        if skill_name not in self.graph:
            return prereqs
        for u, v, data in self.graph.in_edges(skill_name, data=True):
            if data.get("edge_type") in ["PREREQUISITE_OF", "REQUIRES", "SUBSKILL_OF"]:
                prereqs.append(u)
        return prereqs

    def get_all_nodes(self) -> List[Dict[str, Any]]:
        res = []
        for n, d in self.graph.nodes(data=True):
            res.append({
                "id": n,
                "name": d.get("name", n),
                "category": d.get("category", "General"),
                "node_type": d.get("node_type", "SKILL"),
                "description": d.get("description", "")
            })
        return res

    def get_all_edges(self) -> List[Dict[str, Any]]:
        res = []
        for u, v, d in self.graph.edges(data=True):
            res.append({
                "source": u,
                "target": v,
                "edge_type": d.get("edge_type", "RELATED_TO"),
                "weight": d.get("weight", 1.0)
            })
        return res
