import streamlit as st
import requests
from bs4 import BeautifulSoup
import json
import os
import pandas as pd

FILENAME = "wishlist.json"

# --- BESTANDSBEHEER ---

def laad_wishlist():
    if os.path.exists(FILENAME):
        with open(FILENAME, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def sla_wishlist_op(wishlist):
    with open(FILENAME, "w", encoding="utf-8") as f:
        json.dump(wishlist, f, ensure_ascii=False, indent=4)

import cloudscraper
import json
from bs4 import BeautifulSoup

import cloudscraper
import json
from bs4 import BeautifulSoup

# --- ROBUUSTE SCRAPER FUNCTIES ---

# Haalt het token veilig op uit de Streamlit instellingen of lokaal
import secrets

try:
    DISCOGS_USER_TOKEN = st.secrets["DISCOGS_USER_TOKEN"]
except Exception:
    DISCOGS_USER_TOKEN = "XwUdbvrRhaaemdVwRGuNOaNsCWUbLcvFgNqETvUa" # Fallback voor lokaal testen 

def haal_discogs_info_op(url):
    try:
        # Haal het Release-ID of Master-ID uit de Discogs URL
        # Voorbeeld URL: https://www.discogs.com/release/1234567-Artiest-Album
        release_id = None
        
        if "/release/" in url:
            release_id = url.split("/release/")[1].split("-")[0]
        elif "/master/" in url:
            release_id = url.split("/master/")[1].split("-")[0]
            
        if not release_id:
            return "Onbekend", "Onbekend", None

        # Gebruik de officiële Discogs API
        api_url = f"https://api.discogs.com/releases/{release_id}"
        headers = {
            'User-Agent': 'MijnWishlistApp/1.0',
            'Authorization': f'Discogs token={DISCOGS_USER_TOKEN}'
        }
        
        response = requests.get(api_url, headers=headers, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            
            # Albumtitel
            album = data.get('title', 'Onbekend')
            
            # Artiest
            artiesten = data.get('artists', [])
            if artiesten:
                artiest = ", ".join([a.get('name', '') for a in artiesten if 'name' in a])
                # Verwijder Discogs nummers achter namen (zoals "Artiest (2)")
                import re
                artiest = re.sub(r'\s\(\d+\)', '', artiest)
            else:
                artiest = "Onbekend"
                
            # Cover / Hoes
            images = data.get('images', [])
            cover_url = images[0].get('resource_url') if images else None
            
            return artiest.strip(), album.strip(), cover_url

        return "Onbekend", "Onbekend", None

    except Exception:
        return "Onbekend", "Onbekend", None

def haal_bandcamp_info_op(url):
    try:
        scraper = cloudscraper.create_scraper()
        response = scraper.get(url, timeout=10)
        
        artiest, album, cover_url = "Onbekend", "Onbekend", None
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            if meta_image := soup.find('meta', property='og:image'):
                cover_url = meta_image.get('content')
            
            if meta_artist := soup.find('meta', property='og:site_name'):
                artiest = meta_artist.get('content', '')
            
            if meta_title := soup.find('meta', property='og:title'):
                volledige_titel = meta_title.get('content', '')
                if " by " in volledige_titel:
                    album, artiest_van_titel = volledige_titel.split(" by ", 1)
                    if artiest == "Onbekend" or not artiest:
                        artiest = artiest_van_titel
                else:
                    album = volledige_titel

        return artiest.strip(), album.strip(), cover_url
    except Exception:
        return "Onbekend", "Onbekend", None


def haal_album_info_op(url):
    if "bandcamp.com" in url:
        return haal_bandcamp_info_op(url)
    elif "discogs.com" in url:
        return haal_discogs_info_op(url)
    else:
        return "Onbekend", url, None

# --- APP SETUP ---

st.set_page_config(page_title="Mijn Platen Verlanglijst", page_icon="🎵", layout="wide")
st.title("🎵 Pro Platen Verlanglijst")

if "wishlist" not in st.session_state:
    st.session_state.wishlist = laad_wishlist()

# --- GEBRUIKERSINTERFACE: INVOER ---

with st.container():
    url = st.text_input("Plak hier een Bandcamp of Discogs link:")
    if st.button("Toevoegen aan lijst", type="primary"):
        if url:
            with st.spinner("Informatie, artiest en hoes ophalen..."):
                artiest, album, cover = haal_album_info_op(url)
                
                st.session_state.wishlist.append({
                    "artist": artiest,
                    "album": album,
                    "format": "Digitaal",  # Standaard waarde
                    "url": url, 
                    "cover": cover, 
                    "state": "Nieuw",
                    "price": "",
                    "note": "",
                    "done": False
                })
                sla_wishlist_op(st.session_state.wishlist)
                st.success(f"Toegevoegd: {artiest} - {album}")
                st.rerun()

st.divider()

# --- FILTERS & EXPORT ---

st.subheader("⚙️ Filters & Opties")
f_col1, f_col2, f_col3, f_col4 = st.columns([0.25, 0.25, 0.25, 0.25])

with f_col1:
    filter_status = st.selectbox("Status Filter", ["Alles", "Nog te kopen", "Gekocht"])
with f_col2:
    filter_staat = st.selectbox("Staat Filter", ["Alles", "Nieuw", "Oud"])
with f_col3:
    filter_format = st.selectbox("Format Filter", ["Alles", "Digitaal", "Fysiek"])

with f_col4:
    st.write(" ")
    if st.session_state.wishlist:
        df = pd.DataFrame(st.session_state.wishlist)
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Exporteer naar CSV",
            data=csv,
            file_name='platen_verlanglijst.csv',
            mime='text/csv',
        )

st.divider()

# --- VERLANGLIJST WEERGAVE ---

st.subheader("📋 Je Verlanglijst")

if not st.session_state.wishlist:
    st.info("Je verlanglijst is nog leeg. Voeg hierboven een link toe!")

# Headers tonen
h_col1, h_col2, h_col3, h_col4, h_col5, h_col6, h_col7, h_col8, h_col9 = st.columns([0.05, 0.10, 0.18, 0.18, 0.12, 0.10, 0.08, 0.13, 0.06])
h_col1.write("**Vink**")
h_col2.write("**Hoes**")
h_col3.write("**Artiest**")
h_col4.write("**Album**")
h_col5.write("**Format**")
h_col6.write("**Staat**")
h_col7.write("**Prijs**")
h_col8.write("**Notitie**")
h_col9.write("**Actie**")

# Lijst doorlopen en filteren
for i, item in enumerate(st.session_state.wishlist):
    
    # Filter logica
    if filter_status == "Nog te kopen" and item["done"]:
        continue
    if filter_status == "Gekocht" and not item["done"]:
        continue
    if filter_staat != "Alles" and item.get("state", "Nieuw") != filter_staat:
        continue
    if filter_format != "Alles" and item.get("format", "Digitaal") != filter_format:
        continue

    c1, c2, c3, c4, c5, c6, c7, c8, c9 = st.columns([0.05, 0.10, 0.18, 0.18, 0.12, 0.10, 0.08, 0.13, 0.06])
    
    # 1. Vinkje
    with c1:
        is_done = st.checkbox("", value=item["done"], key=f"done_{i}", label_visibility="collapsed")
        if is_done != item["done"]:
            st.session_state.wishlist[i]["done"] = is_done
            sla_wishlist_op(st.session_state.wishlist)
            st.rerun()

    # 2. Hoes
    with c2:
        if item.get("cover"):
            st.image(item["cover"], width=60)
        else:
            st.write("🖼️")

    # 3. Artiest
    with c3:
        st.write(f"~~{item.get('artist', 'Onbekend')}~~" if item["done"] else f"**{item.get('artist', 'Onbekend')}**")

    # 4. Album (+ Link)
    with c4:
        st.markdown(f"[{item.get('album', 'Link')}]({item['url']})")

    # 5. Format (Digitaal / Fysiek)
    with c5:
        huidig_format = item.get("format", "Digitaal")
        gekozen_format = st.selectbox(
            "", 
            ["Digitaal", "Fysiek"], 
            index=0 if huidig_format == "Digitaal" else 1, 
            key=f"format_{i}", 
            label_visibility="collapsed"
        )
        if gekozen_format != huidig_format:
            st.session_state.wishlist[i]["format"] = gekozen_format
            sla_wishlist_op(st.session_state.wishlist)
            st.rerun()

    # 6. Staat (Nieuw / Oud)
    with c6:
        huidige_staat = item.get("state", "Nieuw")
        gekozen_staat = st.selectbox("", ["Nieuw", "Oud"], index=0 if huidige_staat == "Nieuw" else 1, key=f"state_{i}", label_visibility="collapsed")
        if gekozen_staat != huidige_staat:
            st.session_state.wishlist[i]["state"] = gekozen_staat
            sla_wishlist_op(st.session_state.wishlist)
            st.rerun()

    # 7. Prijs
    with c7:
        prijs = st.text_input("", value=item.get("price", ""), placeholder="€", key=f"price_{i}", label_visibility="collapsed")
        if prijs != item.get("price", ""):
            st.session_state.wishlist[i]["price"] = prijs
            sla_wishlist_op(st.session_state.wishlist)

    # 8. Notities
    with c8:
        notitie = st.text_input("", value=item.get("note", ""), placeholder="Notitie...", key=f"note_{i}", label_visibility="collapsed")
        if notitie != item.get("note", ""):
            st.session_state.wishlist[i]["note"] = notitie
            sla_wishlist_op(st.session_state.wishlist)

    # 9. Verwijderen
    with c9:
        if st.button("🗑️", key=f"del_{i}"):
            st.session_state.wishlist.pop(i)
            sla_wishlist_op(st.session_state.wishlist)
            st.rerun()