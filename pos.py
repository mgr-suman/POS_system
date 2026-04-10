#!/usr/bin/env python3
"""
POS System Launcher
Entry point script that provides a menu to choose CLI or GUI interface.
"""

import os
import sys


def main():
    """Main launcher."""
    print("=" * 50)
    print("  POS System Launcher")
    print("=" * 50)
    print()
    print("  [1] Command Line Interface (CLI)")
    print("  [2] Graphical User Interface (GUI)")
    print("  [3] Initialize Database")
    print("  [4] Run Tests")
    print("  [0] Exit")
    print()
    
    choice = input("Select option: ").strip()
    
    if choice == '1':
        print("\nStarting CLI...")
        os.system(f"{sys.executable} main.py")
    
    elif choice == '2':
        print("\nStarting GUI...")
        os.system(f"{sys.executable} gui.py")
    
    elif choice == '3':
        print("\nInitializing database...")
        os.system(f"{sys.executable} main.py --init")
    
    elif choice == '4':
        print("\nRunning tests...")
        os.system(f"{sys.executable} -m pytest tests/ -v")
    
    elif choice == '0':
        print("\nGoodbye!")
        sys.exit(0)
    
    else:
        print("\nInvalid choice.")


if __name__ == "__main__":
    main()
