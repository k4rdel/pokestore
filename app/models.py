from app import db

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(50), unique=True, nullable=False)
    username = db.Column(db.String(20), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=True)

class Cards(db.Model):
    __tablename__ = "card"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    image = db.Column(db.String(100), nullable=False)
    localId = db.Column(db.Integer, nullable=False)
    set = db.Column(db.Integer, nullable=False)


class Collencion(db.Model):
    __tablename__ = "collencion"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    card_id = db.Column(db.String(64), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("user_id", "card_id", name="uq_collencion_user_card"),
    )
