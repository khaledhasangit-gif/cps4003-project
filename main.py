import sys

if __name__ == "__main__":
    # Run GUI by default; CLI only when you pass: python main.py cli
    if len(sys.argv) > 1 and sys.argv[1].lower() == "cli":
        from app.cli import run_cli
        run_cli()
    else:
        from app.gui import run_gui
        run_gui()
