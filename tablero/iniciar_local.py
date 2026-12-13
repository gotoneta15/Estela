import os
import sys

# Agregar la carpeta raíz del proyecto al path para importar tablero.app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tablero.app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
