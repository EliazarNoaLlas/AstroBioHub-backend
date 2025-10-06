#!/usr/bin/env python3
"""
Script simple para probar la funcionalidad de BiologicalEntitiesEnhancer

Este script prueba la extracción de entidades biológicas en un artículo específico.
"""

import logging
from Preprocesamiento.agregar_bio_entities import BiologicalEntitiesEnhancer

# Configurar logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def probar_extraccion_individual():
    """Probar extracción de entidades en un artículo individual."""
    print("🧬 Probando extracción de entidades biológicas")
    print("=" * 60)
    
    # Crear instancia del enhancer
    enhancer = BiologicalEntitiesEnhancer(
        openai_model="gpt-3.5-turbo"
    )
    
    try:
        # Conectar a la base de datos
        enhancer.connect()
        
        # Probar con un artículo específico (puedes cambiar el PMCID)
        pmcid = "PMC4703638"  # Artículo de Bion-M 1 como ejemplo
        print(f"🔍 Procesando artículo: {pmcid}")
        
        # Extraer entidades (force_regenerate=True para forzar nueva extracción)
        entities = enhancer.enhance_single_article(pmcid, force_regenerate=True)
        
        # Mostrar resultados
        print(f"\n📊 Resultados para {pmcid}:")
        print(f"  🐭 Organismos encontrados: {len(entities.get('organisms', []))}")
        print(f"  🧬 Genes encontrados: {len(entities.get('genes', []))}")
        print(f"  🧪 Proteínas encontradas: {len(entities.get('proteins', []))}")
        
        # Mostrar detalles de las entidades encontradas
        if entities.get('organisms'):
            print(f"\n🐭 Organismos:")
            for i, org in enumerate(entities['organisms'][:3], 1):  # Mostrar máximo 3
                print(f"  {i}. {org.get('scientific_name', 'N/A')} ({org.get('common_name', 'N/A')})")
                if org.get('strain'):
                    print(f"     Cepa: {org['strain']}")
        
        if entities.get('genes'):
            print(f"\n🧬 Genes:")
            for i, gene in enumerate(entities['genes'][:3], 1):  # Mostrar máximo 3
                print(f"  {i}. {gene.get('symbol', 'N/A')} - {gene.get('name', 'N/A')}")
                if gene.get('function'):
                    print(f"     Función: {gene['function']}")
        
        if entities.get('proteins'):
            print(f"\n🧪 Proteínas:")
            for i, protein in enumerate(entities['proteins'][:3], 1):  # Mostrar máximo 3
                print(f"  {i}. {protein.get('name', 'N/A')}")
                if protein.get('type'):
                    print(f"     Tipo: {protein['type']}")
                if protein.get('function'):
                    print(f"     Función: {protein['function']}")
        
        total_entities = (len(entities.get('organisms', [])) + 
                         len(entities.get('genes', [])) + 
                         len(entities.get('proteins', [])))
        
        if total_entities > 0:
            print(f"\n✅ Extracción exitosa: {total_entities} entidades biológicas encontradas")
        else:
            print(f"\n⚠️ No se encontraron entidades biológicas en este artículo")
        
    except Exception as e:
        logging.error(f"❌ Error durante la prueba: {e}")
    finally:
        enhancer.close()

def probar_estadisticas_generales():
    """Mostrar estadísticas generales de la base de datos."""
    print("\n📊 Estadísticas generales de la base de datos")
    print("=" * 60)
    
    enhancer = BiologicalEntitiesEnhancer()
    
    try:
        enhancer.connect()
        
        # Contar artículos totales
        total_articles = enhancer.collection.count_documents({})
        print(f"📚 Total de artículos: {total_articles}")
        
        # Contar artículos con entidades biológicas
        articles_with_entities = enhancer.collection.count_documents({
            "$and": [
                {"biological_entities": {"$exists": True}},
                {"$or": [
                    {"biological_entities.organisms": {"$not": {"$size": 0}}},
                    {"biological_entities.genes": {"$not": {"$size": 0}}},
                    {"biological_entities.proteins": {"$not": {"$size": 0}}}
                ]}
            ]
        })
        
        print(f"🧬 Artículos con entidades biológicas: {articles_with_entities}")
        print(f"📝 Artículos sin entidades: {total_articles - articles_with_entities}")
        
        # Mostrar algunos ejemplos de PMCIDs
        sample_articles = list(enhancer.collection.find(
            {"biological_entities": {"$exists": True}},
            {"identifiers.pmcid": 1, "biological_entities": 1}
        ).limit(5))
        
        if sample_articles:
            print(f"\n📋 Ejemplos de artículos con entidades:")
            for article in sample_articles:
                pmcid = article.get("identifiers", {}).get("pmcid", "N/A")
                bio_entities = article.get("biological_entities", {})
                org_count = len(bio_entities.get("organisms", []))
                gene_count = len(bio_entities.get("genes", []))
                protein_count = len(bio_entities.get("proteins", []))
                print(f"  • {pmcid}: {org_count} organismos, {gene_count} genes, {protein_count} proteínas")
        
    except Exception as e:
        logging.error(f"❌ Error obteniendo estadísticas: {e}")
    finally:
        enhancer.close()

if __name__ == "__main__":
    print("🧬 Script de prueba para BiologicalEntitiesEnhancer")
    print("=" * 80)
    
    try:
        # Mostrar estadísticas generales primero
        probar_estadisticas_generales()
        
        # Preguntar si quiere procesar un artículo específico
        print(f"\n¿Deseas procesar un artículo específico? (y/n)")
        response = input().lower().strip()
        
        if response in ['y', 'yes', 'sí', 'si']:
            probar_extraccion_individual()
        else:
            print("👋 Prueba completada. ¡Hasta luego!")
            
    except KeyboardInterrupt:
        print("\n⏹️ Prueba interrumpida por el usuario")
    except Exception as e:
        logging.error(f"❌ Error general: {e}")
    
    print("\n✅ Prueba finalizada")

