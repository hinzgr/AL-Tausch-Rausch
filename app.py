
import streamlit as st
from supabase import create_client
from datetime import datetime, timezone
from uuid import uuid4
from pathlib import Path
import html
import mimetypes

# --------------------------------------------------
# GRUNDEINSTELLUNGEN
# --------------------------------------------------

st.set_page_config(
    page_title="Tausch-Rausch",
    page_icon="👕",
    layout="wide",
    initial_sidebar_state="collapsed"
)

CATEGORIES = [
    "Hose", "T-shirt", "Pullover", "Mütze", "Schal",
    "Kleid", "Rock", "Handschuhe", "Schuhe"
]

CONDITIONS = ["Neu", "Wie neu", "Gut", "Gebraucht"]

# --------------------------------------------------
# DESIGN
# --------------------------------------------------

st.markdown("""
<style>
    .stApp {
        background-color: #f7f0e5;
        color: #38252b;
    }

    header[data-testid="stHeader"] {
        background: transparent;
    }

    [data-testid="stSidebar"] {
        display: none;
    }

    .main .block-container {
        padding-top: 6rem;
        padding-bottom: 7rem;
        max-width: 1100px;
    }

    .tr-header {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        z-index: 999;
        background: #651d32;
        color: white;
        padding: 12px 22px;
        display: flex;
        align-items: center;
        gap: 14px;
        box-shadow: 0 2px 8px #0002;
    }

    .tr-header img {
        width: 48px;
        height: 48px;
        object-fit: contain;
    }

    .tr-header h2 {
        margin: 0;
        color: white;
        font-size: 23px;
    }

    .tr-nav {
        position: fixed;
        bottom: 0;
        left: 0;
        width: 100%;
        z-index: 999;
        background: #651d32;
        display: flex;
        justify-content: space-around;
        padding: 10px 2px;
        box-shadow: 0 -2px 8px #0002;
    }

    .tr-nav a {
        color: white !important;
        text-decoration: none !important;
        font-size: 13px;
        text-align: center;
        flex: 1;
    }

    .tr-nav a:hover {
        color: #f1c8d3 !important;
    }

    .tr-card {
        position: relative;
        display: block;
        background: white;
        border-radius: 13px;
        overflow: hidden;
        box-shadow: 0 2px 8px #0001;
        text-decoration: none !important;
        color: #38252b !important;
        margin-bottom: 10px;
    }

    .tr-card img {
        display: block;
        width: 100%;
        aspect-ratio: 1 / 1;
        object-fit: cover;
    }

    .tr-card-info {
        padding: 10px;
    }

    .tr-card-title {
        font-weight: bold;
        font-size: 16px;
    }

    .tr-heart {
        position: absolute;
        top: 9px;
        right: 9px;
        background: white;
        border-radius: 50%;
        width: 34px;
        height: 34px;
        text-align: center;
        line-height: 34px;
        font-size: 20px;
        text-decoration: none !important;
        box-shadow: 0 1px 5px #0004;
    }

    .stButton > button {
        background-color: #651d32;
        color: white;
        border: none;
        border-radius: 9px;
    }

    .stButton > button:hover {
        background-color: #84334a;
        color: white;
    }

    h1, h2, h3 {
        color: #651d32;
    }

    a {
        color: #651d32;
    }
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# SUPABASE – ANONYME SITZUNG
# --------------------------------------------------

def get_supabase():
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]
    except Exception as e:
        st.error("Fehler beim Lesen der Secrets:")
        st.code(f"{type(e).__name__}: {e}")
        st.stop()

    try:
        client = create_client(url, key)
    except Exception as e:
        st.error("Fehler beim Erstellen der Supabase-Verbindung:")
        st.code(f"{type(e).__name__}: {e}")
        st.stop()

    try:
        response = client.auth.sign_in_anonymously()

        if not response.user:
            st.error("Supabase hat keinen anonymen Nutzer zurückgegeben.")
            st.stop()

        st.session_state.supabase_client = client
        st.session_state.anonymous_user_id = response.user.id

        return client

    except Exception as e:
        st.error("Fehler bei der anonymen Anmeldung:")
        st.code(f"{type(e).__name__}: {e}")
        st.stop()



sb = get_supabase()
user = sb.auth.get_user().user
user_id = user.id

# --------------------------------------------------
# NUTZERPROFIL
# --------------------------------------------------

def get_profile():
    result = sb.table("profiles").select("*").eq(
        "id", user_id
    ).execute()

    if result.data:
        return result.data[0]

    name = "Gast-" + str(user_id)[:5]

    sb.table("profiles").insert({
        "id": user_id,
        "display_name": name
    }).execute()

    return {"id": user_id, "display_name": name}


profile = get_profile()

# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

if "page" not in st.session_state:
    st.session_state.page = "Start"

if "selected_ad" not in st.session_state:
    st.session_state.selected_ad = None

# Klick auf Anzeigenbild oder Herz über URL
params = st.query_params

if "ad" in params:
    st.session_state.selected_ad = params["ad"]
    st.session_state.page = "Detail"
    st.query_params.clear()

if "favorite" in params:
    favorite_id = params["favorite"]

    existing = sb.table("favorites").select("*").eq(
        "user_id", user_id
    ).eq("ad_id", favorite_id).execute()

    if existing.data:
        sb.table("favorites").delete().eq(
            "user_id", user_id
        ).eq("ad_id", favorite_id).execute()
    else:
        sb.table("favorites").insert({
            "user_id": user_id,
            "ad_id": favorite_id
        }).execute()

    st.query_params.clear()
    st.rerun()

# --------------------------------------------------
# KOPFBEREICH
# --------------------------------------------------

logo_path = Path("logo.png")

logo_html = ""
if logo_path.exists():
    import base64
    logo_data = base64.b64encode(logo_path.read_bytes()).decode()
    logo_html = (
        f'<img src="data:image/png;base64,{logo_data}" alt="TU ES Logo">'
    )

st.markdown(
    f"""
    <div class="tr-header">
        {logo_html}
        <h2>Tausch-Rausch</h2>
    </div>
    """,
    unsafe_allow_html=True
)

# --------------------------------------------------
# UNTERE NAVIGATION
# --------------------------------------------------

st.markdown("""
<div class="tr-nav">
    <a href="?page=Start">🏠<br>Start</a>
    <a href="?page=Suchen">🔎<br>Suchen</a>
    <a href="?page=Hochladen">➕<br>Hochladen</a>
    <a href="?page=Chat">💬<br>Chat</a>
    <a href="?page=Profil">👤<br>Profil</a>
</div>
""", unsafe_allow_html=True)

if "page" in params:
    page = params["page"]
    if page in ["Start", "Suchen", "Hochladen", "Chat", "Profil"]:
        st.session_state.page = page
    st.query_params.clear()

page = st.session_state.page

# --------------------------------------------------
# HILFSFUNKTIONEN
# --------------------------------------------------

def get_ads():
    result = sb.table("ads").select("*").order(
        "created_at", desc=True
    ).execute()
    return result.data or []


def get_favorites():
    result = sb.table("favorites").select("ad_id").eq(
        "user_id", user_id
    ).execute()
    return [item["ad_id"] for item in result.data]


def show_ad_card(ad, favorite_ids):
    ad_id = str(ad["id"])
    image_url = ad.get("image_url") or ""
    title = html.escape(ad.get("title", "Kleidungsstück"))
    price = html.escape(str(ad.get("price", "Zu verschenken")))
    category = html.escape(ad.get("category", ""))

    if not image_url:
        return

    heart = "❤️" if ad_id in favorite_ids else "♡"

    st.markdown(
        f"""
        <div class="tr-card">
            <a href="?ad={html.escape(ad_id)}">
                <img src="{html.escape(image_url)}">
                <div class="tr-card-info">
                    <div class="tr-card-title">{title}</div>
                    <div>{category}</div>
                    <div>{price} €</div>
                </div>
            </a>
            <a class="tr-heart" href="?favorite={html.escape(ad_id)}">
                {heart}
            </a>
        </div>
        """,
        unsafe_allow_html=True
    )


def show_ads_grid(ads):
    favorites = get_favorites()

    if not ads:
        st.info("Es gibt noch keine Anzeigen. Sei die erste Person, die etwas hochlädt!")
        return

    columns = st.columns(2)

    for index, ad in enumerate(ads):
        with columns[index % 2]:
            show_ad_card(ad, favorites)


# --------------------------------------------------
# STARTSEITE
# --------------------------------------------------

if page == "Start":
    st.title("Willkommen bei Tausch-Rausch!")

    school_path = Path("schule.png")
    if school_path.exists():
        st.image(str(school_path), use_container_width=True)

    st.write(
        "Hier kannst du Kleidung mit anderen Schülerinnen und "
        "Schülern tauschen oder verkaufen."
    )

    st.subheader("Neueste Anzeigen")
    show_ads_grid(get_ads())

# --------------------------------------------------
# SUCHEN
# --------------------------------------------------

elif page == "Suchen":
    st.title("Kleidung suchen")

    search = st.text_input("Wonach suchst du?")

    category = st.selectbox(
        "Kategorie auswählen",
        ["Alle Kategorien"] + CATEGORIES
    )

    ads = get_ads()

    if category != "Alle Kategorien":
        ads = [a for a in ads if a.get("category") == category]

    if search:
        ads = [
            a for a in ads
            if search.lower() in (
                a.get("title", "") + " " + a.get("description", "")
            ).lower()
        ]

    show_ads_grid(ads)

# --------------------------------------------------
# ANZEIGENDETAILS
# --------------------------------------------------

elif page == "Detail":
    st.title("Anzeige")

    ad_id = st.session_state.selected_ad

    if not ad_id:
        st.warning("Bitte wähle zuerst eine Anzeige aus.")
    else:
        result = sb.table("ads").select("*").eq(
            "id", ad_id
        ).execute()

        if not result.data:
            st.error("Diese Anzeige wurde nicht gefunden.")
        else:
            ad = result.data[0]

            if ad.get("image_url"):
                st.image(ad["image_url"], use_container_width=True)

            st.subheader(ad["title"])
            st.write("Kategorie:", ad.get("category", ""))
            st.write("Größe:", ad.get("size", "Keine Angabe"))
            st.write("Zustand:", ad.get("condition", ""))
            st.write("Preis:", ad.get("price", "0"), "€")
            st.write(ad.get("description", ""))

            st.write("Angeboten von:", ad.get("owner_name", "Gast"))

            if ad["owner_id"] != user_id:
                if st.button("Nachricht schreiben"):
                    st.session_state.chat_ad = ad_id
                    st.session_state.chat_receiver = ad["owner_id"]
                    st.session_state.page = "Chat"
                    st.rerun()

            if ad["owner_id"] == user_id:
                if st.button("Anzeige löschen"):
                    sb.table("ads").delete().eq(
                        "id", ad_id
                    ).eq("owner_id", user_id).execute()

                    st.session_state.selected_ad = None
                    st.session_state.page = "Start"
                    st.success("Anzeige gelöscht.")
                    st.rerun()

# --------------------------------------------------
# HOCHLADEN
# --------------------------------------------------

elif page == "Hochladen":
    st.title("Kleidung hochladen")

    with st.form("upload_form"):
        title = st.text_input("Titel")
        category = st.selectbox("Kategorie", CATEGORIES)
        size = st.text_input("Größe")
        condition = st.selectbox("Zustand", CONDITIONS)
        price = st.number_input("Preis in Euro", min_value=0.0, step=1.0)
        description = st.text_area("Beschreibung")
        image = st.file_uploader(
            "Bild hochladen",
            type=["jpg", "jpeg", "png", "webp"]
        )

        submitted = st.form_submit_button("Anzeige veröffentlichen")

    if submitted:
        if not title.strip() or not image:
            st.error("Bitte gib einen Titel ein und lade ein Bild hoch.")
        else:
            try:
                extension = Path(image.name).suffix.lower()
                image_path = f"{user_id}/{uuid4()}{extension}"
                content_type = image.type or mimetypes.guess_type(
                    image.name
                )[0] or "image/jpeg"

                sb.storage.from_("kleidung").upload(
                    image_path,
                    image.getvalue(),
                    {
                        "content-type": content_type,
                        "upsert": "true"
                    }
                )

                image_url = sb.storage.from_(
                    "kleidung"
                ).get_public_url(image_path)

                sb.table("ads").insert({
                    "title": title.strip(),
                    "category": category,
                    "size": size.strip(),
                    "condition": condition,
                    "price": price,
                    "description": description.strip(),
                    "image_url": image_url,
                    "image_path": image_path,
                    "owner_id": user_id,
                    "owner_name": profile["display_name"]
                }).execute()

                st.success("Deine Anzeige wurde veröffentlicht!")
                st.session_state.page = "Start"
                st.rerun()

            except Exception as e:
                st.error(f"Beim Hochladen ist ein Fehler aufgetreten: {e}")

# --------------------------------------------------
# CHAT
# --------------------------------------------------

elif page == "Chat":
    st.title("Deine Nachrichten")

    if "chat_ad" not in st.session_state:
        st.info("Öffne eine Anzeige und wähle 'Nachricht schreiben', um einen Chat zu beginnen.")
    else:
        ad_id = st.session_state.chat_ad
        receiver_id = st.session_state.chat_receiver

        messages = sb.table("messages").select("*").eq(
            "ad_id", ad_id
        ).order("created_at").execute()

        for message in messages.data or []:
            if message["sender_id"] == user_id:
                st.chat_message("user").write(message["content"])
            else:
                st.chat_message("assistant").write(message["content"])

        new_message = st.chat_input("Nachricht schreiben...")

        if new_message:
            sb.table("messages").insert({
                "ad_id": ad_id,
                "sender_id": user_id,
                "receiver_id": receiver_id,
                "content": new_message
            }).execute()
            st.rerun()

# --------------------------------------------------
# PROFIL
# --------------------------------------------------

elif page == "Profil":
    st.title("Mein Profil")

    st.write("Dein Anzeigename:", profile["display_name"])

    new_name = st.text_input(
        "Anzeigenamen ändern",
        value=profile["display_name"]
    )

    if st.button("Profil speichern"):
        if new_name.strip():
            sb.table("profiles").update({
                "display_name": new_name.strip()
            }).eq("id", user_id).execute()

            st.success("Dein Profil wurde gespeichert.")
            st.rerun()

    st.subheader("Meine Anzeigen")

    my_ads = sb.table("ads").select("*").eq(
        "owner_id", user_id
    ).order("created_at", desc=True).execute()

    show_ads_grid(my_ads.data or [])

    st.subheader("Meine Favoriten")

    favorite_ids = get_favorites()

    if favorite_ids:
        favorite_ads = sb.table("ads").select("*").in_(
            "id", favorite_ids
        ).execute()
        show_ads_grid(favorite_ads.data or [])
    else:
        st.info("Du hast noch keine Favoriten gespeichert.")
