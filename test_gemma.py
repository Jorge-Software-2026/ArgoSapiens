"""
test_gemma.py - Compara gemma3:4b vs gemma3:4b-it-qat
Ejecutar: python test_gemma.py
"""
from ollama import chat
import time
import os
import subprocess

print("=== TEST: comparar modelo normal vs QAT ===")
print()

# Buscar frames de varios bloques diferentes
base_frames = None
for root, dirs, files in os.walk("datos"):
    bloques = [d for d in dirs if d.startswith("bloque_")]
    if len(bloques) >= 3:
        base_frames = root
        break

if not base_frames:
    base_frames = input("Pega ruta a la carpeta 'frames': ").strip().strip('"')

bloques = sorted([d for d in os.listdir(base_frames)
                  if d.startswith("bloque_")])[:3]

prompt = """Estas observando una entrevista de trabajo.
Describe en 2-3 oraciones lo que observas. Escribe en espanol."""

def probar_modelo(modelo):
    print(f"\n--- Modelo: {modelo} ---")
    print("Liberando VRAM...")
    subprocess.run(["ollama", "stop", "gemma3:4b"], capture_output=True, timeout=10)
    subprocess.run(["ollama", "stop", "gemma3:4b-it-qat"], capture_output=True, timeout=10)
    time.sleep(2)
    for n, bloque in enumerate(bloques, 1):
        carpeta = os.path.join(base_frames, bloque)
        jpgs = sorted([os.path.join(carpeta, f)
                       for f in os.listdir(carpeta) if f.endswith(".jpg")])[:5]
        t = time.time()
        try:
            res = chat(
                model=modelo,
                messages=[{"role": "user", "content": prompt, "images": jpgs}],
                keep_alive="10m"
            )
            print(f"  {bloque}: {time.time()-t:.1f}s")
        except Exception as e:
            print(f"  {bloque}: Error {e}")

# Probar el normal
probar_modelo("gemma3:4b")

# Probar el QAT
probar_modelo("gemma3:4b-it-qat")

print()
print("=== INTERPRETACION ===")
print("Si el QAT da bloques rapidos (~5s) y el normal lentos (~90s):")
print("  -> El QAT resuelve el problema. Cambiamos a ese modelo.")
print("Si ambos lentos:")
print("  -> El QAT no ayuda. Toca downgrade de Ollama.")
print()
input("Presiona Enter para salir...")
