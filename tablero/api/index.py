import sys
import os

# Añadir la raíz del proyecto al path para poder importar tablero.app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tablero.app import create_app

app = create_app()
