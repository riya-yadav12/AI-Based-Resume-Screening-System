#!/usr/bin/env python
"""
manage.py — Django's command-line utility
-----------------------------------------
WHY THIS FILE?
  This is the entry point for all Django commands:
    python manage.py runserver    → starts dev server
    python manage.py makemigrations → creates DB migration files
    python manage.py migrate      → applies migrations to SQLite
    python manage.py createsuperuser → creates admin login

  You run every Django command through this file.
"""

import os
import sys


def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'resume_screener.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Make sure it's installed and "
            "your virtualenv is activated."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()