from flask import Blueprint, render_template, redirect, url_for, flash, session
from app.forms import LoginForm, RegisterForm
from app.models import User, Cards, Collencion
from app import db
from werkzeug.security import check_password_hash, generate_password_hash
from flask import request
import requests

main_bp = Blueprint("main", __name__)

TRANSLATIONS = {
    "pl": {
        #keys
        "stage": "Etap",
        "rarity": "Rzadkość",
        "illustrator": "Ilustrator",
        # stages
        "Basic": "Podstawowy",
        "Stage 1": "Etap 1",
        "Stage 2": "Etap 2",
        "VMAX": "VMAX",
        # rarities
        "Common": "Pospolity",
        "Uncommon": "Niepospolity",
        "Rare": "Rzadki",
        "Rare Holo": "Rzadki Holo",
        "Ultra Rare": "Ultra Rzadki",
        "Secret Rare": "Sekretny Rzadki",
    }
}

def translate_value(value, lang):
    if not value:
        return value
    return TRANSLATIONS.get(lang, {}).get(value, value)

def get_sets():
    response = requests.get("https://api.tcgdex.net/v2/en/sets")
    sets_data = response.json()

    sets = [
        {
            "id": s.get("id"),
            "name": s.get("name"),
            "image": s.get("logo") + ".png" if s.get("logo") else None,
            "card_count": s.get("cardCount", {}).get("total", 0)
        }
        for s in sets_data
    ]
    sets.reverse()
    
    return sets

@main_bp.route("/")
def index():
    return "Home page"

@main_bp.route("/lang/<lang>")
def set_language(lang):
    if lang in ["en", "pl"]:
        session["lang"] = lang
    return redirect(request.referrer or url_for("main.sets"))

@main_bp.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()

    if form.validate_on_submit():
        email = form.email.data
        username = form.username.data
        password = form.password.data

        assert password is not None
        hashed_password = generate_password_hash(password)

        user = User(email=email, username=username, password=hashed_password)
        db.session.add(user)
        db.session.commit()

        session["user_id"] = user.id
        return redirect(url_for("main.account"))

    return render_template("register.html", form=form)

@main_bp.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data
        assert password is not None
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            return redirect(url_for("main.account"))
        else:
            flash("Invalid username or password")

    return render_template("login.html", form=form)

@main_bp.route("/account")
def account():
    user_id = session.get("user_id")

    if not user_id:
        flash("Please log in first")
        return redirect(url_for("main.login"))

    user = db.session.get(User, user_id)
    if not user:
        session.pop("user_id", None)
        flash("User not found. Please log in again")
        return redirect(url_for("main.login"))

    return render_template("account.html", username=user.username)

@main_bp.route("/sets")
def sets():
    return render_template("sets.html", sets=get_sets())

@main_bp.route("/other")
def other():
    return render_template("other.html", sets=get_sets())

@main_bp.route("/cards")
@main_bp.route("/cards/<set_id>")
def cards(set_id="all"):
    response = requests.get(f"https://api.tcgdex.net/v2/en/sets/{set_id}")
    cards_data = response.json()

    card_count = cards_data.get("cardCount", {}).get("total", 0)

    allcards = cards_data.get("cards", [])

    cards = []
    for card in allcards:
        cards.append({
            "id": card.get("id"),
            "name": card.get("name"),
            "image": card.get("image") + "/low.jpg",
            "localId": card.get("localId"),
        })

    return render_template("cards.html", cards=cards, set_name=cards_data.get("name"), card_count=card_count)


@main_bp.route("/collection/add/<card_id>", methods=["POST"])
def add_to_collection(card_id):
    user_id = session.get("user_id")
    if not user_id:
        flash("Please log in first")
        return redirect(url_for("main.login"))

    existing_card = Collencion.query.filter_by(user_id=user_id, card_id=card_id).first()
    if existing_card:
        flash("Card is already in your collection")
        return redirect(url_for("main.card", card_id=card_id))

    collection_card = Collencion(user_id=user_id, card_id=card_id)
    db.session.add(collection_card)
    db.session.commit()

    flash("Card added to your collection")
    return redirect(url_for("main.collection"))

@main_bp.route("/card/<card_id>")
def card(card_id="all"):
    response = requests.get(f"https://api.tcgdex.net/v2/en/cards/{card_id}")
    card_data = response.json()
    lang = session.get("lang", "en")
    try:
        card_info = {
            "id": card_data.get("id"),
            "name": card_data.get("name"),
            "image": card_data.get("image") + "/high.jpg" if card_data.get("image") else "/static/default.png",
            "localId": card_data.get("localId"),
            "card_count": card_data.get("set", {}).get("cardCount", {}).get("total", 0),
            "setName": card_data.get("set", {}).get("name", 0),
            "setId": card_data.get("set", {}).get("id", 0),
            "setLogo": card_data.get("set", {}).get("logo", 0) + ".png"
        }
    except TypeError:
        card_info = {
            "id": card_data.get("id"),
            "name": card_data.get("name"),
            "image": card_data.get("image") + "/high.jpg" if card_data.get("image") else "/static/default.png",
            "localId": card_data.get("localId"),
            "card_count": card_data.get("set", {}).get("cardCount", {}).get("total", 0),
            "setName": card_data.get("set", {}).get("name", 0),
            "setId": card_data.get("set", {}).get("id", 0),
            "setLogo": "/static/missing_default.png"
        }

    
    about_card = {
        translate_value("stage", lang): translate_value(card_data.get("stage"), lang),
        translate_value("rarity", lang): translate_value(card_data.get("rarity"), lang),
        "hp": card_data.get("hp"),
        translate_value("illustrator", lang): card_data.get("illustrator")
    }

    attacks = card_data.get("attacks")

    abilities = card_data.get("abilities")

    pricing = {
        "updated": card_data.get("pricing", {}).get("cardmarket", {}).get("updated", 0),
        "trend": card_data.get("pricing", {}).get("cardmarket", {}).get("trend", 0),
        "low": card_data.get("pricing", {}).get("cardmarket", {}).get("low", 0),
        "avg": card_data.get("pricing", {}).get("cardmarket", {}).get("avg", 0)
    }

    return render_template("card.html", card=card_info, about_card=about_card, attacks=attacks, abilities=abilities, pricing=pricing)

@main_bp.route("/collection")
def collection():
    user_id = session.get("user_id")
    if not user_id:
        flash("Please log in first")
        return redirect(url_for("main.login"))

    user_cards = Collencion.query.filter_by(user_id=user_id).all()

    cards = []
    for user_card in user_cards:
        response = requests.get(f"https://api.tcgdex.net/v2/en/cards/{user_card.card_id}")
        if not response.ok:
            continue

        card_data = response.json()
        cards.append({
            "id": card_data.get("id"),
            "name": card_data.get("name"),
            "image": card_data.get("image") + "/low.jpg" if card_data.get("image") else "/static/default.png",
            "localId": card_data.get("localId"),
        })

    return render_template("collection.html", cards=cards, set_name="My Collection", card_count=len(cards))

@main_bp.app_errorhandler(404)
@main_bp.app_errorhandler(500)
@main_bp.app_errorhandler(403)
def error(e):
    return render_template("error.html", error=e), e.code