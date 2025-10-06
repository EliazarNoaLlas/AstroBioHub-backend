"""
AstroBioHubb Search Client - Interfaz Gráfica Completa
Implementación profesional con PySide6 para búsqueda científica avanzada
"""

import sys
import json
import math
from typing import Optional, Dict, List
from datetime import datetime

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QSpinBox, QTextEdit,
    QTableWidget, QTableWidgetItem, QTabWidget, QGroupBox, QFormLayout,
    QScrollArea, QFrame, QSplitter, QMessageBox, QProgressBar,
    QHeaderView, QCheckBox, QFileDialog, QGraphicsView, QGraphicsScene,
    QGraphicsEllipseItem, QGraphicsLineItem, QGraphicsTextItem, QSlider
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QRectF, QPointF
from PySide6.QtGui import QFont, QColor, QPalette, QIcon, QPen, QBrush, QPainter


# ============================================================================
# API CLIENT
# ============================================================================

class AstroBioHubbClient:
    """Cliente robusto para la API AstroBioHubb con manejo de errores"""

    def __init__(self, base_url: str = "http://localhost:8000", timeout: int = 30):
        self.base_url = base_url
        self.timeout = timeout
        self.session = self._create_session()

    def _create_session(self) -> requests.Session:
        """Crea sesión con retry logic y connection pooling"""
        session = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=0.3,
            status_forcelist=[500, 502, 503, 504]
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    def search_articles(
            self,
            query: str,
            mode: str = "semantic",
            limit: int = 10,
            offset: int = 0,
            filters: Optional[Dict] = None
    ) -> Dict:
        """Búsqueda de artículos con parámetros configurables"""
        url = f"{self.base_url}/api/v1/search/search/"
        payload = {
            "query": query,
            "mode": mode,
            "limit": limit,
            "offset": offset
        }

        if filters:
            payload["filters"] = filters

        try:
            response = self.session.post(
                url,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise Exception(f"Error en búsqueda: {str(e)}")

    def generate_overview(
            self,
            query: str,
            limit: int = 10
    ) -> Dict:
        """Genera overview académico usando IA"""
        url = f"{self.base_url}/api/v1/search/search/overview"
        payload = {
            "query": query,
            "mode": "academic",
            "limit": limit
        }

        try:
            response = self.session.post(
                url,
                json=payload,
                timeout=60  # Más tiempo para generación con IA
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise Exception(f"Error generando overview: {str(e)}")


# ============================================================================
# WORKER THREADS
# ============================================================================

class SearchWorker(QThread):
    """Thread worker para búsquedas sin bloquear UI"""
    finished = Signal(dict)
    error = Signal(str)

    def __init__(self, client: AstroBioHubbClient, query: str, mode: str,
                 limit: int, offset: int, filters: Optional[Dict] = None):
        super().__init__()
        self.client = client
        self.query = query
        self.mode = mode
        self.limit = limit
        self.offset = offset
        self.filters = filters

    def run(self):
        try:
            results = self.client.search_articles(
                self.query, self.mode, self.limit, self.offset, self.filters
            )
            self.finished.emit(results)
        except Exception as e:
            self.error.emit(str(e))


class OverviewWorker(QThread):
    """Thread worker para generación de overviews"""
    finished = Signal(dict)
    error = Signal(str)

    def __init__(self, client: AstroBioHubbClient, query: str, limit: int):
        super().__init__()
        self.client = client
        self.query = query
        self.limit = limit

    def run(self):
        try:
            overview = self.client.generate_overview(self.query, self.limit)
            self.finished.emit(overview)
        except Exception as e:
            self.error.emit(str(e))


# ============================================================================
# GRAFO DE CONOCIMIENTO
# ============================================================================

class KnowledgeGraphNode(QGraphicsEllipseItem):
    """Nodo del grafo de conocimiento"""
    
    def __init__(self, node_id: str, label: str, node_type: str, x: float, y: float):
        super().__init__(x, y, 60, 60)
        self.node_id = node_id
        self.label = label
        self.node_type = node_type
        self.setFlag(QGraphicsEllipseItem.ItemIsMovable, True)
        self.setFlag(QGraphicsEllipseItem.ItemIsSelectable, True)
        self.setup_appearance()
        
    def setup_appearance(self):
        """Configura la apariencia del nodo según su tipo"""
        if self.node_type == "article":
            self.setBrush(QBrush(QColor(139, 92, 246, 200)))  # Púrpura para artículos
            self.setPen(QPen(QColor(139, 92, 246, 255), 2))
        elif self.node_type == "organism":
            self.setBrush(QBrush(QColor(34, 197, 94, 200)))   # Verde para organismos
            self.setPen(QPen(QColor(34, 197, 94, 255), 2))
        elif self.node_type == "concept":
            self.setBrush(QBrush(QColor(236, 72, 153, 200)))  # Rosa para conceptos
            self.setPen(QPen(QColor(236, 72, 153, 255), 2))
        elif self.node_type == "author":
            self.setBrush(QBrush(QColor(59, 130, 246, 200)))  # Azul para autores
            self.setPen(QPen(QColor(59, 130, 246, 255), 2))
        elif self.node_type == "journal":
            self.setBrush(QBrush(QColor(245, 158, 11, 200)))  # Amarillo para revistas
            self.setPen(QPen(QColor(245, 158, 11, 255), 2))
        elif self.node_type == "reference":
            self.setBrush(QBrush(QColor(147, 51, 234, 200)))  # Púrpura oscuro para referencias
            self.setPen(QPen(QColor(147, 51, 234, 255), 2))
        else:
            self.setBrush(QBrush(QColor(156, 163, 175, 200)))  # Gris por defecto
            self.setPen(QPen(QColor(156, 163, 175, 255), 2))
    
    def mousePressEvent(self, event):
        """Maneja clics en el nodo"""
        super().mousePressEvent(event)
        if event.button() == Qt.LeftButton:
            self.setSelected(True)


class KnowledgeGraphEdge(QGraphicsLineItem):
    """Arista del grafo de conocimiento"""
    
    def __init__(self, start_node, end_node, relationship: str):
        super().__init__()
        self.start_node = start_node
        self.end_node = end_node
        self.relationship = relationship
        self.setup_appearance()
        
    def setup_appearance(self):
        """Configura la apariencia de la arista"""
        self.setPen(QPen(QColor(156, 163, 175, 150), 2))
        
    def update_position(self):
        """Actualiza la posición de la arista cuando se mueven los nodos"""
        if self.start_node and self.end_node:
            start_center = self.start_node.rect().center()
            end_center = self.end_node.rect().center()
            self.setLine(start_center.x(), start_center.y(), 
                        end_center.x(), end_center.y())


class KnowledgeGraphView(QGraphicsView):
    """Vista del grafo de conocimiento"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene()
        self.setScene(self.scene)
        self.setup_view()
        self.nodes = {}
        self.edges = []
        
    def setup_view(self):
        """Configura la vista del grafo"""
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setStyleSheet("""
            QGraphicsView {
                background-color: rgba(15, 23, 42, 0.8);
                border: 1px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
            }
        """)
        
    def add_node(self, node_id: str, label: str, node_type: str, x: float, y: float):
        """Agrega un nodo al grafo"""
        node = KnowledgeGraphNode(node_id, label, node_type, x, y)
        self.nodes[node_id] = node
        self.scene.addItem(node)
        
        # Agregar etiqueta de texto
        text_item = QGraphicsTextItem(label)
        text_item.setPos(x + 5, y + 20)
        text_item.setDefaultTextColor(QColor(255, 255, 255))
        text_item.setFont(QFont("Arial", 8))
        self.scene.addItem(text_item)
        
        return node
        
    def add_edge(self, start_id: str, end_id: str, relationship: str):
        """Agrega una arista entre dos nodos"""
        if start_id in self.nodes and end_id in self.nodes:
            start_node = self.nodes[start_id]
            end_node = self.nodes[end_id]
            edge = KnowledgeGraphEdge(start_node, end_node, relationship)
            self.edges.append(edge)
            self.scene.addItem(edge)
            edge.update_position()
            
    def clear_graph(self):
        """Limpia el grafo"""
        self.scene.clear()
        self.nodes.clear()
        self.edges.clear()
        
    def layout_graph(self):
        """Aplica un layout automático al grafo"""
        if not self.nodes:
            return
            
        # Layout circular simple
        import math
        center_x, center_y = 400, 300
        radius = 200
        node_count = len(self.nodes)
        
        for i, (node_id, node) in enumerate(self.nodes.items()):
            angle = 2 * math.pi * i / node_count
            x = center_x + radius * math.cos(angle) - 30
            y = center_y + radius * math.sin(angle) - 30
            node.setPos(x, y)
            
        # Actualizar posiciones de las aristas
        for edge in self.edges:
            edge.update_position()


class KnowledgeGraphWidget(QWidget):
    """Widget principal del grafo de conocimiento"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.current_data = None
        
    def setup_ui(self):
        """Configura la interfaz del widget"""
        layout = QVBoxLayout(self)
        
        # Panel de controles
        controls_panel = QGroupBox("Controles del Grafo")
        controls_panel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 2px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """)
        controls_layout = QHBoxLayout(controls_panel)
        
        # Botón generar grafo
        self.generate_button = QPushButton("🕸️ Generar Grafo")
        self.generate_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(139, 92, 246, 0.7);
                border: none;
                border-radius: 5px;
                padding: 10px 20px;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(139, 92, 246, 1);
            }
        """)
        self.generate_button.clicked.connect(self.generate_graph)
        
        # Botón generar grafo de artículo específico
        self.generate_article_button = QPushButton("📄 Grafo de Artículo")
        self.generate_article_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(34, 197, 94, 0.7);
                border: none;
                border-radius: 5px;
                padding: 10px 20px;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(34, 197, 94, 1);
            }
        """)
        self.generate_article_button.clicked.connect(self.generate_article_graph)
        
        # Botón generar grafo de referencias
        self.generate_references_button = QPushButton("🔗 Grafo de Referencias")
        self.generate_references_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(168, 85, 247, 0.7);
                border: none;
                border-radius: 5px;
                padding: 10px 20px;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(168, 85, 247, 1);
            }
        """)
        self.generate_references_button.clicked.connect(self.generate_references_graph)
        
        # Botón limpiar
        self.clear_button = QPushButton("🗑️ Limpiar")
        self.clear_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(239, 68, 68, 0.7);
                border: none;
                border-radius: 5px;
                padding: 10px 20px;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(239, 68, 68, 1);
            }
        """)
        self.clear_button.clicked.connect(self.clear_graph)
        
        # Slider de zoom
        zoom_label = QLabel("Zoom:")
        zoom_label.setStyleSheet("color: white;")
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(50, 200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.valueChanged.connect(self.on_zoom_changed)
        
        # Botón layout automático
        self.layout_button = QPushButton("🔄 Auto Layout")
        self.layout_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(34, 197, 94, 0.7);
                border: none;
                border-radius: 5px;
                padding: 10px 20px;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(34, 197, 94, 1);
            }
        """)
        self.layout_button.clicked.connect(self.auto_layout)
        
        controls_layout.addWidget(self.generate_button)
        controls_layout.addWidget(self.generate_article_button)
        controls_layout.addWidget(self.generate_references_button)
        controls_layout.addWidget(self.clear_button)
        controls_layout.addWidget(zoom_label)
        controls_layout.addWidget(self.zoom_slider)
        controls_layout.addWidget(self.layout_button)
        controls_layout.addStretch()
        
        layout.addWidget(controls_panel)
        
        # Vista del grafo
        self.graph_view = KnowledgeGraphView()
        layout.addWidget(self.graph_view)
        
        # Panel de información
        info_panel = QGroupBox("Información del Grafo")
        info_panel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 2px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """)
        info_layout = QVBoxLayout(info_panel)
        
        self.info_text = QTextEdit()
        self.info_text.setReadOnly(True)
        self.info_text.setMaximumHeight(100)
        self.info_text.setStyleSheet("""
            QTextEdit {
                background-color: rgba(0, 0, 0, 0.3);
                border: 1px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
                color: white;
                padding: 10px;
                font-size: 12px;
            }
        """)
        info_layout.addWidget(self.info_text)
        
        layout.addWidget(info_panel)
        
    def generate_graph(self):
        """Genera el grafo de conocimiento basado en los resultados actuales"""
        if not hasattr(self.parent(), 'current_results') or not self.parent().current_results:
            QMessageBox.warning(self, "Advertencia", "No hay resultados de búsqueda para generar el grafo")
            return
            
        self.graph_view.clear_graph()
        self.current_data = self.parent().current_results
        
        # Extraer entidades de los resultados
        articles = []
        organisms = set()
        concepts = set()
        authors = set()
        journals = set()
        
        for article in self.current_data:
            articles.append(article)
            
            # Extraer organismos
            article_organisms = article.get('organisms', [])
            for org in article_organisms:
                organisms.add(org)
                
            # Extraer conceptos/keywords
            keywords = article.get('keywords', [])
            for kw in keywords:
                concepts.add(kw)
            
            # Extraer autores
            article_authors = article.get('authors', [])
            for author in article_authors:
                authors.add(author)
            
            # Extraer revistas
            journal = article.get('journal', '')
            if journal:
                journals.add(journal)
        
        # Crear nodos con layout mejorado
        node_positions = {}
        
        # Nodo central (artículo principal si hay uno)
        center_x, center_y = 400, 300
        if articles:
            main_article = articles[0]
            node_id = "main_article"
            title = main_article.get('title', 'Artículo Principal')[:40] + "..."
            node = self.graph_view.add_node(node_id, title, "article", center_x, center_y)
            node_positions[node_id] = (center_x, center_y)
        
        # Nodos de artículos relacionados (círculo interno)
        for i, article in enumerate(articles[1:6]):  # Máximo 5 artículos adicionales
            angle = 2 * 3.14159 * i / 5
            x = center_x + 120 * math.cos(angle)
            y = center_y + 120 * math.sin(angle)
            
            node_id = f"article_{i+1}"
            title = article.get('title', f'Artículo {i+2}')[:30] + "..."
            node = self.graph_view.add_node(node_id, title, "article", x, y)
            node_positions[node_id] = (x, y)
        
        # Nodos de organismos (círculo medio)
        organism_list = list(organisms)[:8]
        for i, organism in enumerate(organism_list):
            angle = 2 * 3.14159 * i / len(organism_list)
            x = center_x + 200 * math.cos(angle)
            y = center_y + 200 * math.sin(angle)
            
            node_id = f"organism_{i}"
            node = self.graph_view.add_node(node_id, organism, "organism", x, y)
            node_positions[node_id] = (x, y)
        
        # Nodos de conceptos (círculo externo)
        concept_list = list(concepts)[:10]
        for i, concept in enumerate(concept_list):
            angle = 2 * 3.14159 * i / len(concept_list)
            x = center_x + 280 * math.cos(angle)
            y = center_y + 280 * math.sin(angle)
            
            node_id = f"concept_{i}"
            node = self.graph_view.add_node(node_id, concept, "concept", x, y)
            node_positions[node_id] = (x, y)
        
        # Nodos de autores (esquina superior)
        author_list = list(authors)[:4]
        for i, author in enumerate(author_list):
            x = 100 + i * 150
            y = 100
            node_id = f"author_{i}"
            node = self.graph_view.add_node(node_id, author, "author", x, y)
            node_positions[node_id] = (x, y)
        
        # Nodos de revistas (esquina inferior)
        journal_list = list(journals)[:3]
        for i, journal in enumerate(journal_list):
            x = 200 + i * 200
            y = 500
            node_id = f"journal_{i}"
            node = self.graph_view.add_node(node_id, journal, "journal", x, y)
            node_positions[node_id] = (x, y)
        
        # Crear conexiones
        for i, article in enumerate(articles[:6]):
            article_id = f"article_{i}" if i > 0 else "main_article"
            
            # Conectar con organismos relacionados
            article_organisms = article.get('organisms', [])
            for j, organism in enumerate(organism_list):
                if organism in article_organisms:
                    organism_id = f"organism_{j}"
                    self.graph_view.add_edge(article_id, organism_id, "studies")
            
            # Conectar con conceptos relacionados
            article_keywords = article.get('keywords', [])
            for j, concept in enumerate(concept_list):
                if concept in article_keywords:
                    concept_id = f"concept_{j}"
                    self.graph_view.add_edge(article_id, concept_id, "about")
            
            # Conectar con autores
            article_authors = article.get('authors', [])
            for j, author in enumerate(author_list):
                if author in article_authors:
                    author_id = f"author_{j}"
                    self.graph_view.add_edge(article_id, author_id, "authored_by")
            
            # Conectar con revista
            journal = article.get('journal', '')
            for j, journal_name in enumerate(journal_list):
                if journal_name == journal:
                    journal_id = f"journal_{j}"
                    self.graph_view.add_edge(article_id, journal_id, "published_in")
        
        # Actualizar información
        self.update_info(len(articles), len(organisms), len(concepts), len(authors), len(journals))
    
    def generate_article_graph(self):
        """Genera un grafo específico de un artículo individual"""
        if not hasattr(self.parent(), 'current_results') or not self.parent().current_results:
            QMessageBox.warning(self, "Advertencia", "No hay resultados de búsqueda para generar el grafo")
            return
        
        # Obtener el primer artículo como artículo principal
        main_article = self.parent().current_results[0]
        
        self.graph_view.clear_graph()
        self.current_data = [main_article]
        
        # Extraer entidades del artículo principal
        organisms = set(main_article.get('organisms', []))
        concepts = set(main_article.get('keywords', []))
        authors = set(main_article.get('authors', []))
        journal = main_article.get('journal', '')
        
        # Crear nodo central del artículo
        center_x, center_y = 400, 300
        node_id = "main_article"
        title = main_article.get('title', 'Artículo Principal')[:40] + "..."
        node = self.graph_view.add_node(node_id, title, "article", center_x, center_y)
        
        # Nodos de organismos (círculo interno)
        organism_list = list(organisms)[:6]
        for i, organism in enumerate(organism_list):
            angle = 2 * 3.14159 * i / len(organism_list)
            x = center_x + 150 * math.cos(angle)
            y = center_y + 150 * math.sin(angle)
            
            node_id = f"organism_{i}"
            node = self.graph_view.add_node(node_id, organism, "organism", x, y)
            self.graph_view.add_edge("main_article", node_id, "studies")
        
        # Nodos de conceptos (círculo medio)
        concept_list = list(concepts)[:8]
        for i, concept in enumerate(concept_list):
            angle = 2 * 3.14159 * i / len(concept_list)
            x = center_x + 220 * math.cos(angle)
            y = center_y + 220 * math.sin(angle)
            
            node_id = f"concept_{i}"
            node = self.graph_view.add_node(node_id, concept, "concept", x, y)
            self.graph_view.add_edge("main_article", node_id, "about")
        
        # Nodos de autores (esquina superior)
        author_list = list(authors)[:4]
        for i, author in enumerate(author_list):
            x = 100 + i * 150
            y = 100
            node_id = f"author_{i}"
            node = self.graph_view.add_node(node_id, author, "author", x, y)
            self.graph_view.add_edge("main_article", node_id, "authored_by")
        
        # Nodo de revista (esquina inferior)
        if journal:
            x = 400
            y = 500
            node_id = "journal"
            node = self.graph_view.add_node(node_id, journal, "journal", x, y)
            self.graph_view.add_edge("main_article", node_id, "published_in")
        
        # Actualizar información
        self.update_info(1, len(organisms), len(concepts), len(authors), 1 if journal else 0)
    
    def generate_references_graph(self):
        """Genera un grafo basado en las referencias del artículo"""
        # Referencias del artículo proporcionado
        references = [
            {
                "id": 1,
                "authors": ["Hang Ngoc Nguyen", "G. Marie Sharp", "Sarah Stahl-Rommel"],
                "title": "Microbial isolation and characterization from two flex lines from the urine processor assembly onboard the international space station",
                "organisms": ["Microorganisms"],
                "concepts": ["microbial isolation", "space station", "urine processor"],
                "year": "2024"
            },
            {
                "id": 2,
                "authors": ["Eric L Moyer", "Paula M Dumars", "Gwo-Shing Sun"],
                "title": "Evaluation of rodent spaceflight in the NASA animal enclosure module for an extended operational period (up to 35 days)",
                "organisms": ["Rodents"],
                "concepts": ["spaceflight", "NASA", "animal enclosure", "operational period"],
                "year": "2024"
            },
            {
                "id": 3,
                "authors": ["Jodi D. Stookey", "Prasanna K.R. Allu", "Dorothee Chabas"],
                "title": "Hypotheses about sub-optimal hydration in the weeks before coronavirus disease (COVID-19) as a risk factor for dying from COVID-19",
                "organisms": ["Humans"],
                "concepts": ["hydration", "COVID-19", "health", "risk factors"],
                "year": "2024"
            },
            {
                "id": 4,
                "authors": ["Ralf Moeller", "Marina Raguse", "Günther Reitz"],
                "title": "Resistance of Bacillus subtilis Spore DNA to Lethal Ionizing Radiation Damage Relies Primarily on Spore Core Components and DNA Repair, with Minor Effects of Oxygen Radical Detoxification",
                "organisms": ["Bacillus subtilis"],
                "concepts": ["DNA repair", "ionizing radiation", "spores", "DNA damage"],
                "year": "2024"
            },
            {
                "id": 5,
                "authors": ["Eric R. Schultz", "Karen L. Kelley", "Anna-Lisa Paul"],
                "title": "A method for preparing spaceflight RNAlater-fixed Arabidopsis thaliana (Brassicaceae) tissue for scanning electron microscopy",
                "organisms": ["Arabidopsis thaliana"],
                "concepts": ["spaceflight", "RNA", "electron microscopy", "plant tissue"],
                "year": "2024"
            },
            {
                "id": 6,
                "authors": ["Wayne L. Nicholson", "Kirill Krivushin", "David Gilichinsky"],
                "title": "Growth of Carnobacterium spp. from permafrost under low pressure, temperature, and anoxic atmosphere has implications for Earth microbes on Mars",
                "organisms": ["Carnobacterium"],
                "concepts": ["permafrost", "Mars", "low pressure", "anoxic atmosphere"],
                "year": "2024"
            },
            {
                "id": 7,
                "authors": ["Enrique Hurtado-Bautista", "Africa Islas-Robles", "Gabriel Moreno-Hagelsieb"],
                "title": "Thermal Plasticity and Evolutionary Constraints in Bacillus: Implications for Climate Change Adaptation",
                "organisms": ["Bacillus"],
                "concepts": ["thermal plasticity", "evolution", "climate change", "adaptation"],
                "year": "2024"
            },
            {
                "id": 8,
                "authors": ["V.L. Lozano", "C.E. Miranda", "A.L. Vinocur"],
                "title": "Turbidity matters: differential effect of a 2,4-D formulation on the structure of microbial communities from clear and turbid freshwater systems",
                "organisms": ["Microbial communities"],
                "concepts": ["turbidity", "freshwater", "microbial communities", "2,4-D"],
                "year": "2024"
            },
            {
                "id": 9,
                "authors": ["Junya Zhang", "Bárbara S. F. Müller", "Kevin N. Tyre"],
                "title": "Competitive Growth Assay of Mutagenized Chlamydomonas reinhardtii Compatible With the International Space Station Veggie Plant Growth Chamber",
                "organisms": ["Chlamydomonas reinhardtii"],
                "concepts": ["space station", "plant growth", "mutagenesis", "competitive growth"],
                "year": "2024"
            },
            {
                "id": 10,
                "authors": ["Camille F Abshire", "Kanchanjunga Prasai", "Israel Soto"],
                "title": "Exposure of Mycobacterium marinum to low-shear modeled microgravity: effect on growth, the transcriptome and survival under stress",
                "organisms": ["Mycobacterium marinum"],
                "concepts": ["microgravity", "transcriptome", "stress response", "low-shear"],
                "year": "2024"
            }
        ]
        
        self.graph_view.clear_graph()
        self.current_data = references
        
        # Extraer entidades de todas las referencias
        all_organisms = set()
        all_concepts = set()
        all_authors = set()
        
        for ref in references:
            all_organisms.update(ref.get('organisms', []))
            all_concepts.update(ref.get('concepts', []))
            all_authors.update(ref.get('authors', []))
        
        # Crear nodo central (artículo principal)
        center_x, center_y = 400, 300
        node_id = "main_article"
        title = "Artículo Principal - Referencias Científicas"
        node = self.graph_view.add_node(node_id, title, "article", center_x, center_y)
        
        # Nodos de referencias (círculo interno)
        for i, ref in enumerate(references):
            angle = 2 * 3.14159 * i / len(references)
            x = center_x + 180 * math.cos(angle)
            y = center_y + 180 * math.sin(angle)
            
            node_id = f"ref_{i+1}"
            title = f"Ref {i+1}: {ref['title'][:30]}..."
            node = self.graph_view.add_node(node_id, title, "reference", x, y)
            self.graph_view.add_edge("main_article", node_id, "cites")
        
        # Nodos de organismos (círculo medio)
        organism_list = list(all_organisms)[:8]
        for i, organism in enumerate(organism_list):
            angle = 2 * 3.14159 * i / len(organism_list)
            x = center_x + 280 * math.cos(angle)
            y = center_y + 280 * math.sin(angle)
            
            node_id = f"organism_{i}"
            node = self.graph_view.add_node(node_id, organism, "organism", x, y)
        
        # Nodos de conceptos (círculo externo)
        concept_list = list(all_concepts)[:12]
        for i, concept in enumerate(concept_list):
            angle = 2 * 3.14159 * i / len(concept_list)
            x = center_x + 350 * math.cos(angle)
            y = center_y + 350 * math.sin(angle)
            
            node_id = f"concept_{i}"
            node = self.graph_view.add_node(node_id, concept, "concept", x, y)
        
        # Nodos de autores (esquina superior)
        author_list = list(all_authors)[:6]
        for i, author in enumerate(author_list):
            x = 50 + i * 120
            y = 50
            node_id = f"author_{i}"
            node = self.graph_view.add_node(node_id, author, "author", x, y)
        
        # Crear conexiones entre referencias y entidades
        for i, ref in enumerate(references):
            ref_id = f"ref_{i+1}"
            
            # Conectar con organismos
            for j, organism in enumerate(organism_list):
                if organism in ref.get('organisms', []):
                    organism_id = f"organism_{j}"
                    self.graph_view.add_edge(ref_id, organism_id, "studies")
            
            # Conectar con conceptos
            for j, concept in enumerate(concept_list):
                if concept in ref.get('concepts', []):
                    concept_id = f"concept_{j}"
                    self.graph_view.add_edge(ref_id, concept_id, "about")
            
            # Conectar con autores
            for j, author in enumerate(author_list):
                if author in ref.get('authors', []):
                    author_id = f"author_{j}"
                    self.graph_view.add_edge(ref_id, author_id, "authored_by")
        
        # Actualizar información
        self.update_references_info(len(references), len(all_organisms), len(all_concepts), len(all_authors))
        
    def clear_graph(self):
        """Limpia el grafo"""
        self.graph_view.clear_graph()
        self.info_text.clear()
        self.current_data = None
        
    def auto_layout(self):
        """Aplica layout automático al grafo"""
        self.graph_view.layout_graph()
        
    def on_zoom_changed(self, value):
        """Maneja cambios en el zoom"""
        scale = value / 100.0
        self.graph_view.setTransform(self.graph_view.transform().fromScale(scale, scale))
        
    def update_info(self, articles_count: int, organisms_count: int, concepts_count: int, authors_count: int = 0, journals_count: int = 0):
        """Actualiza la información del grafo"""
        total_nodes = articles_count + organisms_count + concepts_count + authors_count + journals_count
        info = f"""
        📊 <b>Estadísticas del Grafo:</b><br>
        • Artículos: {articles_count}<br>
        • Organismos: {organisms_count}<br>
        • Conceptos: {concepts_count}<br>
        • Autores: {authors_count}<br>
        • Revistas: {journals_count}<br>
        • Nodos totales: {total_nodes}<br><br>
        
        <b>Leyenda:</b><br>
        🟣 Artículos científicos<br>
        🟢 Organismos estudiados<br>
        🔴 Conceptos/temas<br>
        🔵 Autores<br>
        🟡 Revistas<br>
        ⚪ Conexiones de relación
        """
        self.info_text.setHtml(info)
    
    def update_references_info(self, references_count: int, organisms_count: int, concepts_count: int, authors_count: int):
        """Actualiza la información del grafo de referencias"""
        total_nodes = 1 + references_count + organisms_count + concepts_count + authors_count  # +1 para artículo principal
        info = f"""
        📊 <b>Grafo de Referencias Científicas:</b><br>
        • Artículo principal: 1<br>
        • Referencias: {references_count}<br>
        • Organismos: {organisms_count}<br>
        • Conceptos: {concepts_count}<br>
        • Autores: {authors_count}<br>
        • Nodos totales: {total_nodes}<br><br>
        
        <b>Leyenda:</b><br>
        🟣 Artículo principal<br>
        🟪 Referencias científicas<br>
        🟢 Organismos estudiados<br>
        🔴 Conceptos/temas<br>
        🔵 Autores<br>
        ⚪ Conexiones de relación<br><br>
        
        <b>Análisis de Referencias:</b><br>
        • Temas principales: Biología espacial, microbiología<br>
        • Organismos clave: Bacillus, Arabidopsis, Chlamydomonas<br>
        • Conceptos: Microgravedad, radiación, adaptación<br>
        • Aplicaciones: Estación espacial, exploración planetaria
        """
        self.info_text.setHtml(info)


# ============================================================================
# WIDGETS PERSONALIZADOS
# ============================================================================

class ArticleCard(QFrame):
    """Widget personalizado para mostrar un artículo"""

    def __init__(self, article: Dict, parent=None):
        super().__init__(parent)
        self.article = article
        self.setup_ui()

    def setup_ui(self):
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self.setStyleSheet("""
            ArticleCard {
                background-color: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(139, 92, 246, 0.3);
                border-radius: 8px;
                padding: 10px;
                margin: 5px;
            }
            ArticleCard:hover {
                background-color: rgba(139, 92, 246, 0.1);
                border-color: rgba(139, 92, 246, 0.5);
            }
        """)

        layout = QVBoxLayout(self)

        # Título y Score
        header = QHBoxLayout()
        title_label = QLabel(f"<b>{self.article.get('title', 'Sin título')}</b>")
        title_label.setWordWrap(True)
        title_label.setStyleSheet("color: white; font-size: 14px;")

        score_label = QLabel(f"Score: {self.article.get('score', 0):.2f}")
        score_label.setStyleSheet("""
            background-color: rgba(139, 92, 246, 0.3);
            color: #a78bfa;
            padding: 5px 10px;
            border-radius: 4px;
            font-weight: bold;
        """)
        score_label.setFixedWidth(100)

        header.addWidget(title_label)
        header.addWidget(score_label)
        layout.addLayout(header)

        # Metadata
        metadata = QHBoxLayout()

        # Autores
        authors = self.article.get('authors', [])
        authors_text = ", ".join(authors[:3])
        if len(authors) > 3:
            authors_text += f" +{len(authors) - 3} más"
        authors_label = QLabel(f"👤 {authors_text}")
        authors_label.setStyleSheet("color: #c4b5fd; font-size: 11px;")

        # Año
        year_label = QLabel(f"📅 {self.article.get('year', 'N/A')}")
        year_label.setStyleSheet("color: #c4b5fd; font-size: 11px;")

        # PMCID
        pmcid = self.article.get('pmcid', 'N/A')
        pmcid_label = QLabel(f"🔗 {pmcid}")
        pmcid_label.setStyleSheet("color: #c4b5fd; font-size: 11px;")

        metadata.addWidget(authors_label)
        metadata.addStretch()
        metadata.addWidget(year_label)
        metadata.addWidget(pmcid_label)
        layout.addLayout(metadata)

        # Abstract (truncado)
        abstract = self.article.get('abstract', 'Sin resumen disponible')
        if len(abstract) > 200:
            abstract = abstract[:200] + "..."
        abstract_label = QLabel(abstract)
        abstract_label.setWordWrap(True)
        abstract_label.setStyleSheet("color: #e9d5ff; font-size: 12px; margin-top: 5px;")
        layout.addWidget(abstract_label)

        # Keywords y Organisms
        tags_layout = QHBoxLayout()

        keywords = self.article.get('keywords', [])
        if keywords:
            keywords_str = ", ".join(keywords[:5])
            keywords_label = QLabel(f"🏷️ {keywords_str}")
            keywords_label.setStyleSheet("color: #a78bfa; font-size: 10px;")
            tags_layout.addWidget(keywords_label)

        organisms = self.article.get('organisms', [])
        if organisms:
            organisms_str = ", ".join(organisms[:3])
            organisms_label = QLabel(f"🧬 {organisms_str}")
            organisms_label.setStyleSheet("color: #86efac; font-size: 10px;")
            tags_layout.addWidget(organisms_label)

        tags_layout.addStretch()
        layout.addLayout(tags_layout)


# ============================================================================
# VENTANA PRINCIPAL
# ============================================================================

class AstroBioHubbWindow(QMainWindow):
    """Ventana principal de la aplicación"""

    def __init__(self):
        super().__init__()
        self.client = AstroBioHubbClient()
        self.current_results = []
        self.current_overview = None
        self.setup_ui()
        self.apply_theme()

    def setup_ui(self):
        self.setWindowTitle("AstroBioHubb Search Client v1.2.0")
        self.setGeometry(100, 100, 1400, 900)

        # Widget central
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # Header
        header = self.create_header()
        main_layout.addWidget(header)

        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
                background-color: rgba(0, 0, 0, 0.3);
            }
            QTabBar::tab {
                background-color: rgba(139, 92, 246, 0.2);
                color: white;
                padding: 10px 20px;
                margin-right: 2px;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
            }
            QTabBar::tab:selected {
                background-color: rgba(139, 92, 246, 0.5);
            }
        """)

        # Tab 1: Búsqueda de Artículos
        search_tab = self.create_search_tab()
        self.tabs.addTab(search_tab, "🔍 Búsqueda de Artículos")

        # Tab 2: Overview Académico
        overview_tab = self.create_overview_tab()
        self.tabs.addTab(overview_tab, "📊 Overview Académico")

        # Tab 3: Grafo de Conocimiento
        graph_tab = self.create_knowledge_graph_tab()
        self.tabs.addTab(graph_tab, "🕸️ Grafo de Conocimiento")

        # Tab 4: Estadísticas
        stats_tab = self.create_stats_tab()
        self.tabs.addTab(stats_tab, "📈 Estadísticas")

        main_layout.addWidget(self.tabs)

        # Status bar
        self.statusBar().setStyleSheet("color: #a78bfa; background-color: rgba(0,0,0,0.5);")
        self.statusBar().showMessage("Listo para buscar artículos científicos")

    def create_header(self) -> QWidget:
        """Crea el header de la aplicación"""
        header = QFrame()
        header.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(88, 28, 135, 0.5),
                    stop:1 rgba(139, 92, 246, 0.5));
                border-radius: 10px;
                padding: 20px;
            }
        """)

        layout = QHBoxLayout(header)

        # Logo y título
        title_layout = QVBoxLayout()
        title = QLabel("🔬 AstroBioHubb")
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: white;")
        subtitle = QLabel("Space Biology Research Database - Advanced Search Client")
        subtitle.setStyleSheet("font-size: 14px; color: #e9d5ff;")
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)

        # Info de conexión
        connection_layout = QVBoxLayout()
        connection_layout.setAlignment(Qt.AlignRight)

        self.connection_status = QLabel("● Conectado")
        self.connection_status.setStyleSheet("color: #86efac; font-weight: bold;")

        api_url = QLabel("API: http://localhost:8000")
        api_url.setStyleSheet("color: #c4b5fd; font-size: 11px;")

        connection_layout.addWidget(self.connection_status)
        connection_layout.addWidget(api_url)

        layout.addLayout(title_layout)
        layout.addStretch()
        layout.addLayout(connection_layout)

        return header

    def create_search_tab(self) -> QWidget:
        """Crea la pestaña de búsqueda"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Panel de búsqueda
        search_panel = QGroupBox("Configuración de Búsqueda")
        search_panel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 2px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        search_layout = QVBoxLayout(search_panel)

        # Query
        query_layout = QHBoxLayout()
        query_label = QLabel("Query:")
        query_label.setStyleSheet("color: white; font-weight: bold;")
        query_label.setFixedWidth(100)

        self.search_query = QLineEdit()
        self.search_query.setPlaceholderText("Ej: microgravity effects on bone density")
        self.search_query.setStyleSheet("""
            QLineEdit {
                background-color: rgba(255, 255, 255, 0.1);
                border: 1px solid rgba(139, 92, 246, 0.5);
                border-radius: 5px;
                padding: 10px;
                color: white;
                font-size: 14px;
            }
            QLineEdit:focus {
                border-color: rgba(139, 92, 246, 1);
            }
        """)
        self.search_query.returnPressed.connect(self.perform_search)

        query_layout.addWidget(query_label)
        query_layout.addWidget(self.search_query)
        search_layout.addLayout(query_layout)

        # Opciones de búsqueda
        options_layout = QHBoxLayout()

        # Modo
        mode_label = QLabel("Modo:")
        mode_label.setStyleSheet("color: white;")
        self.search_mode = QComboBox()
        self.search_mode.addItems(["semantic", "keyword", "hybrid"])
        self.search_mode.setStyleSheet("""
            QComboBox {
                background-color: rgba(139, 92, 246, 0.3);
                border: 1px solid rgba(139, 92, 246, 0.5);
                border-radius: 5px;
                padding: 8px;
                color: white;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid white;
            }
        """)

        # Límite
        limit_label = QLabel("Límite:")
        limit_label.setStyleSheet("color: white;")
        self.search_limit = QSpinBox()
        self.search_limit.setRange(1, 100)
        self.search_limit.setValue(20)
        self.search_limit.setStyleSheet("""
            QSpinBox {
                background-color: rgba(139, 92, 246, 0.3);
                border: 1px solid rgba(139, 92, 246, 0.5);
                border-radius: 5px;
                padding: 8px;
                color: white;
            }
        """)

        # Botón de búsqueda
        self.search_button = QPushButton("🔍 Buscar")
        self.search_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(139, 92, 246, 0.7);
                border: none;
                border-radius: 5px;
                padding: 10px 30px;
                color: white;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: rgba(139, 92, 246, 1);
            }
            QPushButton:pressed {
                background-color: rgba(109, 62, 226, 1);
            }
        """)
        self.search_button.clicked.connect(self.perform_search)

        # Toggle filtros
        self.filters_toggle = QCheckBox("Filtros Avanzados")
        self.filters_toggle.setStyleSheet("color: #a78bfa;")
        self.filters_toggle.toggled.connect(self.toggle_filters)

        options_layout.addWidget(mode_label)
        options_layout.addWidget(self.search_mode)
        options_layout.addWidget(limit_label)
        options_layout.addWidget(self.search_limit)
        options_layout.addStretch()
        options_layout.addWidget(self.filters_toggle)
        options_layout.addWidget(self.search_button)

        search_layout.addLayout(options_layout)

        # Panel de filtros (oculto por defecto)
        self.filters_panel = self.create_filters_panel()
        self.filters_panel.setVisible(False)
        search_layout.addWidget(self.filters_panel)

        layout.addWidget(search_panel)

        # Progress bar
        self.search_progress = QProgressBar()
        self.search_progress.setStyleSheet("""
            QProgressBar {
                border: 1px solid rgba(139, 92, 246, 0.5);
                border-radius: 5px;
                text-align: center;
                color: white;
                background-color: rgba(0, 0, 0, 0.3);
            }
            QProgressBar::chunk {
                background-color: rgba(139, 92, 246, 0.7);
            }
        """)
        self.search_progress.setVisible(False)
        layout.addWidget(self.search_progress)

        # Resultados
        results_label = QLabel("Resultados:")
        results_label.setStyleSheet("color: white; font-weight: bold; font-size: 16px;")
        layout.addWidget(results_label)

        # Scroll area para artículos
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
        """)

        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setAlignment(Qt.AlignTop)
        scroll.setWidget(self.results_container)

        layout.addWidget(scroll)

        # Botones de acción
        actions_layout = QHBoxLayout()

        export_button = QPushButton("💾 Exportar JSON")
        export_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(34, 197, 94, 0.7);
                border: none;
                border-radius: 5px;
                padding: 8px 20px;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(34, 197, 94, 1);
            }
        """)
        export_button.clicked.connect(self.export_results)

        clear_button = QPushButton("🗑️ Limpiar")
        clear_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(239, 68, 68, 0.7);
                border: none;
                border-radius: 5px;
                padding: 8px 20px;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(239, 68, 68, 1);
            }
        """)
        clear_button.clicked.connect(self.clear_results)

        actions_layout.addStretch()
        actions_layout.addWidget(export_button)
        actions_layout.addWidget(clear_button)

        layout.addLayout(actions_layout)

        return widget

    def create_filters_panel(self) -> QGroupBox:
        """Crea el panel de filtros avanzados"""
        panel = QGroupBox("Filtros Avanzados")
        panel.setStyleSheet("""
            QGroupBox {
                color: #a78bfa;
                border: 1px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """)

        layout = QFormLayout(panel)

        input_style = """
            QLineEdit {
                background-color: rgba(255, 255, 255, 0.1);
                border: 1px solid rgba(139, 92, 246, 0.3);
                border-radius: 3px;
                padding: 5px;
                color: white;
            }
        """

        # Año desde/hasta
        year_layout = QHBoxLayout()
        self.year_from = QLineEdit()
        self.year_from.setPlaceholderText("Desde (ej: 2015)")
        self.year_from.setStyleSheet(input_style)

        self.year_to = QLineEdit()
        self.year_to.setPlaceholderText("Hasta (ej: 2024)")
        self.year_to.setStyleSheet(input_style)

        year_layout.addWidget(self.year_from)
        year_layout.addWidget(QLabel("-"))
        year_layout.addWidget(self.year_to)

        layout.addRow(QLabel("Año:"), year_layout)

        # Organismos
        self.organisms_filter = QLineEdit()
        self.organisms_filter.setPlaceholderText("Separados por comas (ej: plants, mice)")
        self.organisms_filter.setStyleSheet(input_style)
        layout.addRow(QLabel("Organismos:"), self.organisms_filter)

        # Topics
        self.topics_filter = QLineEdit()
        self.topics_filter.setPlaceholderText("Separados por comas (ej: botany, genetics)")
        self.topics_filter.setStyleSheet(input_style)
        layout.addRow(QLabel("Temas:"), self.topics_filter)

        # Authors
        self.authors_filter = QLineEdit()
        self.authors_filter.setPlaceholderText("Separados por comas (ej: Smith, Jones)")
        self.authors_filter.setStyleSheet(input_style)
        layout.addRow(QLabel("Autores:"), self.authors_filter)

        # Journals
        self.journals_filter = QLineEdit()
        self.journals_filter.setPlaceholderText("Separados por comas (ej: Nature, Science)")
        self.journals_filter.setStyleSheet(input_style)
        layout.addRow(QLabel("Revistas:"), self.journals_filter)

        return panel

    def create_overview_tab(self) -> QWidget:
        """Crea la pestaña de overview académico"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Panel de configuración
        config_panel = QGroupBox("Generación de Overview Académico")
        config_panel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 2px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """)
        config_layout = QVBoxLayout(config_panel)

        # Query
        query_layout = QHBoxLayout()
        query_label = QLabel("Query:")
        query_label.setStyleSheet("color: white; font-weight: bold;")
        query_label.setFixedWidth(100)

        self.overview_query = QLineEdit()
        self.overview_query.setPlaceholderText("Ej: radiation effects on DNA repair mechanisms")
        self.overview_query.setStyleSheet("""
            QLineEdit {
                background-color: rgba(255, 255, 255, 0.1);
                border: 1px solid rgba(139, 92, 246, 0.5);
                border-radius: 5px;
                padding: 10px;
                color: white;
                font-size: 14px;
            }
        """)
        self.overview_query.returnPressed.connect(self.generate_overview)

        query_layout.addWidget(query_label)
        query_layout.addWidget(self.overview_query)
        config_layout.addLayout(query_layout)

        # Opciones
        options_layout = QHBoxLayout()

        limit_label = QLabel("Artículos:")
        limit_label.setStyleSheet("color: white;")
        self.overview_limit = QSpinBox()
        self.overview_limit.setRange(5, 50)
        self.overview_limit.setValue(10)
        self.overview_limit.setStyleSheet("""
            QSpinBox {
                background-color: rgba(139, 92, 246, 0.3);
                border: 1px solid rgba(139, 92, 246, 0.5);
                border-radius: 5px;
                padding: 8px;
                color: white;
            }
        """)

        self.overview_button = QPushButton("🤖 Generar Overview con IA")
        self.overview_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(236, 72, 153, 0.7);
                border: none;
                border-radius: 5px;
                padding: 10px 30px;
                color: white;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: rgba(236, 72, 153, 1);
            }
        """)
        self.overview_button.clicked.connect(self.generate_overview)

        options_layout.addWidget(limit_label)
        options_layout.addWidget(self.overview_limit)
        options_layout.addStretch()
        options_layout.addWidget(self.overview_button)

        config_layout.addLayout(options_layout)
        layout.addWidget(config_panel)

        # Progress bar
        self.overview_progress = QProgressBar()
        self.overview_progress.setStyleSheet("""
            QProgressBar {
                border: 1px solid rgba(236, 72, 153, 0.5);
                border-radius: 5px;
                text-align: center;
                color: white;
                background-color: rgba(0, 0, 0, 0.3);
            }
            QProgressBar::chunk {
                background-color: rgba(236, 72, 153, 0.7);
            }
        """)
        self.overview_progress.setVisible(False)
        layout.addWidget(self.overview_progress)

        # Área de resultados
        self.overview_text = QTextEdit()
        self.overview_text.setReadOnly(True)
        self.overview_text.setStyleSheet("""
            QTextEdit {
                background-color: rgba(0, 0, 0, 0.3);
                border: 1px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
                color: white;
                padding: 15px;
                font-size: 13px;
                line-height: 1.6;
            }
        """)
        layout.addWidget(self.overview_text)

        # Botones de acción
        actions_layout = QHBoxLayout()

        export_overview_button = QPushButton("💾 Exportar Overview")
        export_overview_button.clicked.connect(self.export_overview)

        clear_overview_button = QPushButton("🗑️ Limpiar")
        clear_overview_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(239, 68, 68, 0.7);
                border: none;
                border-radius: 5px;
                padding: 8px 20px;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(239, 68, 68, 1);
            }
        """)
        clear_overview_button.clicked.connect(lambda: self.overview_text.clear())

        actions_layout.addStretch()
        actions_layout.addWidget(export_overview_button)
        actions_layout.addWidget(clear_overview_button)

        layout.addLayout(actions_layout)

        return widget

    def create_knowledge_graph_tab(self) -> QWidget:
        """Crea la pestaña del grafo de conocimiento"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Panel de información
        info_panel = QGroupBox("Grafo de Conocimiento - Visualización de Relaciones")
        info_panel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 2px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """)
        info_layout = QVBoxLayout(info_panel)
        
        description = QLabel("""
        <p style='color: #e9d5ff; font-size: 14px;'>
        El <b>Grafo de Conocimiento</b> visualiza las relaciones entre artículos científicos, organismos estudiados, conceptos clave, autores y revistas.
        </p>
        <p style='color: #c4b5fd; font-size: 12px;'>
        <b>Instrucciones:</b><br>
        1. Realiza una búsqueda en la pestaña "Búsqueda de Artículos"<br>
        2. Ve a esta pestaña y elige una opción:<br>
        &nbsp;&nbsp;• <b>"Generar Grafo"</b>: Grafo completo de todos los resultados<br>
        &nbsp;&nbsp;• <b>"Grafo de Artículo"</b>: Grafo específico del primer artículo<br>
        &nbsp;&nbsp;• <b>"Grafo de Referencias"</b>: Grafo basado en referencias científicas<br>
        3. Explora las conexiones arrastrando los nodos<br>
        4. Usa el zoom y el layout automático para mejor visualización
        </p>
        <p style='color: #a78bfa; font-size: 11px;'>
        <b>Leyenda:</b> 🟣 Artículos | 🟪 Referencias | 🟢 Organismos | 🔴 Conceptos | 🔵 Autores | 🟡 Revistas
        </p>
        """)
        description.setWordWrap(True)
        info_layout.addWidget(description)
        
        layout.addWidget(info_panel)
        
        # Widget del grafo
        self.knowledge_graph_widget = KnowledgeGraphWidget(self)
        layout.addWidget(self.knowledge_graph_widget)
        
        return widget

    def create_stats_tab(self) -> QWidget:
        """Crea la pestaña de estadísticas"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        stats_panel = QGroupBox("Estadísticas de Búsqueda")
        stats_panel.setStyleSheet("""
            QGroupBox {
                color: white;
                font-weight: bold;
                border: 2px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """)
        stats_layout = QVBoxLayout(stats_panel)

        # Métricas principales
        metrics_grid = QHBoxLayout()

        # Total búsquedas
        self.total_searches_label = self.create_metric_card(
            "Búsquedas Totales", "0", "🔍"
        )

        # Total resultados
        self.total_results_label = self.create_metric_card(
            "Resultados Totales", "0", "📄"
        )

        # Promedio score
        self.avg_score_label = self.create_metric_card(
            "Score Promedio", "0.00", "⭐"
        )

        # Tiempo promedio
        self.avg_time_label = self.create_metric_card(
            "Tiempo Prom. (ms)", "0", "⏱️"
        )

        metrics_grid.addWidget(self.total_searches_label)
        metrics_grid.addWidget(self.total_results_label)
        metrics_grid.addWidget(self.avg_score_label)
        metrics_grid.addWidget(self.avg_time_label)

        stats_layout.addLayout(metrics_grid)

        # Tabla de historial
        history_label = QLabel("Historial de Búsquedas")
        history_label.setStyleSheet("color: white; font-weight: bold; font-size: 14px; margin-top: 20px;")
        stats_layout.addWidget(history_label)

        self.history_table = QTableWidget()
        self.history_table.setColumnCount(5)
        self.history_table.setHorizontalHeaderLabels([
            "Timestamp", "Query", "Modo", "Resultados", "Score Prom."
        ])
        self.history_table.horizontalHeader().setStretchLastSection(True)
        self.history_table.setStyleSheet("""
            QTableWidget {
                background-color: rgba(0, 0, 0, 0.3);
                border: 1px solid rgba(139, 92, 246, 0.3);
                border-radius: 5px;
                color: white;
                gridline-color: rgba(139, 92, 246, 0.2);
            }
            QTableWidget::item {
                padding: 8px;
            }
            QHeaderView::section {
                background-color: rgba(139, 92, 246, 0.3);
                color: white;
                padding: 8px;
                border: none;
                font-weight: bold;
            }
        """)

        stats_layout.addWidget(self.history_table)

        # Botón limpiar historial
        clear_history_button = QPushButton("🗑️ Limpiar Historial")
        clear_history_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(239, 68, 68, 0.7);
                border: none;
                border-radius: 5px;
                padding: 10px 20px;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(239, 68, 68, 1);
            }
        """)
        clear_history_button.clicked.connect(self.clear_history)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(clear_history_button)
        stats_layout.addLayout(button_layout)

        layout.addWidget(stats_panel)
        layout.addStretch()

        # Inicializar estadísticas
        self.search_history = []
        self.total_searches = 0
        self.total_results_count = 0

        return widget

    def create_metric_card(self, title: str, value: str, icon: str) -> QFrame:
        """Crea una tarjeta de métrica"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(139, 92, 246, 0.3),
                    stop:1 rgba(139, 92, 246, 0.1));
                border-radius: 10px;
                padding: 15px;
            }
        """)

        layout = QVBoxLayout(card)

        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 32px;")
        icon_label.setAlignment(Qt.AlignCenter)

        value_label = QLabel(value)
        value_label.setStyleSheet("color: white; font-size: 24px; font-weight: bold;")
        value_label.setAlignment(Qt.AlignCenter)
        value_label.setObjectName("metric_value")

        title_label = QLabel(title)
        title_label.setStyleSheet("color: #c4b5fd; font-size: 12px;")
        title_label.setAlignment(Qt.AlignCenter)

        layout.addWidget(icon_label)
        layout.addWidget(value_label)
        layout.addWidget(title_label)

        return card

    def apply_theme(self):
        """Aplica el tema oscuro personalizado"""
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgb(15, 23, 42),
                    stop:0.5 rgb(88, 28, 135),
                    stop:1 rgb(15, 23, 42));
            }
            QLabel {
                color: white;
            }
            QGroupBox {
                color: white;
            }
        """)

    def toggle_filters(self, checked: bool):
        """Muestra/oculta el panel de filtros"""
        self.filters_panel.setVisible(checked)

    def perform_search(self):
        """Ejecuta la búsqueda de artículos"""
        query = self.search_query.text().strip()
        if not query:
            QMessageBox.warning(self, "Advertencia", "Por favor ingrese un término de búsqueda")
            return

        mode = self.search_mode.currentText()
        limit = self.search_limit.value()

        # Construir filtros
        filters = {}
        if self.filters_toggle.isChecked():
            if self.year_from.text():
                try:
                    filters['year_from'] = int(self.year_from.text())
                except ValueError:
                    pass

            if self.year_to.text():
                try:
                    filters['year_to'] = int(self.year_to.text())
                except ValueError:
                    pass

            if self.organisms_filter.text():
                filters['organisms'] = [o.strip() for o in self.organisms_filter.text().split(',')]

            if self.topics_filter.text():
                filters['topics'] = [t.strip() for t in self.topics_filter.text().split(',')]

            if self.authors_filter.text():
                filters['authors'] = [a.strip() for a in self.authors_filter.text().split(',')]

            if self.journals_filter.text():
                filters['journals'] = [j.strip() for j in self.journals_filter.text().split(',')]

        # Deshabilitar botón y mostrar progreso
        self.search_button.setEnabled(False)
        self.search_progress.setVisible(True)
        self.search_progress.setRange(0, 0)  # Modo indeterminado
        self.statusBar().showMessage(f"Buscando: {query}...")

        # Crear y ejecutar worker thread
        self.search_worker = SearchWorker(
            self.client, query, mode, limit, 0,
            filters if filters else None
        )
        self.search_worker.finished.connect(self.on_search_finished)
        self.search_worker.error.connect(self.on_search_error)
        self.search_worker.start()

    def on_search_finished(self, results: Dict):
        """Maneja resultados de búsqueda exitosa"""
        self.search_button.setEnabled(True)
        self.search_progress.setVisible(False)

        self.current_results = results.get('results', [])
        results_count = results.get('results_count', 0)

        # Actualizar estadísticas
        self.total_searches += 1
        self.total_results_count += results_count

        # Calcular score promedio
        avg_score = 0
        if self.current_results:
            avg_score = sum(r.get('score', 0) for r in self.current_results) / len(self.current_results)

        # Agregar al historial
        self.search_history.append({
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'query': results.get('query', ''),
            'mode': results.get('mode', ''),
            'results_count': results_count,
            'avg_score': avg_score
        })

        self.update_stats()
        self.display_results()

        self.statusBar().showMessage(
            f"✓ Búsqueda completada: {results_count} resultados encontrados"
        )

    def on_search_error(self, error: str):
        """Maneja errores de búsqueda"""
        self.search_button.setEnabled(True)
        self.search_progress.setVisible(False)
        self.statusBar().showMessage("✗ Error en búsqueda")

        QMessageBox.critical(
            self,
            "Error de Búsqueda",
            f"No se pudo completar la búsqueda:\n\n{error}\n\nVerifique que la API esté ejecutándose en http://localhost:8000"
        )

    def display_results(self):
        """Muestra los resultados de búsqueda"""
        # Limpiar resultados anteriores
        for i in reversed(range(self.results_layout.count())):
            widget = self.results_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        if not self.current_results:
            no_results = QLabel("No se encontraron resultados")
            no_results.setStyleSheet("color: #a78bfa; font-size: 14px; padding: 20px;")
            no_results.setAlignment(Qt.AlignCenter)
            self.results_layout.addWidget(no_results)
            return

        # Crear tarjeta para cada artículo
        for article in self.current_results:
            card = ArticleCard(article)
            self.results_layout.addWidget(card)

        # Espaciador al final
        self.results_layout.addStretch()

    def clear_results(self):
        """Limpia los resultados de búsqueda"""
        for i in reversed(range(self.results_layout.count())):
            widget = self.results_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        self.current_results = []
        self.statusBar().showMessage("Resultados limpiados")

    def export_results(self):
        """Exporta los resultados a JSON"""
        if not self.current_results:
            QMessageBox.warning(self, "Advertencia", "No hay resultados para exportar")
            return

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar Resultados",
            f"astrobiohub_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            "JSON Files (*.json)"
        )

        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(self.current_results, f, indent=2, ensure_ascii=False)

                QMessageBox.information(
                    self,
                    "Éxito",
                    f"Resultados exportados a:\n{filename}"
                )
                self.statusBar().showMessage(f"✓ Exportado: {filename}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Error al exportar: {str(e)}")

    def generate_overview(self):
        """Genera overview académico"""
        query = self.overview_query.text().strip()
        if not query:
            QMessageBox.warning(self, "Advertencia", "Por favor ingrese un término de búsqueda")
            return

        limit = self.overview_limit.value()

        # Deshabilitar botón y mostrar progreso
        self.overview_button.setEnabled(False)
        self.overview_progress.setVisible(True)
        self.overview_progress.setRange(0, 0)
        self.statusBar().showMessage(f"Generando overview para: {query}...")
        self.overview_text.setHtml(
            "<p style='color: #a78bfa;'>⏳ Generando overview académico con IA, por favor espere...</p>")

        # Crear y ejecutar worker thread
        self.overview_worker = OverviewWorker(self.client, query, limit)
        self.overview_worker.finished.connect(self.on_overview_finished)
        self.overview_worker.error.connect(self.on_overview_error)
        self.overview_worker.start()

    def on_overview_finished(self, overview: Dict):
        """Maneja overview generado exitosamente"""
        self.overview_button.setEnabled(True)
        self.overview_progress.setVisible(False)
        self.current_overview = overview

        # Formatear overview para visualización
        html = self.format_overview_html(overview)
        self.overview_text.setHtml(html)

        self.statusBar().showMessage("✓ Overview generado exitosamente")

    def on_overview_error(self, error: str):
        """Maneja errores de generación de overview"""
        self.overview_button.setEnabled(True)
        self.overview_progress.setVisible(False)
        self.statusBar().showMessage("✗ Error generando overview")

        QMessageBox.critical(
            self,
            "Error de Overview",
            f"No se pudo generar el overview:\n\n{error}\n\nVerifique que la API esté ejecutándose."
        )

    def format_overview_html(self, overview: Dict) -> str:
        """Formatea el overview como HTML"""
        html = "<html><head><style>"
        html += """
            body { font-family: 'Segoe UI', Arial, sans-serif; line-height: 1.6; }
            h1 { color: #a78bfa; border-bottom: 2px solid #8b5cf6; padding-bottom: 10px; }
            h2 { color: #c4b5fd; margin-top: 20px; }
            h3 { color: #ddd6fe; }
            p { color: #e9d5ff; margin: 10px 0; }
            .citation { color: #86efac; font-weight: bold; }
            .gap { background-color: rgba(236, 72, 153, 0.2); padding: 10px; border-left: 3px solid #ec4899; margin: 10px 0; }
            .paper { background-color: rgba(139, 92, 246, 0.2); padding: 8px; margin: 5px 0; border-radius: 5px; }
            ul { color: #e9d5ff; }
        """
        html += "</style></head><body>"

        # Título
        title = overview.get('title', 'Overview Académico')
        html += f"<h1>📚 {title}</h1>"

        # Secciones
        sections = overview.get('sections', [])
        for section in sections:
            html += f"<h2>{section.get('heading', 'Sección')}</h2>"

            content_blocks = section.get('contentBlocks', [])
            for block in content_blocks:
                segments = block.get('segments', [])
                for segment in segments:
                    text = segment.get('text', '')
                    citations = segment.get('citations', [])

                    citation_str = ""
                    if citations:
                        citation_numbers = [str(c) for c in citations]
                        citation_str = f" <span class='citation'>[{','.join(citation_numbers)}]</span>"

                    html += f"<p>{text}{citation_str}</p>"

        # Research Gaps
        gaps = overview.get('researchGaps', [])
        if gaps:
            html += "<h2>🔬 Brechas de Investigación</h2>"
            for gap in gaps:
                html += f"<div class='gap'>"
                html += f"<h3>{gap.get('title', 'Brecha Identificada')}</h3>"
                html += f"<p>{gap.get('description', '')}</p>"

                next_steps = gap.get('nextSteps', [])
                if next_steps:
                    html += "<p><strong>Próximos Pasos:</strong></p><ul>"
                    for step in next_steps:
                        html += f"<li>{step}</li>"
                    html += "</ul>"
                html += "</div>"

        # Related Papers
        papers = overview.get('relatedPapers', [])
        if papers:
            html += "<h2>📄 Artículos Relacionados</h2>"
            for i, paper in enumerate(papers, 1):
                html += f"<div class='paper'>"
                html += f"<strong>[{i}]</strong> "

                authors = paper.get('authors', [])
                if authors:
                    html += f"{', '.join(authors[:3])}"
                    if len(authors) > 3:
                        html += " et al."

                title = paper.get('title', 'Sin título')
                year = paper.get('year', 'N/A')
                journal = paper.get('journal', '')

                html += f" ({year}). <em>{title}</em>"
                if journal:
                    html += f". {journal}"

                html += "</div>"

        html += "</body></html>"
        return html

    def export_overview(self):
        """Exporta el overview a HTML"""
        if not self.current_overview:
            QMessageBox.warning(self, "Advertencia", "No hay overview para exportar")
            return

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar Overview",
            f"astrobiohub_overview_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
            "HTML Files (*.html)"
        )

        if filename:
            try:
                html = self.format_overview_html(self.current_overview)
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(html)

                QMessageBox.information(
                    self,
                    "Éxito",
                    f"Overview exportado a:\n{filename}"
                )
                self.statusBar().showMessage(f"✓ Exportado: {filename}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Error al exportar: {str(e)}")

    def update_stats(self):
        """Actualiza las estadísticas mostradas"""
        # Actualizar métricas
        for card in [self.total_searches_label, self.total_results_label,
                     self.avg_score_label, self.avg_time_label]:
            value_label = card.findChild(QLabel, "metric_value")
            if value_label:
                if card == self.total_searches_label:
                    value_label.setText(str(self.total_searches))
                elif card == self.total_results_label:
                    value_label.setText(str(self.total_results_count))
                elif card == self.avg_score_label:
                    if self.search_history:
                        avg = sum(h['avg_score'] for h in self.search_history) / len(self.search_history)
                        value_label.setText(f"{avg:.2f}")

        # Actualizar tabla de historial
        self.history_table.setRowCount(len(self.search_history))
        for i, record in enumerate(reversed(self.search_history)):
            self.history_table.setItem(i, 0, QTableWidgetItem(record['timestamp']))
            self.history_table.setItem(i, 1, QTableWidgetItem(record['query']))
            self.history_table.setItem(i, 2, QTableWidgetItem(record['mode']))
            self.history_table.setItem(i, 3, QTableWidgetItem(str(record['results_count'])))
            self.history_table.setItem(i, 4, QTableWidgetItem(f"{record['avg_score']:.2f}"))

    def clear_history(self):
        """Limpia el historial de búsquedas"""
        reply = QMessageBox.question(
            self,
            "Confirmar",
            "¿Está seguro de que desea limpiar todo el historial?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.search_history = []
            self.total_searches = 0
            self.total_results_count = 0
            self.history_table.setRowCount(0)
            self.update_stats()
            self.statusBar().showMessage("✓ Historial limpiado")


# ============================================================================
# APLICACIÓN PRINCIPAL
# ============================================================================

def main():
    """Punto de entrada principal"""
    app = QApplication(sys.argv)

    # Configurar fuente global
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    # Crear y mostrar ventana principal
    window = AstroBioHubbWindow()
    window.show()

    sys.exit(app.exec())


def setStyleSheet(param):
    pass


if __name__ == "__main__":
    main()
    setStyleSheet("""
            QPushButton {
                background-color: rgba(34, 197, 94, 0.7);
                border: none;
                border-radius: 5px;
                padding: 8px 20px;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(34, 197, 94, 1);
            }
        """)
