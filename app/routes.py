from flask import Blueprint, render_template

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    return "Home page"


@main_bp.route('/sets')
def sets():
    return render_template('sets.html')

@main_bp.route('/cards')
def cards():
    return render_template('cards.html')

@main_bp.route('/collection')
def collection():
    return render_template('collection.html')