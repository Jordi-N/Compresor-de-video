"""Gestor multimedia. Sin argumentos abre la ventana; con argumentos funciona por línea de comandos."""
import sys


def main():
    if len(sys.argv) > 1:
        from app.cli import main as cli
        return cli(sys.argv[1:])
    from app.ui.window import run
    return run()


if __name__ == "__main__":
    sys.exit(main())
