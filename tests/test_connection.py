import asyncio
from neo4j import AsyncGraphDatabase

async def test():
    uri = "neo4j://localhost:7687"
    user = "neo4j"
    password = "12345678"

    driver = AsyncGraphDatabase.driver(uri, auth=(user, password))

    try:
        # Verificar conectividad
        await driver.verify_connectivity()
        print("✅ Conexión a Neo4j exitosa!")

        # Ejecutar un query de prueba
        async with driver.session(database="neo4j") as session:
            result = await session.run("RETURN 'Hola desde Neo4j!' AS msg")
            record = await result.single()
            print("📢 Mensaje:", record["msg"])

    except Exception as e:
        print("❌ Error al conectar:", e)
    finally:
        await driver.close()

if __name__ == "__main__":
    asyncio.run(test())
