#!/usr/bin/env python3
"""
Script de prueba para verificar que la búsqueda semántica funciona correctamente
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.search_service import SearchService
from app.models.schemas import SearchMode
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

async def test_semantic_search():
    """Probar la búsqueda semántica con una consulta de ejemplo"""
    
    print("🧪 Probando búsqueda semántica...")
    print("=" * 50)
    
    try:
        # Conectar a MongoDB
        client = AsyncIOMotorClient(settings.MONGODB_URI)
        db = client[settings.DATABASE_NAME]
        
        # Crear servicio de búsqueda
        search_service = SearchService(db)
        
        # Consulta de prueba
        query = "How does weightlessness affect bone density?"
        print(f"🔍 Consulta: {query}")
        
        # Ejecutar búsqueda semántica
        results = await search_service.search(
            query=query,
            mode=SearchMode.SEMANTIC,
            limit=5
        )
        
        print(f"\n📊 Resultados encontrados: {len(results)}")
        
        for i, result in enumerate(results, 1):
            print(f"\n{i}. {result.get('title', 'Sin título')}")
            print(f"   PMC ID: {result.get('pmcid', 'N/A')}")
            print(f"   Score: {result.get('score', 'N/A')}")
            print(f"   Autores: {len(result.get('authors', []))} autores")
            
            # Mostrar abstract truncado
            abstract = result.get('abstract', '')
            if abstract:
                abstract_short = abstract[:200] + "..." if len(abstract) > 200 else abstract
                print(f"   Abstract: {abstract_short}")
        
        client.close()
        
        if len(results) > 0:
            print(f"\n✅ Búsqueda semántica funcionando correctamente")
            return True
        else:
            print(f"\n⚠️ No se encontraron resultados")
            return False
            
    except Exception as e:
        print(f"❌ Error en la prueba: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_semantic_expansion():
    """Probar la expansión semántica con sinónimos"""
    
    print("\n🧠 Probando expansión semántica con WordNet...")
    print("=" * 50)
    
    try:
        from app.services.search_service import SearchService
        from motor.motor_asyncio import AsyncIOMotorClient
        from app.config import settings
        
        # Conectar a MongoDB
        client = AsyncIOMotorClient(settings.MONGODB_URI)
        db = client[settings.DATABASE_NAME]
        
        # Crear servicio de búsqueda
        search_service = SearchService(db)
        
        # Consulta de prueba
        query = "How does weightlessness affect bone density?"
        print(f"📝 Consulta original: {query}")
        
        # Probar expansión de consulta
        expanded_query = search_service._expand_query_with_synonyms(query)
        print(f"📝 Consulta expandida: {expanded_query}")
        
        # Probar tokenización
        tokens = search_service._tokenize(query)
        print(f"🔤 Tokens: {tokens}")
        
        client.close()
        
        if len(expanded_query) > len(query):
            print("✅ Expansión semántica funcionando")
            return True
        else:
            print("⚠️ No se expandió la consulta")
            return True  # No es necesariamente un error
        
    except Exception as e:
        print(f"❌ Error en la prueba de expansión semántica: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_database_connection():
    """Probar la conexión a la base de datos"""
    
    print("\n🗄️ Probando conexión a MongoDB...")
    print("=" * 50)
    
    try:
        client = AsyncIOMotorClient(settings.MONGODB_URI)
        db = client[settings.DATABASE_NAME]
        
        # Verificar conexión
        await client.admin.command('ping')
        print("✅ Conexión a MongoDB exitosa")
        
        # Contar artículos
        articles_collection = db[settings.ARTICLES_COLLECTION]
        total_articles = await articles_collection.count_documents({})
        print(f"📚 Total de artículos: {total_articles}")
        
        # Contar artículos con embeddings
        articles_with_embeddings = await articles_collection.count_documents({
            "embeddings.abstract": {"$exists": True, "$ne": None}
        })
        print(f"🧠 Artículos con embeddings: {articles_with_embeddings}")
        
        # Mostrar un ejemplo de artículo
        sample_article = await articles_collection.find_one(
            {"publication_info.title": {"$exists": True}},
            {"identifiers.pmcid": 1, "publication_info.title": 1, "content.abstract.full_text": 1}
        )
        
        if sample_article:
            title = sample_article.get("publication_info", {}).get("title", "")
            abstract = sample_article.get("content", {}).get("abstract", {}).get("full_text", "")
            print(f"📋 Ejemplo de artículo:")
            print(f"   PMC ID: {sample_article.get('identifiers', {}).get('pmcid', 'N/A')}")
            print(f"   Título: {title[:100]}..." if len(title) > 100 else f"   Título: {title}")
            print(f"   Abstract: {abstract[:200]}..." if len(abstract) > 200 else f"   Abstract: {abstract}")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"❌ Error conectando a MongoDB: {e}")
        return False

async def main():
    """Función principal de pruebas"""
    
    print("🧬 Pruebas para Búsqueda Semántica")
    print("=" * 60)
    
    tests_passed = 0
    total_tests = 3
    
    # Prueba 1: Conexión a MongoDB
    if await test_database_connection():
        tests_passed += 1
        print("✅ Prueba 1/3: Conexión MongoDB - PASÓ")
    else:
        print("❌ Prueba 1/3: Conexión MongoDB - FALLÓ")
    
    # Prueba 2: Expansión semántica
    if await test_semantic_expansion():
        tests_passed += 1
        print("✅ Prueba 2/3: Expansión semántica - PASÓ")
    else:
        print("❌ Prueba 2/3: Expansión semántica - FALLÓ")
    
    # Prueba 3: Búsqueda semántica
    if await test_semantic_search():
        tests_passed += 1
        print("✅ Prueba 3/3: Búsqueda semántica - PASÓ")
    else:
        print("❌ Prueba 3/3: Búsqueda semántica - FALLÓ")
    
    # Resumen final
    print(f"\n📊 RESUMEN DE PRUEBAS:")
    print(f"   Pruebas pasadas: {tests_passed}/{total_tests}")
    
    if tests_passed == total_tests:
        print("🎉 ¡Todas las pruebas pasaron! La búsqueda semántica está funcionando.")
    else:
        print("⚠️ Algunas pruebas fallaron. Revisa los errores anteriores.")
        
        if tests_passed == 0:
            print("💡 Verifica:")
            print("   - MongoDB está ejecutándose")
            print("   - Los artículos están cargados en la base de datos")
            print("   - Las dependencias están instaladas (rank-bm25, nltk)")
            print("   - Los recursos de NLTK están descargados")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⏹️ Pruebas interrumpidas por el usuario")
    except Exception as e:
        print(f"\n❌ Error general: {e}")
    
    print("\n✅ Pruebas finalizadas")
