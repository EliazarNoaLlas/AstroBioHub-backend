#!/usr/bin/env python3
"""
Script de prueba para BiologicalEntitiesEnhancer

Este script realiza pruebas básicas de la funcionalidad sin necesidad
de una conexión real a MongoDB o OpenAI.
"""

import unittest
from unittest.mock import Mock, patch
from Preprocesamiento.agregar_bio_entities import BiologicalEntitiesEnhancer


class TestBiologicalEntitiesEnhancer(unittest.TestCase):
    """Tests para la clase BiologicalEntitiesEnhancer."""
    
    def setUp(self):
        """Configurar mocks para las pruebas."""
        self.enhancer = BiologicalEntitiesEnhancer()
        self.enhancer.client_llm = Mock()  # Mock del cliente OpenAI
        
    def test_normalize_text(self):
        """Probar normalización de texto."""
        # Casos de prueba
        test_cases = [
            ("Hola Mundo", "hola mundo"),
            ("Café con Acentos", "cafe con acentos"),
            ("  Espacios   Múltiples  ", "espacios multiples"),
            ("", ""),
        ]
        
        for input_text, expected in test_cases:
            with self.subTest(input_text=input_text):
                result = BiologicalEntitiesEnhancer.normalize_text(input_text)
                self.assertEqual(result, expected)
    
    def test_validate_organism_data(self):
        """Probar validación de datos de organismos."""
        # Organismo válido
        valid_org = {
            "scientific_name": "Mus musculus",
            "common_name": "House mouse",
            "strain": "C57BL/6"
        }
        result = BiologicalEntitiesEnhancer.validate_organism_data(valid_org)
        self.assertIsNotNone(result)
        self.assertEqual(result["scientific_name"], "Mus musculus")
        
        # Organismo inválido (sin nombre científico)
        invalid_org = {
            "common_name": "House mouse"
        }
        result = BiologicalEntitiesEnhancer.validate_organism_data(invalid_org)
        self.assertIsNone(result)
    
    def test_validate_gene_data(self):
        """Probar validación de datos de genes."""
        # Gen válido
        valid_gene = {
            "symbol": "hsp70",
            "name": "Heat Shock Protein 70"
        }
        result = BiologicalEntitiesEnhancer.validate_gene_data(valid_gene)
        self.assertIsNotNone(result)
        self.assertEqual(result["symbol"], "HSP70")  # Debería normalizar a mayúsculas
        
        # Gen inválido (sin símbolo)
        invalid_gene = {
            "name": "Heat Shock Protein 70"
        }
        result = BiologicalEntitiesEnhancer.validate_gene_data(invalid_gene)
        self.assertIsNone(result)
    
    def test_validate_protein_data(self):
        """Probar validación de datos de proteínas."""
        # Proteína válida
        valid_protein = {
            "name": "Corticosterone",
            "type": "hormone"
        }
        result = BiologicalEntitiesEnhancer.validate_protein_data(valid_protein)
        self.assertIsNotNone(result)
        self.assertEqual(result["name"], "Corticosterone")
        
        # Proteína inválida (sin nombre)
        invalid_protein = {
            "type": "hormone"
        }
        result = BiologicalEntitiesEnhancer.validate_protein_data(invalid_protein)
        self.assertIsNone(result)
    
    def test_extract_existing_entities(self):
        """Probar extracción de entidades existentes."""
        article = {
            "biological_entities": {
                "organisms": [{"scientific_name": "Mus musculus"}],
                "genes": [{"symbol": "HSP70"}],
                "proteins": [{"name": "Corticosterone"}]
            }
        }
        
        result = self.enhancer.extract_existing_entities(article)
        
        self.assertEqual(len(result["organisms"]), 1)
        self.assertEqual(len(result["genes"]), 1)
        self.assertEqual(len(result["proteins"]), 1)
    
    def test_extract_existing_entities_empty(self):
        """Probar extracción de entidades cuando no existen."""
        article = {}
        
        result = self.enhancer.extract_existing_entities(article)
        
        self.assertEqual(len(result["organisms"]), 0)
        self.assertEqual(len(result["genes"]), 0)
        self.assertEqual(len(result["proteins"]), 0)
    
    def test_merge_biological_entities(self):
        """Probar combinación de entidades biológicas."""
        existing = {
            "organisms": [{"scientific_name": "Mus musculus"}],
            "genes": [],
            "proteins": []
        }
        
        new = {
            "organisms": [{"scientific_name": "Rattus norvegicus"}],
            "genes": [{"symbol": "HSP70"}],
            "proteins": [{"name": "Corticosterone"}]
        }
        
        result = self.enhancer.merge_biological_entities(existing, new)
        
        self.assertEqual(len(result["organisms"]), 2)
        self.assertEqual(len(result["genes"]), 1)
        self.assertEqual(len(result["proteins"]), 1)
    
    def test_merge_biological_entities_no_duplicates(self):
        """Probar que no se crean duplicados al combinar entidades."""
        existing = {
            "organisms": [{"scientific_name": "Mus musculus"}],
            "genes": [{"symbol": "HSP70"}],
            "proteins": []
        }
        
        new = {
            "organisms": [{"scientific_name": "Mus musculus"}],  # Duplicado
            "genes": [{"symbol": "HSP70"}],  # Duplicado
            "proteins": [{"name": "Corticosterone"}]
        }
        
        result = self.enhancer.merge_biological_entities(existing, new)
        
        self.assertEqual(len(result["organisms"]), 1)  # Sin duplicados
        self.assertEqual(len(result["genes"]), 1)      # Sin duplicados
        self.assertEqual(len(result["proteins"]), 1)
    
    @patch('agregar_bio_entities.json.loads')
    @patch('agregar_bio_entities.OpenAI')
    def test_generate_biological_entities_with_llm(self, mock_openai_class, mock_json_loads):
        """Probar generación de entidades con LLM (mock)."""
        # Configurar mocks
        mock_client = Mock()
        mock_openai_class.return_value = mock_client
        
        mock_response = Mock()
        mock_response.choices[0].message.content = '{"organisms": [], "genes": [], "proteins": []}'
        mock_client.chat.completions.create.return_value = mock_response
        
        mock_json_loads.return_value = {
            "organisms": [],
            "genes": [],
            "proteins": []
        }
        
        # Crear enhancer con cliente mock
        enhancer = BiologicalEntitiesEnhancer()
        enhancer.client_llm = mock_client
        
        # Probar generación
        result = enhancer.generate_biological_entities_with_llm(
            "Test Title",
            "Test Abstract"
        )
        
        self.assertIsInstance(result, dict)
        self.assertIn("organisms", result)
        self.assertIn("genes", result)
        self.assertIn("proteins", result)
    
    def test_generate_biological_entities_with_llm_no_client(self):
        """Probar generación de entidades sin cliente LLM."""
        enhancer = BiologicalEntitiesEnhancer()
        enhancer.client_llm = None
        
        result = enhancer.generate_biological_entities_with_llm(
            "Test Title",
            "Test Abstract"
        )
        
        expected = {"organisms": [], "genes": [], "proteins": []}
        self.assertEqual(result, expected)


def run_basic_tests():
    """Ejecutar pruebas básicas sin unittest."""
    print("🧪 Ejecutando pruebas básicas de BiologicalEntitiesEnhancer")
    print("=" * 60)
    
    # Probar normalización
    print("1. Probando normalización de texto...")
    test_text = "Café con Acentos   Múltiples"
    normalized = BiologicalEntitiesEnhancer.normalize_text(test_text)
    print(f"   Original: '{test_text}'")
    print(f"   Normalizado: '{normalized}'")
    assert normalized == "cafe con acentos multiples"
    print("   ✅ Normalización OK")
    
    # Probar validación de organismo
    print("\n2. Probando validación de organismo...")
    valid_org = {
        "scientific_name": "Mus musculus",
        "common_name": "House mouse"
    }
    validated = BiologicalEntitiesEnhancer.validate_organism_data(valid_org)
    print(f"   Organismo válido: {validated['scientific_name']}")
    assert validated is not None
    print("   ✅ Validación de organismo OK")
    
    # Probar validación de gen
    print("\n3. Probando validación de gen...")
    valid_gene = {
        "symbol": "hsp70",
        "name": "Heat Shock Protein 70"
    }
    validated = BiologicalEntitiesEnhancer.validate_gene_data(valid_gene)
    print(f"   Gen validado: {validated['symbol']}")
    assert validated['symbol'] == "HSP70"  # Debería normalizar a mayúsculas
    print("   ✅ Validación de gen OK")
    
    # Probar extracción de entidades existentes
    print("\n4. Probando extracción de entidades...")
    enhancer = BiologicalEntitiesEnhancer()
    article = {
        "biological_entities": {
            "organisms": [{"scientific_name": "Mus musculus"}],
            "genes": [{"symbol": "HSP70"}],
            "proteins": [{"name": "Corticosterone"}]
        }
    }
    entities = enhancer.extract_existing_entities(article)
    print(f"   Entidades extraídas: {len(entities['organisms'])} organismos, "
          f"{len(entities['genes'])} genes, {len(entities['proteins'])} proteínas")
    assert len(entities['organisms']) == 1
    print("   ✅ Extracción de entidades OK")
    
    print("\n🎉 Todas las pruebas básicas pasaron correctamente!")


if __name__ == "__main__":
    print("🧬 Tests para BiologicalEntitiesEnhancer")
    print("=" * 80)
    
    # Ejecutar pruebas básicas
    run_basic_tests()
    
    print("\n" + "=" * 80)
    print("Para ejecutar tests completos con unittest:")
    print("python -m unittest test_bio_entities.py -v")

