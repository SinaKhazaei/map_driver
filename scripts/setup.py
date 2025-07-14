import os
import subprocess
import sys
import venv
from pathlib import Path

def create_venv(venv_dir: Path) -> None:
    """
    Create a Python virtual environment at the specified directory.

    Args:
        venv_dir (Path): The directory where the virtual environment will be created.
    """
    venv.EnvBuilder(with_pip=True).create(venv_dir)

def run_pip_install(venv_dir: Path) -> None:
    """
    Install the current package in editable mode using pip within the virtual environment.

    Args:
        venv_dir (Path): The directory of the virtual environment.
    """
    pip_exe: Path = venv_dir / ("Scripts" if os.name == "nt" else "bin") / "pip"
    python_exe: Path = venv_dir / ("Scripts" if os.name == "nt" else "bin") / "python"
    try:
        subprocess.check_call([str(python_exe), "-m", "pip", "install", "--upgrade", "pip"])
        subprocess.check_call([str(pip_exe), "install", "-e", ".[dev]"])
    except subprocess.CalledProcessError as e:
        print("Pip installation failed. Check pyproject.toml or pip output above.")
        sys.exit(e.returncode)

def main() -> None:
    """
    Main function to set up the development environment:
    - Creates a virtual environment.
    - Installs the package in editable mode using pip.
    """
    project_root: Path = Path(__file__).resolve().parent.parent
    venv_dir: Path = project_root / ".venv"

    print("[1/3] Creating virtual environment...")
    create_venv(venv_dir)

    print("[2/3] Installing package in editable mode with dev dependencies...")
    run_pip_install(venv_dir)
    
    print("[3/3] Development environment setup complete.")

if __name__ == "__main__":
    main()