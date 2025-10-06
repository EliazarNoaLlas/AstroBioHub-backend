#!/usr/bin/env python3
"""
Script para configurar la nueva búsqueda semántica con BM25 + Semantic Expansion

Este script instala las dependencias necesarias y descarga los recursos de NLTK.
"""

import subprocess
import sys
import os

def install_dependencies():
    """Instala las dependencias necesarias para la búsqueda semántica BM25"""
    print("📦 Instalando dependencias para búsqueda semántica BM25...")
    
    dependencies = [
        "rank-bm25",
        "nltk"
    ]
    
    for dep in dependencies:
        try:
            print(f"Instalando {dep}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
            print(f"✅ {dep} instalado correctamente")
        except subprocess.CalledProcessError as e:
            print(f"❌ Error instalando {dep}: {e}")
            return False
    
    return True

def download_nltk_resources():
    """Descarga los recursos necesarios de NLTK"""
    print("\n🧠 Descargando recursos de NLTK...")
    
    try:
        import nltk
        
        resources = [
            "wordnet",
            "omw-1.4",
            "punkt",
            "stopwords"
        ]
        
        for resource in resources:
            try:
                print(f"Descargando {resource}...")
                nltk.download(resource, quiet=True)
                print(f"✅ {resource} descargado correctamente")
            except Exception as e:
                print(f"⚠️ Error descargando {resource}: {e}")
        
        return True
        
    except ImportError:
        print("❌ NLTK no está instalado")
        return False

def test_installation():
    """Prueba que la instalación funcione correctamente"""
    print("\n🧪 Probando la instalación...")
    
    try:
        from rank_bm25 import BM25Okapi
        from nltk.corpus import wordnet as wn
        import nltk
        
        print("✅ rank-bm25 importado correctamente")
        print("✅ nltk.corpus.wordnet importado correctamente")
        
        # Probar BM25 básico
        corpus = [
            ["hello", "world"],
            ["hello", "python"],
            ["python", "programming"]
        ]
        bm25 = BM25Okapi(corpus)
        scores = bm25.get_scores(["hello", "world"])
        print(f"✅ BM25 funcionando: {len(scores)} puntajes calculados")
        
        # Probar WordNet
        synsets = wn.synsets("programming")
        print(f"✅ WordNet funcionando: {len(synsets)} synsets para 'programming'")
        
        return True
        
    except Exception as e:
        print(f"❌ Error en la prueba: {e}")
        return False

def main():
    """Función principal de configuración"""
    print("🚀 Configuración de Búsqueda Semántica BM25")
    print("=" * 50)
    
    success = True
    
    # 1. Instalar dependencias
    if not install_dependencies():
        success = False
        print("❌ Falló la instalación de dependencias")
    
    # 2. Descargar recursos NLTK
    if success and not download_nltk_resources():
        success = False
        print("❌ Falló la descarga de recursos NLTK")
    
    # 3. Probar instalación
    if success and not test_installation():
        success = False
        print("❌ Falló la prueba de instalación")
    
    # Resultado final
    print("\n" + "=" * 50)
    if success:
        print("🎉 ¡Configuración completada exitosamente!")
        print("\n💡 Próximos pasos:")
        print("   1. Reinicia tu servidor FastAPI")
        print("   2. Prueba la búsqueda semántica:")
        print("      POST /api/v1/search/search/")
        print("      {")
        print('        "query": "How does weightlessness affect bone density?",')
        print('        "mode": "semantic",')
        print('        "limit": 10')
        print("      }")
    else:
        print("❌ Configuración falló. Revisa los errores anteriores.")
        print("\n🔧 Solución manual:")
        print("   1. pip install rank-bm25 nltk")
        print("   2. python -c \"import nltk; nltk.download('wordnet'); nltk.download('omw-1.4')\"")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n⏹️ Configuración interrumpida por el usuario")
    except Exception as e:
        print(f"\n❌ Error general: {e}")
    
    print("\n✅ Script finalizado")

