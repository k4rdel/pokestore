from flask import Blueprint, render_template, redirect, url_for, flash, session, current_app
from app.forms import ChangePasswordForm, LoginForm, RegisterForm
from app.models import User, Cards, Collencion
from app import db
from werkzeug.security import check_password_hash, generate_password_hash
from flask import request
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin, urlparse
import requests

main_bp = Blueprint("main", __name__)
SESSION_TIMEOUT = timedelta(minutes=20)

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


def utc_now():
    return datetime.now(timezone.utc)


def clear_session_keep_lang():
    lang = session.get("lang")
    session.clear()
    if lang in ["en", "pl"]:
        session["lang"] = lang


def reset_user_session(user_id):
    clear_session_keep_lang()
    session.permanent = False
    session["user_id"] = user_id
    session["last_seen"] = utc_now().isoformat()
    session["app_boot_id"] = current_app.config.get("APP_SESSION_BOOT_ID")


def is_safe_next_url(target_url):
    if not target_url:
        return False

    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target_url))

    if test_url.scheme not in ("http", "https"):
        return False

    if test_url.netloc != ref_url.netloc:
        return False

    if test_url.path == url_for("main.login"):
        return False

    return True


def get_login_next_url():
    next_url = request.form.get("next") or request.args.get("next") or request.referrer
    if is_safe_next_url(next_url):
        return next_url
    return url_for("main.sets")

def translate_value(value, lang):
    if not value:
        return value
    return TRANSLATIONS.get(lang, {}).get(value, value)

def get_sets():
    try:
        response = requests.get("https://api.tcgdex.net/v2/en/sets", timeout=10)
        response.raise_for_status()
        sets_data = response.json()
    except (requests.RequestException, ValueError):
        return []

    if not isinstance(sets_data, list):
        return []

    sets = []
    for s in sets_data:
        if not isinstance(s, dict):
            continue

        logo_url = s.get("logo")
        sets.append(
            {
                "id": s.get("id"),
                "name": s.get("name"),
                "image": logo_url + ".png" if logo_url else None,
                "card_count": s.get("cardCount", {}).get("total", 0),
            }
        )

    sets.reverse()
    
    return sets


@main_bp.before_app_request
def enforce_session_timeout():
    if request.endpoint == "static":
        return

    if not session.get("user_id"):
        return

    app_boot_id = current_app.config.get("APP_SESSION_BOOT_ID")
    if session.get("app_boot_id") != app_boot_id:
        clear_session_keep_lang()
        flash("Please log in again")
        return redirect(url_for("main.login", next=request.url))

    now = utc_now()
    last_seen_raw = session.get("last_seen")

    if last_seen_raw:
        try:
            last_seen = datetime.fromisoformat(last_seen_raw)
            if last_seen.tzinfo is None:
                last_seen = last_seen.replace(tzinfo=timezone.utc)
        except ValueError:
            clear_session_keep_lang()
            flash("Session invalid. Please log in again")
            return redirect(url_for("main.login", next=request.url))

        if now - last_seen > SESSION_TIMEOUT:
            clear_session_keep_lang()
            flash("Session expired. Please log in again")
            return redirect(url_for("main.login", next=request.url))

    session["last_seen"] = now.isoformat()

@main_bp.route("/")
def index():
    return render_template("index.html")

@main_bp.route("/lang/<lang>")
def set_language(lang):
    if lang in ["en", "pl"]:
        session["lang"] = lang
    return redirect(request.referrer or url_for("main.sets"))

@main_bp.route("/sort/<sort>")
def set_sort(sort):
    if sort in ["asc", "dsc"]:
        session["sort"] = sort
    return redirect(request.referrer or url_for("main.all_cards"))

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

        reset_user_session(user.id)
        return redirect(url_for("main.account"))

    return render_template("register.html", form=form)


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    raw_next_url = request.form.get("next") or request.args.get("next") or ""

    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data
        assert password is not None
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            reset_user_session(user.id)
            return redirect(get_login_next_url())
        else:
            flash("Invalid username or password")

    return render_template("login.html", form=form, next_url=raw_next_url)


@main_bp.route("/logout")
def logout():
    clear_session_keep_lang()
    flash("Logged out successfully", "success")
    return redirect(url_for("main.login"))

@main_bp.route("/account", methods=["GET", "POST"])
def account():
    user_id = session.get("user_id")

    if not user_id:
        flash("Please log in first")
        return redirect(url_for("main.login", next=request.url))

    user = db.session.get(User, user_id)
    if not user:
        session.pop("user_id", None)
        flash("User not found. Please log in again")
        return redirect(url_for("main.login"))

    total_cards = Collencion.query.filter_by(user_id=user.id).count()

    form = ChangePasswordForm()

    if form.validate_on_submit():
        password = form.new_password.data

        assert password is not None
        user.password = generate_password_hash(password)

        db.session.commit()
        flash("Password updated successfully", "success")
        return redirect(url_for("main.account"))
    
    user_cards = Collencion.query.filter_by(user_id=user_id).all()
    binderValue = 0
    for user_card in user_cards:
        response = requests.get(f"https://api.tcgdex.net/v2/en/cards/{user_card.card_id}")
        if not response.ok:
            continue

        card_data = response.json()
        cardmarket_pricing = (card_data.get("pricing") or {}).get("cardmarket") or {}
        binderValue += cardmarket_pricing.get("avg", 0)
    
    return render_template("account.html", username=user.username, form=form, total_cards=total_cards, binderValue=binderValue)

@main_bp.route("/sets")
def sets():
    sets_data = get_sets()
    if not sets_data:
        flash("Could not load sets right now. Please try again in a moment.", "warning")

    return render_template("sets.html", sets=sets_data)

@main_bp.route("/other")
def other():
    return render_template("other.html", sets=get_sets())

@main_bp.route('/all_cards')
def all_cards():
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('q', '')
    
    
    query = Cards.query
    if search_query:
        query = query.filter(Cards.name.ilike(f'%{search_query}%'))
    
    if session.get("sort") == "dsc":
        pagination = query.order_by(Cards.name.desc()).paginate(
        page=page, 
        per_page=52,
        error_out=False
    )
    else:
        pagination = query.order_by(Cards.name.asc()).paginate(
            page=page, 
            per_page=52,
            error_out=False
        )
    
    return render_template('all_cards.html', cards=pagination.items, pagination=pagination, search_query=search_query)

@main_bp.route("/cards")
@main_bp.route("/cards/<set_id>")
def cards(set_id="all"):
    if set_id == "all":
        return redirect(url_for("main.all_cards"))

    response = requests.get(f"https://api.tcgdex.net/v2/en/sets/{set_id}")
    cards_data = response.json()

    card_count = cards_data.get("cardCount", {}).get("total", 0)

    allcards = cards_data.get("cards", [])

    cards = []
    for card in allcards:
        cards.append({
            "id": card.get("id"),
            "name": card.get("name"),
            "image": card.get("image") + "/low.jpg" if card.get("image") else "/static/default.png",
            "localId": card.get("localId"),
        })

    return render_template("cards.html", cards=cards, set_name=cards_data.get("name"), card_count=card_count)


@main_bp.route("/collection/add/<card_id>", methods=["POST"])
def add_to_collection(card_id):
    user_id = session.get("user_id")
    if not user_id:
        flash("Please log in first")
        return redirect(url_for("main.login", next=request.url))

    existing_card = Collencion.query.filter_by(user_id=user_id, card_id=card_id).first()
    if existing_card:
        flash("Card is already in your collection")
        return redirect(url_for("main.card", card_id=card_id))

    collection_card = Collencion(user_id=user_id, card_id=card_id)
    db.session.add(collection_card)
    db.session.commit()

    return redirect(url_for("main.card", card_id=card_id))

@main_bp.route("/collection/remove/<card_id>", methods=["POST"])
def remove_from_collection(card_id):
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("main.login", next=request.url))

    collection_card = Collencion.query.filter_by(user_id=user_id, card_id=card_id).first()
    if not collection_card:
        return redirect(url_for("main.collection"))

    db.session.delete(collection_card)
    db.session.commit()
    
    return redirect(url_for("main.card", card_id=card_id))

@main_bp.route("/card/<card_id>")
def card(card_id="all"):
    user_id = session.get("user_id")
    if not user_id:
        user_id = 0
    response = requests.get(f"https://api.tcgdex.net/v2/en/cards/{card_id}")
    card_data = response.json()
    lang = session.get("lang", "en")
    if user_id == 0:
        collection_card = False
    else:
        collection_card = Collencion.query.filter_by(user_id=user_id, card_id=card_id).first()
        collection_card = bool(collection_card)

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
    
    cardmarket_pricing = (card_data.get("pricing") or {}).get("cardmarket") or {}

    if cardmarket_pricing:
        pricing = {
            "updated": cardmarket_pricing.get("updated", 0),
            "trend": cardmarket_pricing.get("trend", 0),
            "low": cardmarket_pricing.get("low", 0),
            "avg": cardmarket_pricing.get("avg", 0),
        }
    else:
        pricing = {
            "updated": "???",
            "trend": "???",
            "low": "???",
            "avg": "???",
        }
    
    return render_template("card.html", card=card_info, about_card=about_card, attacks=attacks, abilities=abilities, pricing=pricing, collection_card=collection_card)

@main_bp.route("/collection")
def collection():
    user_id = session.get("user_id")
    if not user_id:
        flash("Please log in first")
        return redirect(url_for("main.login", next=request.url))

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