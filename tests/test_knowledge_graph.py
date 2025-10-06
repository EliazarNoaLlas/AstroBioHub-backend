"""
Script de prueba para el grafo de conocimiento
"""
import sys
from PySide6.QtWidgets import QApplication
from AstroBioHubbUI import AstroBioHubbWindow

def test_knowledge_graph():
    """Prueba la funcionalidad del grafo de conocimiento"""
    app = QApplication(sys.argv)
    
    # Crear ventana principal
    window = AstroBioHubbWindow()
    
    # Simular datos de prueba
    test_results = [
        {
            "id": "1",
            "title": "Effects of microgravity on plant growth",
            "authors": ["Smith, J.", "Johnson, A."],
            "year": "2023",
            "score": 0.95,
            "abstract": "This study examines how microgravity affects plant development...",
            "organisms": ["Arabidopsis thaliana", "Lactuca sativa"],
            "keywords": ["microgravity", "plant growth", "space biology"]
        },
        {
            "id": "2", 
            "title": "Bone density changes in astronauts",
            "authors": ["Brown, M.", "Davis, K."],
            "year": "2022",
            "score": 0.88,
            "abstract": "Long-term spaceflight leads to significant bone loss...",
            "organisms": ["Homo sapiens"],
            "keywords": ["bone density", "astronauts", "spaceflight"]
        },
        {
            "id": "3",
            "title": "Radiation effects on DNA repair",
            "authors": ["Wilson, P.", "Taylor, S."],
            "year": "2023",
            "score": 0.92,
            "abstract": "Space radiation impacts cellular DNA repair mechanisms...",
            "organisms": ["Mus musculus", "Drosophila melanogaster"],
            "keywords": ["radiation", "DNA repair", "space environment"]
        }
    ]
    
    # Simular resultados de búsqueda
    window.current_results = test_results
    
    # Mostrar ventana
    window.show()
    
    print("✅ Ventana de AstroBioHubb abierta con grafo de conocimiento")
    print("📋 Instrucciones:")
    print("1. Ve a la pestaña '🕸️ Grafo de Conocimiento'")
    print("2. Haz clic en 'Generar Grafo'")
    print("3. Explora las relaciones entre artículos, organismos y conceptos")
    print("4. Usa el zoom y arrastra los nodos para explorar")
    
    return app.exec()

if __name__ == "__main__":
    test_knowledge_graph()

