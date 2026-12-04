import base64
import html
import io
import os
import time

import streamlit as st

# ------------------------------------------------------------
# Grundeinstellungen
# ------------------------------------------------------------
st.set_page_config(
    page_title="Tausch-Rausch",
    page_icon="👕",
    layout="centered",
    initial_sidebar_state="collapsed",
)

BORDEAUX = "#A5083F"
CREME = "#FFF1DC"
SENT = "#FFE3B0"

KATEGORIEN = [
    "Hose", "T-shirt", "Pullover", "Mütze", "Schal",
    "Kleid", "Rock", "Handschuhe", "Schuhe",
]
EMOJI = {
    "Hose": "👖", "T-shirt": "👕", "Pullover": "🧥", "Mütze": "🧢",
    "Schal": "🧣", "Kleid": "👗", "Rock": "👚", "Handschuhe": "🧤",
    "Schuhe": "👟",
}
NAV = [
    ("start", "🏠", "Start"),
    ("search", "⌕", "Suchen"),
    ("upload", "＋", "Hochladen"),
    ("chat", "▢", "Chat"),
    ("profile", "♙", "Profil"),
]
NAV_AKTIV = {
    "start": "start", "search": "search", "detail": "search",
    "upload": "upload", "success": "upload", "chat": "chat",
    "chatdetail": "chat", "profile": "profile",
    "profile_edit": "profile",
}


# ------------------------------------------------------------
# Beispieldaten aus dem übermittelten Entwurf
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
        dict(id=7, kat="Mütze", modus=["Tauschen", "Kaufen"], preis="5€",
             lines=["gut erhalten"], von="Leon", klasse="7c",
             tel="+49 0152 5555555", own=False, fav=True, img=None),
        dict(id=8, kat="Rock", modus=["Kaufen"], preis="15€",
             lines=["Rock"], von="Jakob", klasse="8a",
             tel="+49 0152 6666666", own=False, fav=True, img=None),
        dict(id=9, kat="T-shirt", modus=["Tauschen"], preis="",
             lines=["Größe XS", "gut erhalten"], von="Silke", klasse="7d",
             tel="+49 0152 7777777", own=False, fav=True, img=None),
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
    s.up_modus = ["Tauschen"]
    s.profil = {
        "name": "Lea Anderson",
        "klasse": "7d",
        "tel": "+49 0152 9234876",
        "mail": "lea-anderson@gmx.de",
        "bild": None,
    }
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
    s.chat_liste = [
        ("Laura", "Hose"), ("Thea", "Rock"), ("Maximilian", "Schal"),
        ("Leon", "Mütze"), ("Jakob", "Mütze"), ("Melly", "Kleid"),
        ("Silke", "Handschuhe"),
    ]


def go(page):
    st.session_state.page = page


def open_detail(ad_id):
    st.session_state.detail_id = ad_id
    st.session_state.page = "detail"


def open_chat(name):
    st.session_state.chat_person = name
    st.session_state.page = "chatdetail"


def toggle_fav(ad_id):
    for ad in st.session_state.ads:
        if ad["id"] == ad_id:
            ad["fav"] = not ad["fav"]
            break


# ------------------------------------------------------------
# Teachable Machine: optionale automatische Kategorieerkennung
# ------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def lade_modell():
    """Lädt das exportierte Teachable-Machine-Keras-Modell einmalig."""
    if not os.path.exists("keras_model.h5"):
        return None
    try:
        from tensorflow.keras.models import load_model
        return load_model("keras_model.h5", compile=False)
    except Exception:
        return None


def lade_labels():
    """Liest labels.txt im üblichen Teachable-Machine-Format."""
    if not os.path.exists("labels.txt"):
        return []
    labels = []
    try:
        with open("labels.txt", "r", encoding="utf-8-sig") as datei:
            for zeile in datei:
                zeile = zeile.strip()
                if not zeile:
                    continue
                teile = zeile.split(maxsplit=1)
                label = teile[1] if len(teile) == 2 and teile[0].isdigit() else zeile
                labels.append(label.strip())
    except OSError:
        return []
    return labels


def kategorie_erkennen(datei_bytes):
    """Gibt die erkannte Kategorie zurück oder None."""
    modell = lade_modell()
    labels = lade_labels()
    if modell is None or not labels:
        return None
    try:
        import numpy as np
        from PIL import Image, ImageOps

        bild = Image.open(io.BytesIO(datei_bytes)).convert("RGB")
        bild = ImageOps.fit(bild, (224, 224), method=Image.Resampling.LANCZOS)
        arr = (np.asarray(bild).astype(np.float32) / 127.5) - 1
        vorhersage = modell.predict(arr.reshape(1, 224, 224, 3), verbose=0)
        index = int(np.argmax(vorhersage))
        if index >= len(labels):
            return None
        erkannt = labels[index]
        # Labels des Modells werden auf die Kategorien der App abgebildet.
        for kategorie in KATEGORIEN:
            if erkannt.casefold() == kategorie.casefold():
                return kategorie
        return erkannt
    except Exception:
        return None


# ------------------------------------------------------------
# Gestaltung
# ------------------------------------------------------------
def css_laden():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800&display=swap');
        :root { --bordeaux: #A5083F; --creme: #FFF1DC; --sent: #FFE3B0; }
        html, body, [class*="css"] { font-family: 'Nunito', sans-serif; }
        .stApp { background: #f7f3ef; }
        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stSidebar"] { display: none; }
        .block-container { max-width: 470px; padding: 0.6rem 0.8rem 6rem 0.8rem; }
        .phone-top {
            background: var(--bordeaux); color: white; border-radius: 23px 23px 0 0;
            min-height: 54px; padding: 12px 18px; font-size: 21px; font-weight: 800;
            letter-spacing: .3px; margin: 0 0 0 0; text-align: left;
        }
        .phone-body {
            background: #fffdfa; border: 2px solid #252525; border-top: 0;
            border-radius: 0 0 24px 24px; padding: 16px 15px 20px; min-height: 500px;
            box-shadow: 0 5px 14px #00000012;
        }
        .brand { color: var(--bordeaux); font-family: Georgia, serif; font-style: italic;
                 font-size: 29px; text-align:center; font-weight: bold; margin: 8px 0 18px; }
        .subtle { color: #777; font-size: 12px; }
        .section-title { color: var(--bordeaux); font-weight: 800; font-size: 19px; margin: 8px 0 12px; }
        .ad-card {
            border: 1.5px solid #333; border-radius: 7px; background: white;
            padding: 9px; margin: 8px 0; color: #222;
        }
        .ad-picture {
            background: #fff7ec; border: 1px solid #d5c9bd; border-radius: 4px;
            min-height: 92px; display:flex; align-items:center; justify-content:center;
            font-size: 46px; margin-bottom: 7px;
        }
        .ad-title { font-weight: 800; color: #222; font-size: 15px; }
        .tag { display:inline-block; background:#f7dce5; color:#8d0637; border-radius:4px;
               padding:2px 7px; font-size:11px; margin:3px 3px 0 0; }
        .chat-bubble { padding: 10px 12px; border-radius: 12px; margin: 8px 0;
                       max-width: 85%; font-size: 13px; color:#222; }
        .chat-them { background: #f3e8e9; margin-right:auto; }
        .chat-me { background: var(--sent); margin-left:auto; }
        .profile-circle {
            width: 92px; height: 92px; border: 2px solid #bbb; border-radius:50%;
            margin: 5px auto 10px; display:flex; justify-content:center; align-items:center;
            color:#aaa; font-size:48px; background:#fff;
        }
        .success { background:#e4f4e7; color:#17652a; border:1px solid #78b987;
                   padding:14px; border-radius:8px; text-align:center; font-weight:700; }
        div.stButton > button {
            border-radius: 5px; border: 1px solid var(--bordeaux);
            color: var(--bordeaux); background: white; font-weight: 700;
            min-height: 38px; width: 100%;
        }
        div.stButton > button[kind="primary"] {
            background: var(--bordeaux); color: white; border-color: var(--bordeaux);
        }
        div.stButton > button:hover { border-color:#6f062b; color:#6f062b; }
        div.stButton > button[kind="primary"]:hover { background:#850633; color:white; }
        div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea,
        div[data-testid="stSelectbox"] div[data-baseweb="select"] {
            border-color:#999; border-radius:4px;
        }
        div[data-testid="stFileUploader"] { border:1px dashed #999; border-radius:5px; padding:8px; }
        .nav-spacer { height: 8px; }
        @media (max-width: 520px) {
            .block-container { padding-left: .35rem; padding-right: .35rem; }
            .phone-body { padding: 12px 10px 18px; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def kopf(titel=""):
    st.markdown(
        f'<div class="phone-top">TU ES {html.escape(titel)}</div>',
        unsafe_allow_html=True,
    )


def fuss():
    st.markdown('<div class="nav-spacer"></div>', unsafe_allow_html=True)
    aktive_seite = NAV_AKTIV.get(st.session_state.page, "start")
    spalten = st.columns(5)
    for spalte, (seite, symbol, beschriftung) in zip(spalten, NAV):
        with spalte:
            label = f"{symbol}\\n{beschriftung}"
            if st.button(label, key=f"nav_{seite}", type="primary" if aktive_seite == seite else "secondary"):
                go(seite)
                st.rerun()


def bild_oder_emoji(ad, hoehe=100):
    if ad.get("img"):
        st.image(ad["img"], use_container_width=True)
    else:
        st.markdown(
            f'<div class="ad-picture" style="min-height:{hoehe}px">{EMOJI.get(ad["kat"], "👕")}</div>',
            unsafe_allow_html=True,
        )


def anzeigen_karte(ad, kompakt=False):
    with st.container(border=True):
        links, rechts = st.columns([1, 1.25])
        with links:
            bild_oder_emoji(ad, 86 if kompakt else 110)
        with rechts:
            st.markdown(f'<div class="ad-title">{html.escape(ad["kat"])}</div>', unsafe_allow_html=True)
            st.caption(f'{html.escape(ad["von"])} · Klasse {html.escape(ad["klasse"])}')
            if ad.get("preis"):
                st.markdown(f"**{html.escape(ad['preis'])}**")
            for modus in ad["modus"]:
                st.markdown(f'<span class="tag">{html.escape(modus)}</span>', unsafe_allow_html=True)
            st.write(" · ".join(ad.get("lines", [])))
        a, b = st.columns([3, 1])
        with a:
            if st.button("Ansehen", key=f"open_{ad['id']}", use_container_width=True):
                open_detail(ad["id"])
                st.rerun()
        with b:
            herz = "♥" if ad.get("fav") else "♡"
            if st.button(herz, key=f"fav_{ad['id']}", use_container_width=True):
                toggle_fav(ad["id"])
                st.rerun()


# ------------------------------------------------------------
# Seiten
# ------------------------------------------------------------
def seite_start():
    kopf()
    st.markdown('<div class="brand">Tausch-Rausch</div>', unsafe_allow_html=True)
    if os.path.exists("schule.jpg"):
        st.image("schule.jpg", use_container_width=True)
    else:
        st.markdown(
            '<div style="background:#f6e8df;border-radius:6px;padding:24px 8px;text-align:center;'
            'font-size:38px">🏫</div>', unsafe_allow_html=True
        )
    st.markdown("<br>", unsafe_allow_html=True)
    links, rechts = st.columns(2)
    with links:
        if st.button("Tauschen / Kaufen", type="primary", use_container_width=True):
            go("search")
            st.rerun()
    with rechts:
        if st.button("Hochladen", use_container_width=True):
            go("upload")
            st.rerun()
    st.markdown("<div class='section-title'>Neue Anzeigen</div>", unsafe_allow_html=True)
    for ad in st.session_state.ads[:4]:
        anzeigen_karte(ad, kompakt=True)
    fuss()


def seite_suche():
    kopf("Suchen")
    st.markdown('<div class="section-title">Anzeigen entdecken</div>', unsafe_allow_html=True)
    auswahl = ["Alle"] + KATEGORIEN
    st.session_state.filter = st.selectbox(
        "Kategorie", auswahl,
        index=auswahl.index(st.session_state.filter) if st.session_state.filter in auswahl else 0,
    )
    modus = st.radio("Ich suche", ["Alles", "Tauschen", "Kaufen"], horizontal=True)
    suchtext = st.text_input("Suchbegriff", placeholder="z. B. Schal")
    for ad in st.session_state.ads:
        if st.session_state.filter != "Alle" and ad["kat"] != st.session_state.filter:
            continue
        if modus != "Alles" and modus not in ad["modus"]:
            continue
        if suchtext and suchtext.casefold() not in (
            ad["kat"] + " " + " ".join(ad.get("lines", [])) + " " + ad["von"]
        ).casefold():
            continue
        anzeigen_karte(ad, kompakt=True)
    fuss()


def seite_detail():
    ad = next((x for x in st.session_state.ads if x["id"] == st.session_state.detail_id), None)
    if ad is None:
        go("search")
        st.rerun()
    kopf("Anzeige")
    if st.button("‹ Zurück", key="detail_back"):
        go("search")
        st.rerun()
    st.markdown(f'<div class="section-title">{html.escape(ad["kat"])}</div>', unsafe_allow_html=True)
    bild_oder_emoji(ad, 190)
    st.markdown(f"**{html.escape(ad['von'])} · Klasse {html.escape(ad['klasse'])}**")
    st.write(" · ".join(ad.get("lines", [])))
    st.markdown("**Angebot**")
    st.write(" / ".join(ad["modus"]))
    if ad.get("preis"):
        st.markdown(f"**Preis: {html.escape(ad['preis'])}**")
    if st.button("♡ Zu Favoriten hinzufügen" if not ad["fav"] else "♥ Aus Favoriten entfernen"):
        toggle_fav(ad["id"])
        st.rerun()
    if st.button("Zum Chat", type="primary"):
        open_chat(ad["von"])
        if ad["von"] not in st.session_state.chats:
            st.session_state.chats[ad["von"]] = []
        if not any(person == ad["von"] for person, _ in st.session_state.chat_liste):
            st.session_state.chat_liste.insert(0, (ad["von"], ad["kat"]))
        st.rerun()
    fuss()


def seite_upload():
    kopf("Hochladen")
    st.markdown('<div class="section-title">Neue Anzeige</div>', unsafe_allow_html=True)
    with st.form("anzeige_form", clear_on_submit=False):
        datei = st.file_uploader("Bild hochladen", type=["png", "jpg", "jpeg"])
        erkannte_kategorie = None
        if datei is not None:
            bild_bytes = datei.getvalue()
            st.image(bild_bytes, use_container_width=True)
            with st.spinner("Bild wird erkannt …"):
                erkannte_kategorie = kategorie_erkennen(bild_bytes)
        kategorie_index = KATEGORIEN.index(erkannte_kategorie) if erkannte_kategorie in KATEGORIEN else 0
        kategorie = st.selectbox("Kategorie", KATEGORIEN, index=kategorie_index)
        if erkannte_kategorie:
            st.caption(f"Teachable Machine erkennt: {erkannte_kategorie}. Bitte Auswahl prüfen.")
        elif os.path.exists("keras_model.h5") and os.path.exists("labels.txt"):
            st.caption("Die automatische Erkennung war nicht eindeutig. Bitte Kategorie auswählen.")
        else:
            st.caption("Ohne Modell-Dateien kannst du die Kategorie hier selbst auswählen.")
        modus = st.multiselect("Angebot", ["Tauschen", "Kaufen"], default=["Tauschen"])
        preis = st.text_input("Preis (bei Kaufen)", placeholder="z. B. 7€")
        beschreibung = st.text_area("Beschreibung", placeholder="Beschreibe deinen Artikel …")
        veroeffentlichen = st.form_submit_button("Veröffentlichen", type="primary", use_container_width=True)
    if veroeffentlichen:
        if not modus:
            st.error("Bitte wähle Tauschen und/oder Kaufen aus.")
        elif not beschreibung.strip():
            st.error("Bitte gib eine Beschreibung ein.")
        else:
            bilddaten = datei.getvalue() if datei is not None else None
            st.session_state.ads.insert(0, {
                "id": st.session_state.next_id,
                "kat": kategorie,
                "modus": modus,
                "preis": preis.strip() if "Kaufen" in modus else "",
                "lines": [beschreibung.strip()],
                "von": st.session_state.profil["name"].split()[0],
                "klasse": st.session_state.profil["klasse"],
                "tel": st.session_state.profil["tel"],
                "own": True,
                "fav": False,
                "img": bilddaten,
            })
            st.session_state.next_id += 1
            go("success")
            st.rerun()
    fuss()


def seite_erfolg():
    kopf("Hochladen")
    st.markdown('<div class="success">✓ Deine Anzeige wurde veröffentlicht!</div>', unsafe_allow_html=True)
    st.write("")
    if st.button("Zur Startseite", type="primary"):
        go("start")
        st.rerun()
    fuss()


def seite_chat():
    kopf("Chat")
    st.markdown('<div class="section-title">Nachrichten</div>', unsafe_allow_html=True)
    for person, artikel in st.session_state.chat_liste:
        links, rechts = st.columns([4, 1])
        with links:
            if st.button(f"◯  {person}  ·  {artikel}", key=f"chat_{person}", use_container_width=True):
                open_chat(person)
                if person not in st.session_state.chats:
                    st.session_state.chats[person] = []
                st.rerun()
        with rechts:
            st.write("›")
    fuss()


def seite_chatdetail():
    person = st.session_state.chat_person or "Chat"
    kopf(person)
    if st.button("‹ Zurück", key="chat_back"):
        go("chat")
        st.rerun()
    nachrichten = st.session_state.chats.setdefault(person, [])
    st.markdown('<div class="section-title">Unterhaltung</div>', unsafe_allow_html=True)
    for seite, nachricht in nachrichten:
        klasse = "chat-me" if seite == "me" else "chat-them"
        st.markdown(
            f'<div class="chat-bubble {klasse}">{html.escape(nachricht)}</div>',
            unsafe_allow_html=True,
        )
    with st.form("nachricht_form", clear_on_submit=True):
        text = st.text_input("Nachricht", placeholder="Nachricht schreiben …", label_visibility="collapsed")
        senden = st.form_submit_button("Senden", type="primary")
    if senden and text.strip():
        nachrichten.append(("me", text.strip()))
        st.rerun()
    fuss()


def seite_profil():
    kopf("Profil")
    profil = st.session_state.profil
    st.markdown('<div class="profile-circle">♙</div>', unsafe_allow_html=True)
    st.markdown(f"<div style='text-align:center;font-weight:800'>{html.escape(profil['name'])}</div>", unsafe_allow_html=True)
    st.markdown(f"<div style='text-align:center;color:#777'>Klasse {html.escape(profil['klasse'])}</div>", unsafe_allow_html=True)
    if st.button("⚙ Profil bearbeiten", use_container_width=True):
        go("profile_edit")
        st.rerun()
    st.write("")
    links, rechts = st.columns(2)
    with links:
        if st.button("Meine Anzeigen", type="primary" if st.session_state.profile_tab == "meine Anzeigen" else "secondary"):
            st.session_state.profile_tab = "meine Anzeigen"
            st.rerun()
    with rechts:
        if st.button("Favoriten", type="primary" if st.session_state.profile_tab == "Favoriten" else "secondary"):
            st.session_state.profile_tab = "Favoriten"
            st.rerun()
    eigene_anzeigen = [
        ad for ad in st.session_state.ads
        if ad["own"] and st.session_state.profile_tab == "meine Anzeigen"
    ]
    favoriten = [
        ad for ad in st.session_state.ads
        if ad["fav"] and st.session_state.profile_tab == "Favoriten"
    ]
    for ad in eigene_anzeigen + favoriten:
        anzeigen_karte(ad, kompakt=True)
    if not eigene_anzeigen and not favoriten:
        st.info("Hier gibt es noch keine Anzeigen.")
    fuss()


def seite_profil_bearbeiten():
    kopf("Profil bearbeiten")
    if st.button("‹ Zurück", key="profil_back"):
        go("profile")
        st.rerun()
    profil = st.session_state.profil
    with st.form("profil_form"):
        name = st.text_input("Name", value=profil["name"])
        klasse = st.text_input("Klasse", value=profil["klasse"])
        bild = st.file_uploader("Profilbild hochladen", type=["png", "jpg", "jpeg"])
        tel = st.text_input("Telefon", value=profil["tel"])
        mail = st.text_input("E-Mail", value=profil["mail"])
        speichern = st.form_submit_button("Speichern", type="primary", use_container_width=True)
    if speichern:
        profil["name"] = name.strip() or profil["name"]
        profil["klasse"] = klasse.strip() or profil["klasse"]
        profil["tel"] = tel.strip()
        profil["mail"] = mail.strip()
        if bild is not None:
            profil["bild"] = bild.getvalue()
        st.success("Dein Profil wurde gespeichert.")
        go("profile")
        st.rerun()
    fuss()


# ------------------------------------------------------------
# App starten
# ------------------------------------------------------------
init()
css_laden()

seiten = {
    "start": seite_start,
    "search": seite_suche,
    "detail": seite_detail,
    "upload": seite_upload,
    "success": seite_erfolg,
    "chat": seite_chat,
    "chatdetail": seite_chatdetail,
    "profile": seite_profil,
    "profile_edit": seite_profil_bearbeiten,
}
seiten.get(st.session_state.page, seite_start)()
