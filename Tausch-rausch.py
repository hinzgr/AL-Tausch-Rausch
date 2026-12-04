import base64
import html
import os
import time
 
import streamlit as st
 
# ------------------------------------------------------------
# Grundeinstellungen
# ------------------------------------------------------------
st.set_page_config(page_title="Tausch-Rausch", page_icon="👕", layout="centered")
 
BORDEAUX = "#A5083F"
CREME = "#FFF1DC"
SENT = "#FFE3B0"
 
KATEGORIEN = ["Hose", "T-shirt", "Pullover", "Mütze", "Schal",
             "Kleid", "Rock", "Handschuhe", "Schuhe"]
EMOJI = {"Hose": "👖", "T-shirt": "👕", "Pullover": "🧥", "Mütze": "🧢",
        "Schal": "🧣", "Kleid": "👗", "Rock": "👚", "Handschuhe": "🧤",
        "Schuhe": "👟"}
 
NAV = [("start", "🏠", "Start"), ("search", "🔍", "Suchen"),
      ("upload", "➕", "Hochladen"), ("chat", "💬", "Chat"),
      ("profile", "👤", "Profil")]
 
# Welche Navigationsschaltfläche ist bei welcher Seite aktiv?
NAV_AKTIV = {"start": "start", "search": "search", "detail": "search",
            "upload": "upload", "success": "upload", "chat": "chat",
            "chatdetail": "chat", "profile": "profile",
            "profile_edit": "profile"}
 
 
# ------------------------------------------------------------
# Startdaten (aus dem Design)
# ------------------------------------------------------------
def start_daten():
   return [
       dict(id=1, kat="Hose", modus=["Tauschen", "Kaufen"], preis="20€",
            lines=["Größe 38/40", "..."], von="Sophia", klasse="8b",
            tel="+49 0152 1111111", own=False, fav=False, img=None),
       dict(id=2, kat="Mütze", modus=["Tauschen"], preis="",
            lines=["Mütze"], von="Paul", klasse="7a",
            tel="+49 0152 2222222", own=False, fav=False, img=None),
       dict(id=3, kat="Schal", modus=["Tauschen", "Kaufen"], preis="7€",
            lines=["weiß", "kleiner Fleck am Zipfel", "Schal"],
            von="Thea", klasse="9a", tel="+49 0152 6103981",
            own=False, fav=False, img=None, vname="Thea Henning"),
       dict(id=4, kat="T-shirt", modus=["Kaufen"], preis="40€",
            lines=["Größe S"], von="Melly", klasse="8c",
            tel="+49 0152 3333333", own=False, fav=False, img=None),
       dict(id=5, kat="Rock", modus=["Kaufen"], preis="12€",
            lines=["rosa", "Größe M"], von="Thea", klasse="9a",
            tel="+49 0152 6103981", own=False, fav=False, img=None),
       dict(id=6, kat="Hose", modus=["Tauschen"], preis="",
            lines=["dunkelblau", "Größe L"], von="Maximilian", klasse="9b",
            tel="+49 0152 4444444", own=False, fav=False, img=None),
       # Favoriten von Lea
       dict(id=7, kat="Mütze", modus=["Tauschen", "Kaufen"], preis="5€",
            lines=["gut erhalten"], von="Leon", klasse="7c",
            tel="+49 0152 5555555", own=False, fav=True, img=None),
       dict(id=8, kat="Rock", modus=["Kaufen"], preis="15€",
            lines=["Rock"], von="Jakob", klasse="8a",
            tel="+49 0152 6666666", own=False, fav=True, img=None),
       dict(id=9, kat="T-shirt", modus=["Tauschen"], preis="",
            lines=["Größe XS", "gut erhalten"], von="Silke", klasse="7d",
            tel="+49 0152 7777777", own=False, fav=True, img=None),
       # Eigene Anzeigen von Lea
       dict(id=10, kat="Mütze", modus=["Tauschen", "Kaufen"], preis="5€",
            lines=["gut erhalten"], von="Lea", klasse="7d",
            tel="", own=True, fav=False, img=None),
       dict(id=11, kat="Rock", modus=["Kaufen"], preis="15€",
            lines=["Rock"], von="Lea", klasse="7d",
            tel="", own=True, fav=False, img=None),
       dict(id=12, kat="T-shirt", modus=["Tauschen"], preis="",
            lines=["Größe XS", "gut erhalten"], von="Lea", klasse="7d",
            tel="", own=True, fav=False, img=None),
   ]
 
 
def init():
   s = st.session_state
   if "page" in s:
       return
   s.page = "start"
   s.ads = start_daten()
   s.next_id = 100
   s.detail_id = None
   s.filter = "Alle"
   s.profile_tab = "meine Anzeigen"
   s.chat_person = None
   s.up_modus = {"Tauschen": True, "Kaufen": False}
   s.up_nonce = 0
   s.profil = dict(name="Lea Anderson", klasse="7d",
                   tel="+49 0152 9234876", mail="lea-anderson@gmx.de",
                   bild=None)
   s.chats = {
       "Laura": [
           ("them", "Etwas runter gehen könnte ich, aber nicht so viel."),
           ("me", "Würden so etwa 20€ für dich passen?"),
           ("them", "Ja, 20€ sind fine. Gibst du mir die dann einfach bar?"),
           ("them", "Wir können uns ja morgen 1. Pause an der Treppe vor dem Refugium treffen."),
           ("me", "Super! Ich bringe das Geld dann morgen in bar mit."),
           ("them", "Perfekt! Bis morgen. Genieß noch deinen Nachmittag."),
       ]
   }
   s.chat_liste = [("Laura", "Hose"), ("Thea", "Rock"),
                   ("Maximilian", "Schal"), ("Leon", "Mütze"),
                   ("Jakob", "Mütze"), ("Melly", "Kleid"),
                   ("Silke", "Handschuhe")]
 
 
def go(page):
   st.session_state.page = page
 
 
def open_detail(ad_id):
   st.session_state.detail_id = ad_id
   st.session_state.page = "detail"
 
 
def open_chat(name):
   st.session_state.chat_person = name
   st.session_state.page = "chatdetail"
 
 
def toggle_fav(ad_id):
   for a in st.session_state.ads:
       if a["id"] == ad_id:
           a["fav"] = not a["fav"]
 
 
# ------------------------------------------------------------
# Optional: Teachable-Machine-Modell (nur wenn Bibliotheken + Modell da sind)
# ------------------------------------------------------------
def kategorie_erkennen(datei_bytes):
   """Gibt die erkannte Kategorie zurück oder None."""
   try:
       if not os.path.exists("keras_model.h5"):
           return None
       import io
       import numpy as np
       from PIL import Image, ImageOps
       from keras.models import load_model
 
       model = load_model("keras_model.h5", compile=False)
       bild = Image.open(io.BytesIO(datei_bytes)).convert("RGB")
       bild = ImageOps.fit(bild, (224, 224), Image.Resampling.LANCZOS)
       arr = (np.asarray(bild).astype(np.float32) / 127.5) - 1
       pred = model.predict(arr.reshape(1, 224, 224, 3), verbose=0)
       return KATEGORIEN[int(np.argmax(pred))]
   except Exception:
       return None
 
 
# ------------------------------------------------------------
# Hilfsfunktionen für Aussehen
# ------------------------------------------------------------
def datei_als_base64(pfad):
   if os.path.exists(pfad):
       with open(pfad, "rb") as f:
           return base64.b64encode(f.read()).decode()
   return None
 
 
def bild_html(ad, hoehe=110, gross=56):
   if ad["img"]:
       b64 = base64.b64encode(ad["img"]).decode()
       return (f'<div class="art" style="height:{hoehe}px">'
               f'<img src="data:image/png;base
​
