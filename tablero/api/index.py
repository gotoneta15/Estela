import os
import sys

# Agregar la carpeta padre de 'tablero' al path para permitir importar tablero.app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tablero.app import create_app

app = create_app()
