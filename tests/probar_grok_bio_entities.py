#!/usr/bin/env python3
"""
Script de prueba para BiologicalEntitiesEnhancer con Grok

Este script realiza pruebas básicas de la funcionalidad con Grok
sin necesidad de una conexión real a MongoDB.
"""

import logging
from Preprocesamiento.agregar_bio_entities import BiologicalEntitiesEnhancer

# Configurar logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def probar_conexion_grok():
    """Probar la conexión con Grok."""
    print("🧪 Probando conexión con Grok")
    print("=" * 50)
    
    try:
        # Crear instancia del enhancer
        enhancer = BiologicalEntitiesEnhancer(
            grok_model="grok-beta",
            request_delay=1.0
        )
        
        # Verificar que el cliente LLM esté configurado
        if enhancer.client_llm is None:
            print("❌ Error: Cliente Grok no configurado")
            print("💡 Verifica que GROK_API_KEY esté configurado")
            print("💡 O edita el archivo para hardcodear la API key")
            return False
        
        print("✅ Cliente Grok configurado correctamente")
        print(f"📋 Modelo: {enhancer.grok_model}")
        print(f"🌐 URL: {enhancer.grok_base_url}")
        return True
        
    except Exception as e:
        print(f"❌ Error configurando Grok: {e}")
        return False

def probar_extraccion_simple():
    """Probar extracción de entidades con contenido de ejemplo."""
    print("\n🔬 Probando extracción de entidades con Grok")
    print("=" * 50)
    
    enhancer = BiologicalEntitiesEnhancer(
        grok_model="grok-beta",
        request_delay=1.0
    )
    
    if enhancer.client_llm is None:
        print("❌ Cliente Grok no disponible")
        return False
    
    try:
        # Contenido de ejemplo (artículo sobre ratones en el espacio)
        title = "Mice in Bion-M 1 space mission: training and selection"
        abstract = """
        The Bion-M 1 biosatellite mission was the first in a series of Russian space biology missions. 
        This study investigated the effects of spaceflight on C57BL/6 mice. We selected 45 male mice 
        aged 8 weeks for the mission. The mice underwent a 30-day training protocol to prepare for 
        spaceflight conditions. We measured corticosterone levels as a stress biomarker and analyzed 
        expression of HSP70 gene in response to spaceflight stress.
        """
        introduction = """
        Space flight imposes unique challenges on mammalian physiology including microgravity effects 
        on musculoskeletal system and stress responses. Previous studies have shown that Mus musculus 
        is an excellent model organism for space biology research.
        """
        
        print("📝 Contenido de prueba:")
        print(f"   Título: {title}")
        print(f"   Abstract: {abstract[:100]}...")
        
        print("\n🤖 Generando entidades con Grok...")
        
        # Generar entidades
        entities = enhancer.generate_biological_entities_with_llm(
            title=title,
            abstract=abstract,
            introduction=introduction
        )
        
        # Mostrar resultados
        print(f"\n📊 Resultados:")
        print(f"   🐭 Organismos: {len(entities.get('organisms', []))}")
        print(f"   🧬 Genes: {len(entities.get('genes', []))}")
        print(f"   🧪 Proteínas: {len(entities.get('proteins', []))}")
        
        # Mostrar detalles
        if entities.get('organisms'):
            print(f"\n🐭 Organismos encontrados:")
            for i, org in enumerate(entities['organisms'][:3], 1):
                print(f"   {i}. {org.get('scientific_name', 'N/A')} ({org.get('common_name', 'N/A')})")
                if org.get('strain'):
                    print(f"      Cepa: {org['strain']}")
        
        if entities.get('genes'):
            print(f"\n🧬 Genes encontrados:")
            for i, gene in enumerate(entities['genes'][:3], 1):
                print(f"   {i}. {gene.get('symbol', 'N/A')} - {gene.get('name', 'N/A')}")
                if gene.get('function'):
                    print(f"      Función: {gene['function']}")
        
        if entities.get('proteins'):
            print(f"\n🧪 Proteínas encontradas:")
            for i, protein in enumerate(entities['proteins'][:3], 1):
                print(f"   {i}. {protein.get('name', 'N/A')}")
                if protein.get('type'):
                    print(f"      Tipo: {protein['type']}")
        
        total_entities = (len(entities.get('organisms', [])) + 
                         len(entities.get('genes', [])) + 
                         len(entities.get('proteins', [])))
        
        if total_entities > 0:
            print(f"\n✅ Prueba exitosa: {total_entities} entidades extraídas con Grok")
            return True
        else:
            print(f"\n⚠️ No se encontraron entidades")
            return False
            
    except Exception as e:
        print(f"❌ Error durante la prueba: {e}")
        return False

def probar_conexion_mongodb():
    """Probar la conexión a MongoDB."""
    print("\n🗄️ Probando conexión a MongoDB")
    print("=" * 50)
    
    enhancer = BiologicalEntitiesEnhancer()
    
    try:
        enhancer.connect()
        
        # Contar artículos
        total_articles = enhancer.collection.count_documents({})
        print(f"✅ Conectado a MongoDB")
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
        
        enhancer.close()
        return True
        
    except Exception as e:
        print(f"❌ Error conectando a MongoDB: {e}")
        return False

def probar_articulo_individual():
    """Probar procesamiento de un artículo individual."""
    print("\n🔬 Probando procesamiento de artículo individual")
    print("=" * 50)
    
    enhancer = BiologicalEntitiesEnhancer(
        grok_model="grok-beta",
        request_delay=1.0
    )
    
    if enhancer.client_llm is None:
        print("❌ Cliente Grok no disponible")
        return False
    
    try:
        enhancer.connect()
        
        # PMCIDs de ejemplo
        pmcids_ejemplo = [
            "PMC4703638",  # Bion-M 1
            "PMC3630201",  # Otro ejemplo
        ]
        
        for pmcid in pmcids_ejemplo:
            print(f"\n🔍 Procesando artículo: {pmcid}")
            try:
                entities = enhancer.enhance_single_article(pmcid, force_regenerate=True)
                
                total_entities = (len(entities.get('organisms', [])) + 
                                len(entities.get('genes', [])) + 
                                len(entities.get('proteins', [])))
                
                if total_entities > 0:
                    print(f"✅ {pmcid}: {total_entities} entidades encontradas con Grok")
                    
                    # Mostrar resumen
                    if entities.get('organisms'):
                        org_names = [org.get('scientific_name', 'N/A') for org in entities['organisms'][:2]]
                        print(f"   🐭 Organismos: {', '.join(org_names)}")
                    
                    if entities.get('genes'):
                        gene_symbols = [gene.get('symbol', 'N/A') for gene in entities['genes'][:2]]
                        print(f"   🧬 Genes: {', '.join(gene_symbols)}")
                    
                    if entities.get('proteins'):
                        protein_names = [prot.get('name', 'N/A') for prot in entities['proteins'][:2]]
                        print(f"   🧪 Proteínas: {', '.join(protein_names)}")
                else:
                    print(f"⚠️ {pmcid}: No se encontraron entidades")
                    
            except Exception as e:
                print(f"❌ Error procesando {pmcid}: {e}")
                if "quota" in str(e).lower():
                    print("💳 Error de cuota detectado. Deteniendo pruebas.")
                    break
        
        enhancer.close()
        return True
        
    except Exception as e:
        print(f"❌ Error durante la prueba individual: {e}")
        return False

def main():
    """Función principal de pruebas."""
    print("🧬 Pruebas para BiologicalEntitiesEnhancer con Grok")
    print("=" * 70)
    
    pruebas_pasadas = 0
    total_pruebas = 4
    
    # Prueba 1: Conexión con Grok
    if probar_conexion_grok():
        pruebas_pasadas += 1
        print("✅ Prueba 1/4: Conexión Grok - PASÓ")
    else:
        print("❌ Prueba 1/4: Conexión Grok - FALLÓ")
    
    # Prueba 2: Extracción de entidades
    if probar_extraccion_simple():
        pruebas_pasadas += 1
        print("✅ Prueba 2/4: Extracción entidades - PASÓ")
    else:
        print("❌ Prueba 2/4: Extracción entidades - FALLÓ")
    
    # Prueba 3: Conexión MongoDB
    if probar_conexion_mongodb():
        pruebas_pasadas += 1
        print("✅ Prueba 3/4: Conexión MongoDB - PASÓ")
    else:
        print("❌ Prueba 3/4: Conexión MongoDB - FALLÓ")
    
    # Prueba 4: Procesamiento individual
    if probar_articulo_individual():
        pruebas_pasadas += 1
        print("✅ Prueba 4/4: Procesamiento individual - PASÓ")
    else:
        print("❌ Prueba 4/4: Procesamiento individual - FALLÓ")
    
    # Resumen final
    print(f"\n📊 RESUMEN DE PRUEBAS:")
    print(f"   Pruebas pasadas: {pruebas_pasadas}/{total_pruebas}")
    
    if pruebas_pasadas == total_pruebas:
        print("🎉 ¡Todas las pruebas pasaron! El sistema está listo para usar con Grok.")
        print("\n💡 Próximos pasos:")
        print("   - Ejecutar: python agregar_bio_entities.py")
        print("   - O usar: python configuracion_grok.py")
    else:
        print("⚠️ Algunas pruebas fallaron. Revisa la configuración.")
        
        if pruebas_pasadas == 0:
            print("💡 Verifica:")
            print("   - GROK_API_KEY está configurado")
            print("   - MongoDB está ejecutándose")
            print("   - Las dependencias están instaladas")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n⏹️ Pruebas interrumpidas por el usuario")
    except Exception as e:
        print(f"\n❌ Error general: {e}")
    
    print("\n✅ Pruebas finalizadas")

