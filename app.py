
import streamlit as st
from supabase import create_client
from datetime import datetime
import uuid
import html

# --------------------------------------------------
# EINSTELLUNGEN
# --------------------------------------------------

st.set_page_config(
    page_title="Tausch-Rausch",
    page_icon="👕",
    layout="centered"
)

BORDEAUX = "#A5083F"
CREME = "#FFF1DC"
SENT = "#FFE3B0"

KATEGORIEN = [
    "Hose", "T-shirt", "Pullover", "Mütze", "Schal",
    "Kleid", "Rock", "Handschuhe", "Schuhe"
]

EMOJI = {
    "Hose": "👖",
    "T-shirt": "👕",
    "Pullover": "🧥",
    "Mütze": "🧢",
    "Schal": "🧣",
    "Kleid": "👗",
    "Rock": "👚",
    "Handschuhe": "🧤",
    "Schuhe": "👟"
}

# --------------------------------------------------
# DESIGN
# --------------------------------------------------

st.markdown("""
<style>
.stApp {
    background-color: #FFF1DC;
    color: #4B172A;
}

header[data-testid="stHeader"] {
    background: #A5083F;
}

.block-container {
    padding-top: 5rem;
    padding-bottom: 6rem;
    max-width: 700px;
}

h1, h2, h3 {
    color: #A5083F;
}

div.stButton > button {
    background-color: #A5083F;
    color: white;
    border: none;
    border-radius: 12px;
    min-height: 42px;
}

div.stButton > button:hover {
    background-color: #7D062F;
    color: white;
}

div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea,
div[data-testid="stSelectbox"] div {
    border-radius: 10px;
}

.app-header {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 999;
    background: #A5083F;
    color: white;
    height: 58px;
    display: flex;
    align-items: center;
    padding-left: 18px;
    font-size: 22px;
    font-weight: bold;
}

.app-nav {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    z-index: 999;
    background: #A5083F;
    padding: 8px 2px;
    border-top: 2px solid #7D062F;
}

.ad-card {
    background: white;
    border-radius: 14px;
    padding: 12px;
    margin-bottom: 14px;
    border: 1px solid #E8C9C9;
}

.chat-them {
    background: #F4D6DF;
    border-radius: 14px 14px 14px 3px;
    padding: 10px;
    margin: 8px 20% 8px 0;
}

.chat-me {
    background: #FFE3B0;
    border-radius: 14px 14px 3px 14px;
    padding: 10px;
    margin: 8px 0 8px 20%;
    text-align: right;
}

.small-muted {
    color: #765D65;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# SUPABASE
# --------------------------------------------------

try:
    SUPABASE_URL = st.secrets["SUPABASE_URL"]
    SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception:
    st.error(
        "Die Supabase-Zugangsdaten fehlen. "
        "Bitte trage SUPABASE_URL und SUPABASE_KEY "
        "in den Streamlit-Secrets ein."
    )
    st.stop()

# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

defaults = {
    "page": "start",
    "user": None,
    "detail_id": None,
    "chat_ad": None,
    "chat_partner": None,
    "filter_category": "Alle",
    "profile_tab": "Meine Anzeigen",
    "auth_mode": "Anmelden"
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# --------------------------------------------------
# HILFSFUNKTIONEN
# --------------------------------------------------

def go(page):
    st.session_state.page = page
    st.rerun()


def current_user_id():
    return st.session_state.user.user.id


def get_profile():
    result = (
        supabase.table("profiles")
        .select("*")
        .eq("id", current_user_id())
        .execute()
    )
    if result.data:
        return result.data[0]
    return {}


def get_ads():
    result = (
        supabase.table("ads")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return result.data or []


def get_ad(ad_id):
    result = (
        supabase.table("ads")
        .select("*")
        .eq("id", ad_id)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def get_favorites():
    result = (
        supabase.table("favorites")
        .select("ad_id")
        .eq("user_id", current_user_id())
        .execute()
    )
    return {item["ad_id"] for item in (result.data or [])}


def toggle_favorite(ad_id):
    favorites = get_favorites()

    if ad_id in favorites:
        supabase.table("favorites").delete().eq(
            "user_id", current_user_id()
        ).eq("ad_id", ad_id).execute()
    else:
        supabase.table("favorites").insert({
            "user_id": current_user_id(),
            "ad_id": ad_id
        }).execute()

    st.rerun()


def profile_name(user_id):
    result = (
        supabase.table("profiles")
        .select("name, klasse")
        .eq("id", user_id)
        .limit(1)
        .execute()
    )
    if result.data:
        p = result.data[0]
        return p.get("name") or "Unbekannt"
    return "Unbekannt"


def image_url(path):
    if not path:
        return None
    return supabase.storage.from_("kleidung").get_public_url(path)


def upload_image(uploaded_file):
    extension = uploaded_file.name.split(".")[-1].lower()
    filename = f"{current_user_id()}/{uuid.uuid4()}.{extension}"
    content = uploaded_file.getvalue()

    supabase.storage.from_("kleidung").upload(
        path=filename,
        file=content,
        file_options={
            "content-type": uploaded_file.type,
            "upsert": "false"
        }
    )
    return filename


def open_detail(ad_id):
    st.session_state.detail_id = ad_id
    go("detail")


def start_chat(ad):
    st.session_state.chat_ad = ad["id"]
    st.session_state.chat_partner = ad["user_id"]
    go("chatdetail")


def show_ad_card(ad):
    favorites = get_favorites()
    is_favorite = ad["id"] in favorites
    url = image_url(ad.get("image_path"))

    st.markdown('<div class="ad-card">', unsafe_allow_html=True)

    col_image, col_heart = st.columns([5, 1])

    with col_image:
        if url:
            st.image(url, use_container_width=True)
        else:
            st.markdown(
                f"<div style='font-size:75px;text-align:center;'>"
                f"{EMOJI.get(ad['category'], '👕')}</div>",
                unsafe_allow_html=True
            )

        if st.button(
            f"{ad['category']} ansehen",
            key=f"open_{ad['id']}",
            use_container_width=True
        ):
            open_detail(ad["id"])

    with col_heart:
        heart = "❤️" if is_favorite else "🤍"
        if st.button(heart, key=f"fav_{ad['id']}"):
            toggle_favorite(ad["id"])

    st.markdown(
        f"**{html.escape(ad['category'])}**  \n"
        f"{html.escape(ad.get('description') or '')}  \n"
        f"<span class='small-muted'>"
        f"{html.escape(profile_name(ad['user_id']))}"
        f"</span>",
        unsafe_allow_html=True
    )

    if ad.get("price"):
        st.write(f"Preis: {ad['price']}")

    st.markdown('</div>', unsafe_allow_html=True)


def show_header():
    profile = get_profile()
    name = profile.get("name") or "TU ES"

    # Eigenes Logo wird verwendet, wenn logo.png vorhanden ist.
    import os
    if os.path.exists("logo.png"):
        logo_col, title_col = st.columns([1, 4])
        with logo_col:
            st.image("logo.png", width=65)
        with title_col:
            st.markdown(
                f"<h3 style='color:{BORDEAUX};margin-top:8px;'>"
                f"Tausch-Rausch</h3>",
                unsafe_allow_html=True
            )
    else:
        st.markdown(
            f"<div class='app-header'>TU ES &nbsp; Tausch-Rausch</div>",
            unsafe_allow_html=True
        )


def show_navigation():
    st.markdown('<div class="app-nav">', unsafe_allow_html=True)
    cols = st.columns(5)

    navigation = [
        ("🏠", "Start", "start"),
        ("🔍", "Suchen", "search"),
        ("➕", "Hochladen", "upload"),
        ("💬", "Chat", "chat"),
        ("👤", "Profil", "profile")
    ]

    for col, (icon, label, page) in zip(cols, navigation):
        with col:
            if st.button(
                f"{icon}\n{label}",
                key=f"nav_{page}",
                use_container_width=True
            ):
                go(page)

    st.markdown('</div>', unsafe_allow_html=True)

# --------------------------------------------------
# ANMELDUNG / REGISTRIERUNG
# --------------------------------------------------

if st.session_state.user is None:
    st.markdown(
        "<h1 style='text-align:center;'>TU ES</h1>"
        "<h2 style='text-align:center;'>Tausch-Rausch</h2>",
        unsafe_allow_html=True
    )

    st.write("Tausche und verkaufe Kleidung an deiner Schule!")

    st.session_state.auth_mode = st.radio(
        "Was möchtest du tun?",
        ["Anmelden", "Registrieren"],
        horizontal=True
    )

    email = st.text_input("E-Mail-Adresse")
    password = st.text_input("Passwort", type="password")

    if st.session_state.auth_mode == "Registrieren":
        name = st.text_input("Vor- und Nachname")
        klasse = st.text_input("Klasse")

        if st.button("Konto erstellen", use_container_width=True):
            if not email or not password or not name:
                st.warning("Bitte fülle alle Pflichtfelder aus.")
            else:
                try:
                    result = supabase.auth.sign_up({
                        "email": email,
                        "password": password
                    })

                    if result.user:
                        supabase.table("profiles").upsert({
                            "id": result.user.id,
                            "name": name,
                            "klasse": klasse
                        }).execute()

                        st.success(
                            "Konto erstellt! Falls eine "
                            "E-Mail-Bestätigung verlangt wird, "
                            "bestätige zuerst deine E-Mail-Adresse."
                        )
                except Exception as e:
                    st.error(f"Registrierung fehlgeschlagen: {e}")

    else:
        if st.button("Anmelden", use_container_width=True):
            try:
                result = supabase.auth.sign_in_with_password({
                    "email": email,
                    "password": password
                })
                st.session_state.user = result
                go("start")
            except Exception:
                st.error("Anmeldung fehlgeschlagen. Prüfe E-Mail und Passwort.")

    st.stop()

# --------------------------------------------------
# ANGEMELDETE APP
# --------------------------------------------------

show_header()

# ---------------- STARTSEITE ----------------------

if st.session_state.page == "start":
    st.title("Willkommen bei Tausch-Rausch!")

    import os
    if os.path.exists("schule.png"):
        st.image("schule.png", use_container_width=True)

    st.write(
        "Entdecke Kleidung von anderen Schüler/-innen "
        "oder lade deine eigenen Sachen hoch."
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔍 Tauschen / Kaufen", use_container_width=True):
            go("search")

    with col2:
        if st.button("➕ Hochladen", use_container_width=True):
            go("upload")

    st.subheader("Neue Anzeigen")

    ads = get_ads()
    if not ads:
        st.info("Es gibt noch keine Anzeigen. Sei die erste Person!")
    else:
        for ad in ads[:6]:
            show_ad_card(ad)

# ---------------- SUCHSEITE -----------------------

elif st.session_state.page == "search":
    st.title("Suchen")

    category = st.selectbox(
        "Kategorie",
        ["Alle"] + KATEGORIEN,
        key="search_category"
    )

    mode = st.selectbox(
        "Was suchst du?",
        ["Alles", "Tauschen", "Kaufen"]
    )

    ads = get_ads()

    for ad in ads:
        if category != "Alle" and ad["category"] != category:
            continue

        if mode != "Alles" and ad["mode"] not in [mode, "Beides"]:
            continue

        if ad["user_id"] == current_user_id():
            continue

        show_ad_card(ad)

    if not ads:
        st.info("Es wurden noch keine Kleidungsstücke hochgeladen.")

# ---------------- DETAILSEITE ---------------------

elif st.session_state.page == "detail":
    ad = get_ad(st.session_state.detail_id)

    if not ad:
        st.warning("Diese Anzeige wurde nicht gefunden.")
        go("search")

    st.title("Anzeige")

    url = image_url(ad.get("image_path"))
    if url:
        st.image(url, use_container_width=True)
    else:
        st.markdown(
            f"<div style='font-size:100px;text-align:center;'>"
            f"{EMOJI.get(ad['category'], '👕')}</div>",
            unsafe_allow_html=True
        )

    st.subheader(ad["category"])
    st.write(ad.get("description") or "")
    st.write(f"Angeboten von: {profile_name(ad['user_id'])}")
    st.write(f"Art: {ad['mode']}")

    if ad.get("price"):
        st.write(f"Preis: {ad['price']}")

    if ad["user_id"] != current_user_id():
        if st.button("Zum Chat", use_container_width=True):
            start_chat(ad)

    if st.button("Zurück zur Suche"):
        go("search")

# ---------------- HOCHLADEN -----------------------

elif st.session_state.page == "upload":
    st.title("Kleidungsstück hochladen")

    uploaded_file = st.file_uploader(
        "Foto auswählen",
        type=["jpg", "jpeg", "png"]
    )

    category = st.selectbox("Kategorie", KATEGORIEN)

    mode = st.radio(
        "Was möchtest du anbieten?",
        ["Tauschen", "Kaufen", "Beides"],
        horizontal=True
    )

    price = st.text_input(
        "Preis (bei Tauschen optional)",
        placeholder="z. B. 10 €"
    )

    description = st.text_area(
        "Beschreibung",
        placeholder="Beschreibe dein Kleidungsstück ..."
    )

    if uploaded_file:
        st.image(uploaded_file, use_container_width=True)

    if st.button("Veröffentlichen", use_container_width=True):
        if not uploaded_file:
            st.warning("Bitte lade zuerst ein Foto hoch.")
        else:
            try:
                path = upload_image(uploaded_file)

                supabase.table("ads").insert({
                    "user_id": current_user_id(),
                    "category": category,
                    "mode": mode,
                    "price": price,
                    "description": description,
                    "image_path": path
                }).execute()

                st.success("Deine Anzeige wurde veröffentlicht!")
                go("start")

            except Exception as e:
                st.error(f"Fehler beim Hochladen: {e}")

# ---------------- CHATÜBERSICHT -------------------

elif st.session_state.page == "chat":
    st.title("Meine Chats")

    result = (
        supabase.table("messages")
        .select("*")
        .or_(
            f"sender_id.eq.{current_user_id()},"
            f"receiver_id.eq.{current_user_id()}"
        )
        .order("created_at", desc=True)
        .execute()
    )

    messages = result.data or []
    partners = {}

    for message in messages:
        partner = (
            message["receiver_id"]
            if message["sender_id"] == current_user_id()
            else message["sender_id"]
        )

        if partner not in partners:
            partners[partner] = message

    if not partners:
        st.info("Du hast noch keine Nachrichten.")
    else:
        for partner, message in partners.items():
            name = profile_name(partner)
            if st.button(
                f"💬 {name} – Unterhaltung öffnen",
                key=f"partner_{partner}",
                use_container_width=True
            ):
                st.session_state.chat_partner = partner
                st.session_state.chat_ad = message.get("ad_id")
                go("chatdetail")

# ---------------- CHATDETAIL ----------------------

elif st.session_state.page == "chatdetail":
    partner = st.session_state.chat_partner

    if not partner:
        st.warning("Kein Chat ausgewählt.")
        go("chat")

    st.title(f"Chat mit {profile_name(partner)}")

    result = (
        supabase.table("messages")
        .select("*")
        .or_(
            f"and(sender_id.eq.{current_user_id()},"
            f"receiver_id.eq.{partner}),"
            f"and(sender_id.eq.{partner},"
            f"receiver_id.eq.{current_user_id()})"
        )
        .order("created_at")
        .execute()
    )

    for message in result.data or []:
        css_class = (
            "chat-me"
            if message["sender_id"] == current_user_id()
            else "chat-them"
        )
        st.markdown(
            f"<div class='{css_class}'>"
            f"{html.escape(message['message'])}</div>",
            unsafe_allow_html=True
        )

    with st.form("send_message", clear_on_submit=True):
        new_message = st.text_input("Nachricht schreiben ...")
        submitted = st.form_submit_button("Senden")

        if submitted and new_message.strip():
            supabase.table("messages").insert({
                "sender_id": current_user_id(),
                "receiver_id": partner,
                "ad_id": st.session_state.chat_ad,
                "message": new_message.strip()
            }).execute()
            st.rerun()

# ---------------- PROFIL --------------------------

elif st.session_state.page == "profile":
    st.title("Mein Profil")

    profile = get_profile()

    st.subheader(profile.get("name") or "Mein Profil")
    st.write(f"Klasse: {profile.get('klasse') or 'Nicht angegeben'}")

    tab = st.radio(
        "Anzeigen",
        ["Meine Anzeigen", "Favoriten"],
        horizontal=True
    )

    ads = get_ads()

    if tab == "Meine Anzeigen":
        own_ads = [
            ad for ad in ads
            if ad["user_id"] == current_user_id()
        ]

        if not own_ads:
            st.info("Du hast noch keine Anzeigen.")
        else:
            for ad in own_ads:
                show_ad_card(ad)

    else:
        favorite_ids = get_favorites()
        favorite_ads = [
            ad for ad in ads
            if ad["id"] in favorite_ids
        ]

        if not favorite_ads:
            st.info("Du hast noch keine Favoriten gespeichert.")
        else:
            for ad in favorite_ads:
                show_ad_card(ad)

    if st.button("Profil bearbeiten", use_container_width=True):
        go("profile_edit")

    if st.button("Abmelden", use_container_width=True):
        supabase.auth.sign_out()
        st.session_state.user = None
        go("start")

# ---------------- PROFIL BEARBEITEN ----------------

elif st.session_state.page == "profile_edit":
    st.title("Profil bearbeiten")

    profile = get_profile()

    name = st.text_input(
        "Name",
        value=profile.get("name") or ""
    )

    klasse = st.text_input(
        "Klasse",
        value=profile.get("klasse") or ""
    )

    if st.button("Speichern", use_container_width=True):
        supabase.table("profiles").upsert({
            "id": current_user_id(),
            "name": name,
            "klasse": klasse
        }).execute()

        st.success("Dein Profil wurde gespeichert.")
        go("profile")

    if st.button("Zurück"):
        go("profile")

# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

show_navigation()
