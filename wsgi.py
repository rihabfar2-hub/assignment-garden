"""WSGI entry point used by the production container."""
import database as db
from app import app

db.init_db()
