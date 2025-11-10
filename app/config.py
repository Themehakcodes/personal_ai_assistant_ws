import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret')
    # Path to store index and data if you extend
    DATA_DIR = os.path.join(BASE_DIR, "data")
