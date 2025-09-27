from flask import Flask
import os
from config import Config

from main_bp import main_bp
from auth_bp import auth_bp
from admin_bp import admin_bp
from client_bp import client_bp

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(client_bp)
    
    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
