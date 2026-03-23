Wymagania: 
- baza danych
- api
- flask
- logowanie
- interferjs webowy

Pomysł: KOLEKCJA KART POKEMON

Czego używamy: 
- Flask
- venv
- SQLAlchemy
- API tcgdexsdk ( strona sciaga dane z api karty tylko wtedy gdy uzytkownik chce ja wyswietlic, a gdy dodaje karte do kolekcji to uzywa bazy danych )

UZYWAMY ODDZIELNYCH FORKOW I SPRAWDZAMY SOBIE KOD!!!!!!!!!!

Tabele w bazie danych:
- User: id, email, password (zhasowane)
- Cards: id, name, code, image_url, rarity?
- UserCards: id, user_id, card_id, amount, all_prices

Bezpieczeństwo:
- hashowanie hasel
- ochrona csrf formularzy
- .env

Pliki:
- __init__.py - tu tworzymy aplikacje
- models.py - modele do bazy danych
- routes.py - sciezki i logika url
- app.py - plik do odpalania apki
- requirements.txt - biblioteki
- .gitignore - co git ma ignorowac
- /templates/ - templaty stron
- /static/ - pliki statyczne (css, obrazy, js itp.)
