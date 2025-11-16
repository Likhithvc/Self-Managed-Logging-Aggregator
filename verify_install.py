"""
Installation Verification Script
Run this to verify that the AI Log Aggregator is properly set up
"""
import sys
from pathlib import Path


def check_python_version():
    """Check Python version"""
    version = sys.version_info
    print(f"✓ Python {version.major}.{version.minor}.{version.micro}")
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("  ⚠ Warning: Python 3.8+ recommended")
        return False
    return True


def check_dependencies():
    """Check required dependencies"""
    required_packages = [
        'fastapi',
        'uvicorn',
        'pydantic',
        'sqlalchemy',
        'sklearn',
        'numpy',
        'pandas',
        'loguru',
        'prometheus_client',
        'psutil',
        'aiofiles',
        'httpx',
        'aiohttp'
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"✓ {package}")
        except ImportError:
            print(f"✗ {package} - MISSING")
            missing.append(package)
    
    return len(missing) == 0


def check_directories():
    """Check required directories"""
    required_dirs = [
        'src',
        'config',
        'deployment',
        'tests',
        'venv'
    ]
    
    all_exist = True
    for dir_name in required_dirs:
        dir_path = Path(dir_name)
        if dir_path.exists():
            print(f"✓ {dir_name}/")
        else:
            print(f"✗ {dir_name}/ - MISSING")
            all_exist = False
    
    return all_exist


def check_files():
    """Check required files"""
    required_files = [
        'requirements.txt',
        'config/config.yaml',
        '.env.example',
        'src/main.py',
        'Dockerfile',
        'docker-compose.yml'
    ]
    
    all_exist = True
    for file_name in required_files:
        file_path = Path(file_name)
        if file_path.exists():
            print(f"✓ {file_name}")
        else:
            print(f"✗ {file_name} - MISSING")
            all_exist = False
    
    return all_exist


def main():
    """Main verification function"""
    print("=" * 60)
    print("AI-Driven Log Aggregator - Installation Verification")
    print("=" * 60)
    
    print("\n1. Checking Python Version...")
    python_ok = check_python_version()
    
    print("\n2. Checking Dependencies...")
    deps_ok = check_dependencies()
    
    print("\n3. Checking Directories...")
    dirs_ok = check_directories()
    
    print("\n4. Checking Files...")
    files_ok = check_files()
    
    print("\n" + "=" * 60)
    if python_ok and deps_ok and dirs_ok and files_ok:
        print("✓ Installation verification PASSED!")
        print("\nYou can now run the application:")
        print("  python src/main.py")
        print("\nOr generate sample logs first:")
        print("  python src/utils/log_generator.py")
    else:
        print("✗ Installation verification FAILED!")
        print("\nPlease fix the issues above and try again.")
        print("\nTo install missing dependencies:")
        print("  pip install -r requirements.txt")
    print("=" * 60)
    
    return python_ok and deps_ok and dirs_ok and files_ok


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
