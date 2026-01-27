from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
import os
import math

db = SQLAlchemy()
login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Register Jinja2 filters
    app.jinja_env.filters['cos'] = math.cos
    app.jinja_env.filters['sin'] = math.sin
    
    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    
    # Import models
    from app.models import User
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Register blueprints
    from app.auth import auth
    from app.routes import main
    
    app.register_blueprint(auth)
    app.register_blueprint(main)
    
    # Create database tables
    with app.app_context():
        db.create_all()
        # Add default categories
        from app.models import Category
        if Category.query.filter_by(user_id=None).count() == 0:
            default_categories = [
                'Food', 'Transport', 'Shopping', 'Bills', 
                'Health', 'Entertainment', 'Salary', 'Freelance'
            ]
            for name in default_categories:
                category = Category(name=name, user_id=None)
                db.session.add(category)
            db.session.commit()
    
    return app
