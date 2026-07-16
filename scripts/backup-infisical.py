#!/usr/bin/env python3
"""Backup Infisical data to 7z archive.

Creates compressed backup of:
- secrets/aisix.env
- secrets/infisical.env
- data/infisical-db/

Usage:
  python3 scripts/backup-infisical.py
  python3 scripts/backup-infisical.py --output backups/
"""

import os
import sys
import shutil
import argparse
from datetime import datetime
from pathlib import Path

try:
    import py7zr
except ImportError:
    print("ERROR: py7zr not installed. Run: pip install py7zr")
    sys.exit(1)


def backup(output_dir, project_root, reset=False):
    """Create 7z backup archive."""
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    archive_name = f"infisical_backup_{timestamp}.7z"
    archive_path = os.path.join(output_dir, archive_name)
    
    files_to_backup = [
        "secrets/aisix.env",
        "secrets/infisical.env",
        "data/infisical-db"
    ]
    
    existing_files = []
    for file_path in files_to_backup:
        full_path = os.path.join(project_root, file_path)
        if os.path.exists(full_path):
            existing_files.append(file_path)
        else:
            print(f"WARNING: {file_path} not found, skipping")
    
    if not existing_files:
        print("ERROR: No files to backup")
        sys.exit(1)
    
    print(f"Backing up to {archive_path}...")
    print(f"Files: {', '.join(existing_files)}")
    
    try:
        with py7zr.SevenZipFile(archive_path, 'w') as archive:
            for file_path in existing_files:
                full_path = os.path.join(project_root, file_path)
                if os.path.isfile(full_path):
                    archive.write(full_path, file_path)
                elif os.path.isdir(full_path):
                    for root, dirs, files in os.walk(full_path):
                        for file in files:
                            abs_path = os.path.join(root, file)
                            arc_name = os.path.relpath(abs_path, project_root)
                            archive.write(abs_path, arc_name)
        
        size_mb = os.path.getsize(archive_path) / (1024 * 1024)
        print(f"\nBackup created: {archive_path}")
        print(f"Size: {size_mb:.2f} MB")
        
        if reset:
            print("\nRemoving backed up files...")
            for file_path in existing_files:
                full_path = os.path.join(project_root, file_path)
                if os.path.isfile(full_path):
                    os.remove(full_path)
                    print(f"  Removed: {file_path}")
                elif os.path.isdir(full_path):
                    shutil.rmtree(full_path)
                    print(f"  Removed: {file_path}/")
        
    except Exception as e:
        print(f"ERROR: Backup failed: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Backup Infisical data")
    parser.add_argument("--output", default="backups", help="Output directory (default: backups/)")
    parser.add_argument("--reset", action="store_true", help="Remove backed up files after backup")
    args = parser.parse_args()
    
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    backup(args.output, project_root, reset=args.reset)


if __name__ == "__main__":
    main()
