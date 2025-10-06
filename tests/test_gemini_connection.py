"""
Script de prueba para verificar la conexión con Gemini
"""
import asyncio
import os
from app.services.gemini_service import GeminiService

async def test_gemini_connection():
    """Prueba la conexión con Gemini"""
    try:
        print("🔍 Probando conexión con Gemini...")
        
        # Verificar API key
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            print("❌ GEMINI_API_KEY no está configurada")
            return False
        
        print(f"✅ API Key encontrada: {api_key[:10]}...")
        
        # Crear servicio
        gemini_service = GeminiService()
        
        # Probar generación de texto simple
        print("🧪 Probando generación de texto...")
        response = await gemini_service.generate_text("Hello, this is a test.")
        print(f"✅ Respuesta recibida: {response[:100]}...")
        
        # Probar generación de JSON
        print("🧪 Probando generación de JSON...")
        json_response = await gemini_service.generate_json("""
        Responde con un JSON simple:
        {
            "test": "success",
            "message": "Gemini is working"
        }
        """)
        print(f"✅ JSON recibido: {json_response}")
        
        print("🎉 ¡Gemini está funcionando correctamente!")
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    asyncio.run(test_gemini_connection())

