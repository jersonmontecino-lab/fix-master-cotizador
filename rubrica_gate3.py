"""Rúbrica del Gate 3 escrita como datos.

Cada criterio dice cuánto pesa y qué fuentes (comprobaciones de verificar_gate3.py) lo
respaldan. Los no compensables reprueban aunque el puntaje alcance el umbral.
"""
UMBRAL = 60

CRITERIOS = [
    {"id": "C1", "nombre": "Alcance y decisiones", "peso": 10, "fuentes": ["ficha", "decisiones"]},
    {"id": "C2", "nombre": "Solución funcionando de punta a punta", "peso": 25,
     "fuentes": ["frio", "demo", "stack", "ejecucion"]},
    {"id": "C3", "nombre": "Uso responsable de la IA", "peso": 15, "fuentes": ["mitigaciones", "ia"]},
    {"id": "C4", "nombre": "Servicio, API y contenedores", "peso": 15,
     "fuentes": ["servicio", "api_md", "dockerfile", "compose"]},
    {"id": "C5", "nombre": "Pruebas y matriz", "peso": 10, "fuentes": ["pytest", "matriz", "parciales"]},
    {"id": "C6", "nombre": "Riesgos, secretos y registro", "peso": 10,
     "fuentes": ["riesgos", "secretos", "registro"]},
    {"id": "C7", "nombre": "Documentación y transferencia", "peso": 5, "fuentes": ["readme", "transferencia"]},
    {"id": "C8", "nombre": "Defensa y demostración", "peso": 10, "fuentes": ["guion", "demo", "respaldo"]},
]

NO_COMPENSABLES = [
    {"id": "NC-1", "nombre": "La solución corre de punta a punta", "fuentes": ["frio", "demo", "stack", "ejecucion"]},
    {"id": "NC-2", "nombre": "El servicio cumple su contrato", "fuentes": ["servicio"]},
    {"id": "NC-3", "nombre": "Demostración en vivo", "fuentes": [],
     "evaluador": "Que la demostracion corra en vivo, en la defensa."},
    {"id": "NC-4", "nombre": "Sin secretos y con datos simulados", "fuentes": ["secretos"],
     "evaluador": "Que los datos del corpus sean simulados."},
]

ENTREGABLES = [
    ("Codigo y contenedor", ["Dockerfile", "compose.yaml", "servicio/main.py"]),
    ("README tecnico", ["README.md"]),
    ("Matrices", ["docs/matriz_pruebas.md", "docs/matriz_riesgos.md"]),
    ("Demo en vivo", ["ensayo_demo.py", "docs/demo_respaldo.md"]),
    ("Presentacion ejecutiva", ["docs/defensa.md"]),
]

assert sum(c["peso"] for c in CRITERIOS) == 100
