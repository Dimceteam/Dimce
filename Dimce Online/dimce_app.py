"""
DimCE - interface web (Streamlit), calquée sur l'interface bureau PySide6 (dimce_gui_qt.py).

À placer dans le même dossier que dimce.py, DataCE.mat, tableautarif.csv (et assets/), puis :
    pip install streamlit numpy pandas scipy matplotlib openpyxl
    streamlit run dimce_app.py

Le fichier .streamlit/config.toml fournit les couleurs de base (bordeaux #800000).
"""
import base64
import html
import io
import os
import tempfile
import threading
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.figure import Figure

import dimce as d

ASSETS = Path(d.DOSSIER) / "assets"
TYPES = list(d.RENDEMENT)

# --------------------------------------------------------------------------- #
# RÉGLAGE DES TAILLES DE POLICE (en pt) : modifiez simplement ces valeurs
# (décimales autorisées, par ex. 10.5), enregistrez, puis rechargez la page.
# --------------------------------------------------------------------------- #
TAILLE_TEXTE = 10          # texte général et libellés (« Fournisseur : », « Nom », etc.)
TAILLE_CHAMPS = 10         # texte dans les champs de saisie et les listes déroulantes fermées
TAILLE_LISTES = 10         # options des listes déroulantes ouvertes
TAILLE_BOUTONS = 10        # boutons (Fichier, Aide, Ajouter membre, Exporter, etc.)
TAILLE_GROS_BOUTONS = 13   # « Lancer l'optimisation » et « Configuration par défaut »
TAILLE_TABLEAUX = 10       # cellules et en-têtes des tableaux
TAILLE_TITRES_CADRES = 10  # titres des cadres (« Producteur », « Résultats », etc.)
TAILLE_VALEURS = 10        # valeurs sur fond bordeaux (résultats, informations sur la CE)
TAILLE_ONGLETS = 15        # titres des onglets (Simulation CE, Personnaliser la CE, Tarifs)

_icone_page = next((p for p in (ASSETS / "app_icon.png", Path(d.DOSSIER) / "dimce.ico")
                    if p.exists()), None)
st.set_page_config(page_title="DimCE 1.3", page_icon=str(_icone_page) if _icone_page else None,
                   layout="wide", initial_sidebar_state="collapsed")

# Limites pour un usage multi-utilisateurs (réglables par variables d'environnement)
NB_CONSO_MAX = int(os.environ.get("DIMCE_MAX_CONSO", 100))
NB_SIMUL_PARALLELES = int(os.environ.get("DIMCE_MAX_SIMUL", 2))

ss = st.session_state

DEFAUTS = {
    "fournisseur": "Total Energie", "f_prix_vente": "0.09", "f_prix_achat": "0.08",
    "partage": False, "mode": "rapide", "type_prod": "Solaire", "f_puiss": "4",
    "f_nbprod": "1", "f_conso_prod": "3500", "f_conso": "3500", "f_nbmax": "10",
}
CHAMPS_MEMBRE = [("Conso. particulier (kWh/an)", "3500", "part"),
                 ("Conso. industrie (kWh/an)", "0", "usine"),
                 ("Conso. administration (kWh/an)", "0", "admin"),
                 ("Solaire (kW)", "0", "sol"), ("Éolien (kW)", "0", "eol"),
                 ("Bio/Cogén. (kW)", "0", "bio"),
                 ("Puissance batterie (kW)", "0", "pbat"),
                 ("Capacité batterie (kWh)", "0", "cbat")]
COLS_OPTI = ("Nbr de Consommateurs", "Autosuffisance Conso.", "Surplus Vendu CE",
             "Gain consommateur", "Gain producteur")
COLS_GAIN = ("Nom", "Autosuffisance", "Autoconsommation", "Achat CE", "Surplus vendu CE",
             "Gain grâce à la CE")

# --------------------------------------------------------------------------- #
# Thèmes (clair par défaut, sombre au choix) et feuille de style
# --------------------------------------------------------------------------- #
THEMES = {
    "Clair": dict(bg="#F0F0F0", panel="#FFFFFF", txt="#262626", border="#BBBBBB",
                  inb="#AAAAAA", btn="#E1E1E1", btnh="#D5D5D5", tab="#CFCFCF",
                  tabsel="#FFFFFF", alt="#F0F0F0", head="#E6E6E6", grid="#DDDDDD",
                  disbg="#E4E4E4", distxt="#888888", accent="#800000", pbar="#DDDDDD",
                  scheme="light"),
    "Sombre": dict(bg="#1E1F22", panel="#2B2D31", txt="#E6E6E6", border="#4A4D52",
                   inb="#5A5D63", btn="#3A3D42", btnh="#4A4E55", tab="#16171A",
                   tabsel="#3A3D42", alt="#26282B", head="#34373C", grid="#44474C",
                   disbg="#2A2B2E", distxt="#777777", accent="#FF7B7B", pbar="#3A3D42",
                   scheme="dark"),
}

CSS_FIXE = """
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background: var(--bg) !important; color: var(--txt); font-size: 10pt;
    color-scheme: var(--scheme); }
/* Police Tahoma */
.stApp, .stApp *:not([data-testid="stIconMaterial"]):not(svg):not(path) {
    font-family: Tahoma, Verdana, 'DejaVu Sans', sans-serif; }
[data-testid="stIconMaterial"] {
    font-family: "Material Symbols Rounded", "Material Symbols Outlined" !important; }
header[data-testid="stHeader"], [data-testid="stSidebar"],
[data-testid="collapsedControl"], footer { display: none !important; }
.block-container { padding: 0.5rem 1rem 1rem 1rem; max-width: 100%; }
[data-testid="stVerticalBlock"] { gap: 0.45rem; }

/* Couleur de texte explicite (ne dépend plus du thème de Streamlit / du système) */
.stApp p, .stApp label, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp span:not([data-testid="stIconMaterial"]), .stApp small,
.stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stCaptionContainer"],
[data-baseweb="popover"], [data-baseweb="menu"], div[role="dialog"], div[role="dialog"] * {
    color: var(--txt); }
.stApp [data-testid="stIconMaterial"], .stApp svg { color: var(--txt); fill: var(--txt); }

/* QGroupBox */
[class*="st-key-gb_"] { border: 1px solid var(--border) !important; border-radius: 4px !important;
                        background: transparent !important; padding: 0.4rem 0.7rem; }
.gb-title, .stApp .gb-title { color: var(--accent) !important; font-weight: bold;
                              margin: 0 0 4px 0; }
.gb-html { border: 1px solid var(--border); border-radius: 4px; padding: 6px 12px 8px 12px; }

/* QLineEdit / QComboBox */
.stApp input, .stApp textarea {
    background: var(--panel) !important; color: var(--txt) !important;
    -webkit-text-fill-color: var(--txt) !important; caret-color: var(--txt); }
.stApp input:disabled {
    background: var(--disbg) !important; color: var(--distxt) !important;
    -webkit-text-fill-color: var(--distxt) !important; }
/* Tous les niveaux de conteneur du champ (sinon une bande sombre du thème Streamlit reste
   visible au-dessus et en dessous du texte) */
[data-testid="stTextInputRootElement"], [data-testid="stTextInputRootElement"] *,
[data-testid="stNumberInputContainer"], [data-testid="stNumberInputContainer"] *,
[data-baseweb="input"], [data-baseweb="input"] *,
[data-baseweb="base-input"], [data-baseweb="base-input"] * {
    background: var(--panel) !important; background-color: var(--panel) !important;
    box-shadow: none !important; }
[data-testid="stTextInputRootElement"], [data-baseweb="input"] {
    border: 1px solid var(--inb) !important; border-radius: 0 !important; }
[data-testid="stTextInputRootElement"] [data-baseweb="input"],
[data-baseweb="base-input"], [data-baseweb="base-input"] input { border: none !important; }
[data-testid="stTextInputRootElement"]:has(input:disabled),
[data-testid="stTextInputRootElement"]:has(input:disabled) *,
[data-baseweb="input"]:has(input:disabled), [data-baseweb="input"]:has(input:disabled) * {
    background: var(--disbg) !important; background-color: var(--disbg) !important; }
.stApp input { padding: 2px 6px; }
/* Listes déroulantes : toute la boîte, y compris le bouton de la flèche */
[data-baseweb="select"], [data-baseweb="select"] *,
[data-testid="stSelectbox"], [data-testid="stSelectbox"] *:not(svg):not(path),
[data-testid="stSelectbox"] [data-baseweb="select"] *::before,
[data-testid="stSelectbox"] [data-baseweb="select"] *::after {
    background: var(--panel) !important; background-color: var(--panel) !important;
    background-image: none !important; box-shadow: none !important; }
[data-testid="stSelectbox"] label, [data-testid="stSelectbox"] [data-testid="stWidgetLabel"],
[data-testid="stSelectbox"] [data-testid="stWidgetLabel"] * { background: transparent !important;
    background-color: transparent !important; }
[data-testid="stSelectbox"] svg, [data-baseweb="select"] svg {
    fill: var(--txt) !important; color: var(--txt) !important;
    background: transparent !important; }
[data-baseweb="select"] > div {
    border: 1px solid var(--inb) !important; border-radius: 0 !important; }
[data-baseweb="select"]:has(input:disabled), [data-baseweb="select"]:has(input:disabled) * {
    background: var(--disbg) !important; background-color: var(--disbg) !important; }
[data-baseweb="select"] *, [data-baseweb="select"] input { color: var(--txt) !important;
    -webkit-text-fill-color: var(--txt) !important; }
[data-baseweb="select"] svg { fill: var(--txt) !important; }
[data-baseweb="select"][aria-disabled="true"] > div,
[data-baseweb="select"]:has(input:disabled) > div { background: var(--disbg) !important; }
[data-baseweb="select"]:has(input:disabled) * { color: var(--distxt) !important;
    -webkit-text-fill-color: var(--distxt) !important; }
[data-baseweb="popover"] > div, [data-baseweb="menu"], ul[role="listbox"] {
    background: var(--panel) !important; }
li[role="option"] { background: var(--panel) !important; color: var(--txt) !important; }
li[role="option"]:hover, li[aria-selected="true"] { background: var(--btnh) !important; }
[data-testid="stPopoverBody"], div[role="dialog"] { background: var(--bg) !important; }
[data-testid="stFileUploaderDropzone"] { background: var(--panel) !important; }
[class*="st-key-f_"] input { text-align: right; }
.lab { padding-top: 6px; }

/* Cases à cocher et boutons radio */
/* Le carré / le rond est l'enfant direct du libellé qui ne contient ni texte (p) ni champ
   (input) : on le repère ainsi, sans dépendre de sa position ni de sa balise. */
[data-baseweb="checkbox"] > :is(span, div):not(:has(p)):not(:has(input)):not([data-testid]) {
    background: var(--panel) !important; background-color: var(--panel) !important;
    background-image: none !important; border: 2px solid #800000 !important;
    border-radius: 3px !important; }
[data-baseweb="checkbox"]:has(input:checked)
    > :is(span, div):not(:has(p)):not(:has(input)):not([data-testid]) {
    background: #800000 !important; background-color: #800000 !important; }
[data-baseweb="radio"] > :is(span, div):not(:has(p)):not(:has(input)):not([data-testid]) {
    background: var(--panel) !important; background-color: var(--panel) !important;
    background-image: none !important; border: 2px solid #800000 !important;
    border-radius: 50% !important; }
[data-baseweb="radio"]:has(input:checked)
    > :is(span, div):not(:has(p)):not(:has(input)):not([data-testid]) {
    background: #800000 !important; background-color: #800000 !important; }
[data-baseweb="radio"]:has(input:checked)
    > :is(span, div):not(:has(p)):not(:has(input)):not([data-testid]) * {
    background: #FFFFFF !important; background-color: #FFFFFF !important; border: none !important; }

/* Streamlit récent (react-aria) : le carré / le rond est un <div> vide, enfant direct du
   <label>, placé avant le libellé. La coche et le point sont dessinés ici en CSS. */
[data-testid="stCheckbox"] label > div:not([data-testid]):not(:has(p)):not(:has(input)),
[data-testid="stRadio"] label > div:not([data-testid]):not(:has(p)):not(:has(input)) {
    background: var(--panel) !important; background-color: var(--panel) !important;
    background-image: none !important; border: 2px solid #800000 !important;
    box-sizing: border-box !important; position: relative !important;
    width: 16px !important; height: 16px !important; min-width: 16px !important;
    flex-shrink: 0; box-shadow: none !important; }
[data-testid="stCheckbox"] label > div:not([data-testid]):not(:has(p)):not(:has(input)) {
    border-radius: 3px !important; }
[data-testid="stRadio"] label > div:not([data-testid]):not(:has(p)):not(:has(input)) {
    border-radius: 50% !important; }
[data-testid="stCheckbox"] label > div:not([data-testid]):not(:has(p)):not(:has(input)) > *,
[data-testid="stRadio"] label > div:not([data-testid]):not(:has(p)):not(:has(input)) > * {
    display: none !important; }
[data-testid="stCheckbox"] label:has(input:checked)
    > div:not([data-testid]):not(:has(p)):not(:has(input)),
[data-testid="stRadio"] label:has(input:checked)
    > div:not([data-testid]):not(:has(p)):not(:has(input)) {
    background: #800000 !important; background-color: #800000 !important; }
[data-testid="stCheckbox"] label:has(input:checked)
    > div:not([data-testid]):not(:has(p)):not(:has(input))::after {
    content: ""; position: absolute; left: 4px; top: 0px; width: 4px; height: 9px;
    border: solid #FFFFFF; border-width: 0 2px 2px 0; transform: rotate(45deg); }
[data-testid="stRadio"] label:has(input:checked)
    > div:not([data-testid]):not(:has(p)):not(:has(input))::after {
    content: ""; position: absolute; inset: 3px; border-radius: 50%; background: #FFFFFF; }

/* Variante sans dépendre du parent : le rond (radio) est la <div> juste avant le texte
   (stMarkdownContainer), le carré (case) celle juste avant stWidgetLabel. */
[data-testid="stRadio"] div:has(+ [data-testid="stMarkdownContainer"]),
[data-testid="stCheckbox"] div:has(+ [data-testid="stWidgetLabel"]) {
    background: var(--panel) !important; background-color: var(--panel) !important;
    background-image: none !important; border: 2px solid #800000 !important;
    box-sizing: border-box !important; position: relative !important;
    width: 16px !important; height: 16px !important; min-width: 16px !important;
    flex-shrink: 0; box-shadow: none !important; }
[data-testid="stRadio"] div:has(+ [data-testid="stMarkdownContainer"]) {
    border-radius: 50% !important; }
[data-testid="stCheckbox"] div:has(+ [data-testid="stWidgetLabel"]) {
    border-radius: 3px !important; }
[data-testid="stRadio"] div:has(+ [data-testid="stMarkdownContainer"]) > *,
[data-testid="stCheckbox"] div:has(+ [data-testid="stWidgetLabel"]) > * {
    display: none !important; }
[data-testid="stRadio"] *:has(input:checked) > div:has(+ [data-testid="stMarkdownContainer"]),
[data-testid="stRadio"] span:has(input:checked) ~ div:has(+ [data-testid="stMarkdownContainer"]),
[data-testid="stRadio"] input:checked ~ div:has(+ [data-testid="stMarkdownContainer"]),
[data-testid="stRadio"] [aria-checked="true"] div:has(+ [data-testid="stMarkdownContainer"]),
[data-testid="stRadio"] [aria-checked="true"] ~ div:has(+ [data-testid="stMarkdownContainer"]),
[data-testid="stRadio"] [data-checked="true"] div:has(+ [data-testid="stMarkdownContainer"]),
[data-testid="stRadio"] [data-selected="true"] div:has(+ [data-testid="stMarkdownContainer"]),
[data-testid="stCheckbox"] *:has(input:checked) > div:has(+ [data-testid="stWidgetLabel"]),
[data-testid="stCheckbox"] span:has(input:checked) ~ div:has(+ [data-testid="stWidgetLabel"]),
[data-testid="stCheckbox"] input:checked ~ div:has(+ [data-testid="stWidgetLabel"]),
[data-testid="stCheckbox"] [aria-checked="true"] div:has(+ [data-testid="stWidgetLabel"]),
[data-testid="stCheckbox"] [aria-checked="true"] ~ div:has(+ [data-testid="stWidgetLabel"]),
[data-testid="stCheckbox"] [data-checked="true"] div:has(+ [data-testid="stWidgetLabel"]),
[data-testid="stCheckbox"] [data-selected="true"] div:has(+ [data-testid="stWidgetLabel"]) {
    background: #800000 !important; background-color: #800000 !important; }
[data-testid="stRadio"] *:has(input:checked)
    > div:has(+ [data-testid="stMarkdownContainer"])::after,
[data-testid="stRadio"] span:has(input:checked) ~ div:has(+ [data-testid="stMarkdownContainer"])::after,
[data-testid="stRadio"] [aria-checked="true"] div:has(+ [data-testid="stMarkdownContainer"])::after,
[data-testid="stRadio"] [aria-checked="true"] ~ div:has(+ [data-testid="stMarkdownContainer"])::after {
    content: ""; position: absolute; inset: 3px; border-radius: 50%; background: #FFFFFF; }
[data-testid="stCheckbox"] *:has(input:checked)
    > div:has(+ [data-testid="stWidgetLabel"])::after,
[data-testid="stCheckbox"] span:has(input:checked) ~ div:has(+ [data-testid="stWidgetLabel"])::after,
[data-testid="stCheckbox"] [aria-checked="true"] div:has(+ [data-testid="stWidgetLabel"])::after,
[data-testid="stCheckbox"] [aria-checked="true"] ~ div:has(+ [data-testid="stWidgetLabel"])::after {
    content: ""; position: absolute; left: 4px; top: 0px; width: 4px; height: 9px;
    border: solid #FFFFFF; border-width: 0 2px 2px 0; transform: rotate(45deg); }

/* QPushButton */
.stApp button { color: var(--txt); }
.stButton button, .stDownloadButton button, [data-testid="stPopover"] button {
    font-weight: bold; background: var(--btn) !important; color: var(--txt);
    border: 1px solid var(--inb) !important; border-radius: 3px; padding: 4px 12px; }
.stButton button:hover, .stDownloadButton button:hover, [data-testid="stPopover"] button:hover {
    background: var(--btnh) !important; border-color: #800000 !important; }
.stButton button:disabled { opacity: 0.55; }
.st-key-btn_lancer button, .st-key-btn_defaut button { font-size: 13pt; padding: 6px 8px; }
.st-key-btn_stop button { background: #800000 !important; border-color: #800000 !important; }
.st-key-btn_stop button p { color: #FFFFFF !important; }
.st-key-btn_stop button:disabled { background: #C9C9C9 !important; border-color: #C9C9C9 !important;
                                   opacity: 1; }
.st-key-btn_stop button:disabled p { color: #888888 !important; }

/* QLabel#rouge / #clair / #titre */
.stApp .rouge, .stApp .clair { color: #FFFFFF !important; font-weight: bold; padding: 3px 8px;
                               text-align: center; display: inline-block; min-width: 90px; }
.rouge { background: #800000; }
.clair { background: #A2142F; min-width: 110px; }
.stApp .titre { color: var(--accent) !important; font-weight: bold; }
table.res { width: 100%; border-collapse: collapse; }
table.res td { padding: 3px 2px; }
table.res td.v { text-align: right; width: 110px; }
.info-ligne { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; }

/* QProgressBar */
.pbar { border: 1px solid var(--border); background: var(--pbar); height: 20px;
        position: relative; }
.pbar > div { background: #A2142F; height: 100%; }
.stApp .pbar > span { position: absolute; left: 0; right: 0; top: 0; line-height: 20px;
                      text-align: center; }

/* QTabWidget */
[data-baseweb="tab-list"] { gap: 2px; border-bottom: 1px solid var(--border); background: transparent; }
/* Onglet inactif : fond plus sombre que la page, bordure, coins arrondis en haut.
   Onglet actif : fond clair (thème clair) / gris moyen (thème sombre), liseré de couleur
   en haut, texte de la couleur d'accent. Survol : fond de bouton. */
button[data-baseweb="tab"] { background: var(--tab) !important; padding: 8px 18px; height: auto;
    border: 1px solid var(--border) !important; border-bottom: none !important;
    border-radius: 6px 6px 0 0 !important; margin-right: 2px; opacity: 1; }
button[data-baseweb="tab"] p { font-weight: bold; color: var(--txt); }
button[data-baseweb="tab"]:hover { background: var(--btnh) !important; }
button[data-baseweb="tab"][aria-selected="true"] { background: var(--tabsel) !important;
    border-top: 3px solid var(--accent) !important; }
button[data-baseweb="tab"][aria-selected="true"] p { color: var(--accent); }
[data-baseweb="tab-highlight"] { background: var(--accent) !important; height: 3px !important; }
[data-baseweb="tab-border"] { background: var(--border) !important; }

/* QTableWidget (tableaux HTML, themables) */
.qt-wrap { border: 1px solid var(--border); background: var(--panel); overflow: auto; }
table.qt { width: 100%; border-collapse: collapse; }
table.qt th { position: sticky; top: 0; background: var(--head); font-weight: bold;
              padding: 3px 8px; border: 1px solid var(--grid); text-align: center;
              white-space: normal; color: var(--txt); }
table.qt td { padding: 3px 8px; border: 1px solid var(--grid); text-align: center;
              white-space: normal; color: var(--txt); background: var(--panel); }
table.qt tr:nth-child(even) td { background: var(--alt); }
table.qt tr.sel td { background: #800000 !important; color: #FFFFFF !important; }

/* Couches affichées hors de la page (listes déroulantes, menus, boîtes de dialogue) :
   elles gardent le fond du thème Streamlit (sombre si le système est en mode sombre). */
:root { color-scheme: var(--scheme); }

/* Liste déroulante d'une selectbox (fournisseur, type de production, graphique) */
[data-baseweb="popover"]:has([role="listbox"]),
[data-baseweb="popover"]:has([role="listbox"]) *,
[role="listbox"], [role="listbox"] *,
[data-testid="stSelectboxVirtualDropdown"], [data-testid="stSelectboxVirtualDropdown"] * {
    background: var(--panel) !important; background-color: var(--panel) !important;
    color: var(--txt) !important; -webkit-text-fill-color: var(--txt) !important; }
[data-baseweb="popover"]:has([role="listbox"]) {
    border: 1px solid var(--inb) !important; box-shadow: none !important; }
[role="option"]:hover, [role="option"]:hover *,
[role="option"][aria-selected="true"], [role="option"][aria-selected="true"] *,
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li:hover * {
    background: var(--btnh) !important; background-color: var(--btnh) !important; }

/* Menus Fichier / Aide / Affichage (st.popover) */
[data-baseweb="popover"]:has([data-testid="stPopoverBody"]),
[data-baseweb="popover"]:has([data-testid="stPopoverBody"]) > div,
[data-testid="stPopoverBody"] {
    background: var(--bg) !important; background-color: var(--bg) !important;
    border-color: var(--border) !important; }

/* Boîtes de dialogue (st.dialog) */
[data-testid="stDialog"] [role="dialog"],
[data-testid="stDialog"] [aria-modal="true"], [aria-modal="true"],
[aria-modal="true"] > div, [aria-modal="true"] > div > div,
[data-testid="stDialog"] > div > div, div[role="dialog"], div[role="dialog"] > div {
    background: var(--bg) !important; background-color: var(--bg) !important;
    color: var(--txt) !important; }
[data-testid="stDialog"] h1, [data-testid="stDialog"] h2, [data-testid="stDialog"] h3,
[data-testid="stDialog"] p, [data-testid="stDialog"] label, [data-testid="stDialog"] span:not([data-testid="stIconMaterial"]) {
    color: var(--txt) !important; }
[data-testid="stDialog"] svg, [aria-modal="true"] svg { fill: var(--txt) !important; }

/* Sélecteur de fichier (import d'une CE) : bouton « Upload » et fichier choisi */
[data-testid="stFileUploaderDropzone"] button,
[data-testid="stFileUploaderDropzone"] [data-testid="stBaseButton-secondary"],
[data-testid="stFileUploader"] button {
    background: var(--btn) !important; background-color: var(--btn) !important;
    color: var(--txt) !important; border: 1px solid var(--inb) !important;
    border-radius: 3px !important; font-weight: bold; }
[data-testid="stFileUploaderDropzone"] button *,
[data-testid="stFileUploader"] button * {
    background: transparent !important; background-color: transparent !important;
    color: var(--txt) !important; -webkit-text-fill-color: var(--txt) !important; }
[data-testid="stFileUploaderDropzone"] button:hover,
[data-testid="stFileUploader"] button:hover {
    background: var(--btnh) !important; background-color: var(--btnh) !important;
    border-color: #800000 !important; }
[data-testid="stFileUploaderDropzone"] svg, [data-testid="stFileUploader"] svg {
    fill: var(--txt) !important; color: var(--txt) !important; }
[data-testid="stFileUploaderFile"], [data-testid="stFileUploaderFile"] * {
    background: var(--panel) !important; background-color: var(--panel) !important;
    color: var(--txt) !important; }
[data-testid="stElementToolbar"] {
    top: auto !important;
    bottom: 0 !important;
    right: 0 !important;
    left: auto !important;
    margin-bottom: 4px !important;
}

[data-testid="stElementToolbarButton"] {
    background: var(--panel) !important;
    background-color: var(--panel) !important;
    border: 1px solid var(--border) !important;
    border-radius: 4px !important;
    padding: 2px !important;
}

/* Couleur du SVG : fill + color, sur tous les niveaux du bouton */
[data-testid="stElementToolbar"] svg,
[data-testid="stElementToolbar"] svg path,
[data-testid="stElementToolbarButton"] svg,
[data-testid="stElementToolbarButton"] svg path,
[data-testid="stElementToolbarButtonIcon"],
[data-testid="stElementToolbarButtonIcon"] path {
    color: var(--txt) !important;
    fill: var(--txt) !important;
}

/* Le path vide (fill="none") doit rester invisible, mais on garde fill="none" */
[data-testid="stElementToolbarButtonIcon"] path[fill="none"] {
    fill: none !important;
}
"""


# Streamlit fixe lui-même la taille de chaque élément : une valeur posée sur .stApp n'est
# jamais héritée. On l'impose donc élément par élément (valeurs réglées en haut du fichier).
# Les règles :where() (texte général) ont une spécificité nulle ; les autres, plus précises,
# passent devant (tout est en !important pour battre les styles de Streamlit).
_CIBLES = ".stApp, [data-testid=\"stDialog\"], [data-baseweb=\"popover\"]"
_PAS_ICONE = ":not([data-testid=\"stIconMaterial\"]):not(svg):not(path)"
CSS_TAILLE = """
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { font-size: __TEXTE__ !important; }
:where(__CIBLES__) :where(
    p, label, li, a, span:not([data-testid="stIconMaterial"]), .lab, .pbar > span) {
    font-size: __TEXTE__ !important; }
:is(__CIBLES__) :is(input, textarea),
:is(.stApp, [data-testid="stDialog"]) [data-baseweb="select"] *__PAS_ICONE__ {
    font-size: __CHAMPS__ !important; }
[role="option"], [role="option"] *, [data-baseweb="popover"] li, [data-baseweb="popover"] li * {
    font-size: __LISTES__ !important; }
:is(__CIBLES__) button, :is(__CIBLES__) button p,
:is(__CIBLES__) button span__PAS_ICONE__ {
    font-size: __BOUTONS__ !important; }
.stApp .st-key-btn_lancer button, .stApp .st-key-btn_defaut button,
.stApp .st-key-btn_lancer button p, .stApp .st-key-btn_defaut button p {
    font-size: __GROS__ !important; }
.stApp table.qt td, .stApp table.qt th, .stApp .entete-tab { font-size: __TABLEAUX__ !important; }
.stApp .gb-title, .stApp .titre { font-size: __TITRES__ !important; }
.stApp .rouge, .stApp .clair { font-size: __VALEURS__ !important; }
.stApp button[data-baseweb="tab"], .stApp button[data-baseweb="tab"] p,
.stApp button[data-baseweb="tab"] span__PAS_ICONE__ { font-size: __ONGLETS__ !important; }
"""


def css_taille() -> str:
    reglages = {"TEXTE": TAILLE_TEXTE, "CHAMPS": TAILLE_CHAMPS, "LISTES": TAILLE_LISTES,
                "BOUTONS": TAILLE_BOUTONS, "GROS": TAILLE_GROS_BOUTONS,
                "TABLEAUX": TAILLE_TABLEAUX, "TITRES": TAILLE_TITRES_CADRES,
                "VALEURS": TAILLE_VALEURS, "ONGLETS": TAILLE_ONGLETS}
    css = CSS_TAILLE.replace("__CIBLES__", _CIBLES).replace("__PAS_ICONE__", _PAS_ICONE)
    for cle, valeur in reglages.items():
        css = css.replace(f"__{cle}__", f"{valeur}pt")
    return css


def css_theme(nom: str) -> str:
    t = THEMES.get(nom, THEMES["Clair"])
    variables = "".join(f"--{k}:{v};" for k, v in t.items())
    return f"<style>:root{{{variables}}}\n{CSS_FIXE}\n{css_taille()}</style>"


ICONES_BOUTONS = {"b_add": "user", "b_del": "delete", "b_clr": "cancel",
                  "b_imp": "import", "b_exp": "export"}


def css_icones() -> str:
    """Icônes des boutons (assets/*.png), comme QPushButton.setIcon dans l'exe."""
    out = []
    for cle, nom in ICONES_BOUTONS.items():
        p = ASSETS / f"{nom}.png"
        if p.exists():
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            out.append(f'.st-key-{cle} button p::before {{ content: ""; display: inline-block; '
                       f'width: 16px; height: 16px; margin-right: 6px; vertical-align: -3px; '
                       f'background: url(data:image/png;base64,{b64}) center/contain no-repeat; }}')
    return "<style>" + "\n".join(out) + "</style>" if out else ""


# --------------------------------------------------------------------------- #
# Utilitaires
# --------------------------------------------------------------------------- #
def fmt(v, dec=2):
    return f"{v:,.{dec}f}".replace(",", " ")


def lire(txt, minimum=None, entier=False):
    """Équivalent de Champ.get (mêmes messages d'erreur que l'exe)."""
    try:
        v = float(str(txt).replace(",", "."))
    except ValueError:
        raise ValueError(f"Valeur numérique invalide : « {txt} »")
    if minimum is not None and v < minimum:
        raise ValueError(f"La valeur doit être ≥ {minimum} (reçu : {v:g}).")
    return int(round(v)) if entier else v


def notifier(kind, data=None):
    """Programme l'ouverture d'une boîte de dialogue (une seule par exécution)."""
    ss["_dialogue"] = (kind, data)


def prix():
    try:
        pv = float(str(ss.f_prix_vente).replace(",", "."))
        pa = float(str(ss.f_prix_achat).replace(",", "."))
    except ValueError:
        raise ValueError("Les prix doivent être des nombres.")
    if pv < 0 or pa < 0:
        raise ValueError("Les prix ne peuvent pas être négatifs.")
    if pa > pv:
        raise ValueError("Le prix d'achat de la CE au producteur doit être plus petit "
                         "que le prix de vente au consommateur.")
    return pv, pa


def tarif_vecteur() -> np.ndarray:
    return d.Tarifs(ss.tarif_table, ss.tarif_date).pour(ss.fournisseur)


def xlsx_bytes(df: pd.DataFrame):
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    return buf.getvalue()


def boutons_export(df: pd.DataFrame, nom: str, cle: str):
    c1, c2 = st.columns(2)
    c1.download_button("Excel (.xlsx)", _xlsx_ou_vide(df), file_name=f"{nom}.xlsx", key=f"{cle}_x",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       width="stretch")
    c2.download_button("CSV (.csv)", df.to_csv(index=False).encode("utf-8"),
                       file_name=f"{nom}.csv", mime="text/csv", key=f"{cle}_c", width="stretch")


def _xlsx_ou_vide(df):
    try:
        return xlsx_bytes(df)
    except ImportError:
        return b""


def table_vide(colonnes):
    return pd.DataFrame(columns=list(colonnes))


# --------------------------------------------------------------------------- #
# État
# --------------------------------------------------------------------------- #
class Job:
    """Simulation en cours dans un thread (équivalent d'OptimWorker)."""
    def __init__(self):
        self.progress = 0.0
        self.stop = threading.Event()
        self.res = None
        self.err = None
        self.cancelled = False
        self.done = False


class _Annule(Exception):
    pass


@st.cache_resource
def _verrou_simulations() -> threading.BoundedSemaphore:
    """Partagé entre toutes les sessions : limite les optimisations simultanées."""
    return threading.BoundedSemaphore(NB_SIMUL_PARALLELES)


def init_etat():
    for k, v in DEFAUTS.items():
        ss.setdefault(k, v)
    for _, dv, k in CHAMPS_MEMBRE:
        ss.setdefault(f"f_m_{k}", dv)
    ss.setdefault("n_nom", "")
    ss.setdefault("theme", "Clair")
    if "tarif_table" not in ss:
        t_ = d.charger_tarifs()
        ss.tarif_table = t_.table.copy()
        ss.tarif_date = t_.date
    if "ce" not in ss:
        ss.ce = d.ce_vide().astype({"Nom": object})
        ss.ce_ver = 0
    ss.setdefault("res", None)
    ss.setdefault("job", None)
    ss.setdefault("progress", 0.0)
    ss.setdefault("statut", "")
    ss.setdefault("cb_graph", d.GRAPHIQUES[1])


def en_cours() -> bool:
    return ss.job is not None


def defaut():
    """Configuration par défaut (menu Fichier et bouton)."""
    if ss.job is not None:
        return
    for k, v in DEFAUTS.items():
        ss[k] = v
    ss.res = None
    ss.cb_graph = d.GRAPHIQUES[1]
    ss.progress = 0.0
    ss.statut = ""


# --------------------------------------------------------------------------- #
# Lancement / arrêt (thread + sondage de l'avancement)
# --------------------------------------------------------------------------- #
def _worker(job: Job, membres, tarif, kwargs, verrou):
    def prog(x):
        if job.stop.is_set():
            raise _Annule()
        job.progress = float(x)

    try:
        job.res = d.optimiser(membres, tarif, progression=prog, **kwargs)
    except _Annule:
        job.cancelled = True
    except Exception as e:  # noqa: BLE001
        job.err = str(e)
    finally:
        job.done = True
        verrou.release()


def preparer_lancement():
    """Validation des paramètres puis demande de confirmation."""
    try:
        pv, pa = prix()
        conso = lire(ss.f_conso, 1)
        nbmax = lire(ss.f_nbmax, 1, entier=True)
        if nbmax > NB_CONSO_MAX:
            raise ValueError(f"Le nombre maximum de consommateurs est limité à {NB_CONSO_MAX}.")
        if ss.mode == "rapide":
            puiss = lire(ss.f_puiss, 0.1)
            typ = ss.type_prod
            membres = d.Membres.simulation_rapide(puiss, typ, lire(ss.f_conso_prod, 0))
            nbprod = lire(ss.f_nbprod, 1, entier=True)
            prod_annuel = puiss / nbprod * d.RENDEMENT[typ]
        else:
            ce = ss.ce
            d.verifier_producteur(ce)
            if len(ce) > 200:
                raise ValueError("La CE personnalisée est limitée à 200 membres sur ce serveur.")
            membres, nbprod, prod_annuel = d.Membres.depuis_table(ce.copy()), 1, None
    except ValueError as e:
        notifier("erreur", str(e))
        return
    kwargs = dict(conso_consommateur=conso, nb_conso_max=nbmax, prix_vente=pv, prix_achat=pa,
                  partage_batiment=bool(ss.partage), nb_prod=nbprod, prod_annuel=prod_annuel)
    ss["_pending"] = (membres, tarif_vecteur(), kwargs)
    notifier("confirm", ("Voulez-vous lancer l'optimisation ?", "lancer"))


def demarrer():
    if ss.job is not None:
        return
    pend = ss.pop("_pending", None)
    if not pend:
        return
    verrou = _verrou_simulations()
    if not verrou.acquire(blocking=False):
        notifier("info", "Le serveur est occupé par d'autres simulations. Réessayez dans un instant.")
        return
    job = Job()
    ss.job = job
    ss.progress = 0.0
    ss.statut = "Simulation en cours…"
    membres, tarif, kwargs = pend
    threading.Thread(target=_worker, args=(job, membres, tarif, kwargs, verrou),
                     daemon=True).start()


def arreter():
    job = ss.job
    if job is not None:
        job.stop.set()


def collecter_job():
    """Récupère le résultat d'une simulation terminée (au début d'une exécution complète)."""
    job = ss.job
    if job is None or not job.done:
        return
    ss.job = None
    if job.cancelled:
        ss.statut = "Simulation arrêtée par l'utilisateur."
        ss.progress = 0.0
    elif job.err:
        ss.statut = "Erreur pendant la simulation."
        ss.progress = 0.0
        notifier("erreur", job.err)
    else:
        ss.res = job.res
        ss.progress = 1.0
        ss.statut = "Simulation terminée."
        ss.cb_graph = d.GRAPHIQUES[1]


def barre_html(frac: float) -> str:
    pct = max(0, min(100, int(round(frac * 100))))
    return f'<div class="pbar"><div style="width:{pct}%"></div><span>{pct}%</span></div>'


def _action_impl():
    job = ss.job
    if job is not None and job.done:
        st.rerun()                      # exécution complète : collecter_job() prend le relais
    actif = job is not None
    arret = actif and job.stop.is_set()
    st.button("Arrêter la simulation", key="btn_stop", on_click=arreter,
              disabled=(not actif) or arret, width="stretch")        
    st.markdown(barre_html(job.progress if actif else ss.progress), unsafe_allow_html=True)
    statut = "Arrêt en cours (fin de l'étape courante)…" if arret else ss.statut
    st.markdown('<div style="height: 10px;"></div>', unsafe_allow_html=True) 
    st.markdown(f'<div style="min-height:1.4em">{html.escape(statut)}</div>',
                unsafe_allow_html=True)


def zone_action():
    frag = st.fragment(run_every=0.5 if en_cours() else None)(_action_impl)
    frag()


# --------------------------------------------------------------------------- #
# Boîtes de dialogue (QMessageBox / QFileDialog / QInputDialog)
# --------------------------------------------------------------------------- #
@st.dialog("Erreur")
def dialogue_erreur(msg):
    st.write(msg)
    if st.button("OK", key="dlg_ok_err"):
        st.rerun()


@st.dialog("Information")
def dialogue_info(msg):
    st.write(msg)
    if st.button("OK", key="dlg_ok_info"):
        st.rerun()


@st.dialog("Confirmation")
def dialogue_confirm(texte, action):
    st.write(texte)
    c1, c2 = st.columns(2)
    if c1.button("Oui", key="dlg_oui", width="stretch"):
        ACTIONS[action]()
        st.rerun()
    if c2.button("Non", key="dlg_non", width="stretch"):
        st.rerun()


@st.dialog("Importer une CE")
def dialogue_import():
    f = st.file_uploader("Fichiers CE (*.xlsx *.xls *.csv)", type=["xlsx", "xls", "csv"],
                         key="up_ce")
    if f is not None and st.button("Charger", key="dlg_charger"):
        try:
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / Path(f.name).name
                p.write_bytes(f.getvalue())
                ss.ce = d.importer_ce(p).astype({"Nom": object})
        except Exception as e:  # noqa: BLE001
            notifier("erreur", str(e))
            st.rerun()
            return
        ss.ce_ver += 1
        st.rerun()


@st.dialog("Exporter")
def dialogue_export(nom):
    df = ss.ce if nom == "ce" else (ss.res.table if ss.res is not None else None)
    if df is None or len(df) == 0:
        st.write("Rien à exporter pour le moment.")
        return
    boutons_export(df, "CE_personnalisee" if nom == "ce" else "optimisation_CE", f"exp_{nom}")


@st.dialog("Modifier")
def dialogue_modifier(i):
    colonne = st.selectbox("Colonne", list(d.COLONNES_CE), key="mod_col")
    actuel = ss.ce.iloc[i][colonne]
    v = st.text_input(f"{colonne} :", value=str(actuel), key=f"mod_val_{colonne}_{i}")
    if st.button("OK", key="dlg_ok_mod"):
        if colonne == "Nom":
            ss.ce.at[i, "Nom"] = v
        else:
            try:
                x = float(v.replace(",", "."))
                if x < 0:
                    raise ValueError
            except ValueError:
                notifier("erreur", "Valeur numérique positive attendue.")
                st.rerun()
                return
            ss.ce.at[i, colonne] = x
        ss.ce_ver += 1
        st.rerun()


@st.dialog("À propos de DimCE")
def dialogue_apropos():
    st.write("DimCE est un logiciel de dimensionnement qui permet de connaître le nombre "
             "optimal et maximal de membres consommateurs d'une communauté d'énergie.")
    st.write("Contact : dimce@ikmail.com")


def afficher_dialogue():
    dlg = ss.pop("_dialogue", None)
    if not dlg:
        return
    kind, data = dlg
    if kind == "erreur":
        dialogue_erreur(data)
    elif kind == "info":
        dialogue_info(data)
    elif kind == "confirm":
        dialogue_confirm(*data)
    elif kind == "import":
        dialogue_import()
    elif kind == "export":
        dialogue_export(data)
    elif kind == "modifier":
        dialogue_modifier(data)
    elif kind == "apropos":
        dialogue_apropos()


# --------------------------------------------------------------------------- #
# Barre de menus (Fichier / Aide) et données économiques
# --------------------------------------------------------------------------- #
def barre_menu():
    c1, c2, c3,c4, _ = st.columns([1, 1, 6, 1, 4])
    with c1.popover("Fichier"):
        st.button("Configuration par défaut", key="m_defaut", on_click=defaut,
                  disabled=en_cours(), width="stretch")
        if ss.res is not None:
            st.markdown("**Exporter les données d'optimisation**")
            boutons_export(ss.res.table, "optimisation_CE", "m_opti")
        else:
            st.button("Exporter les données d'optimisation", key="m_opti_vide",
                      on_click=notifier, args=("info", "Rien à exporter pour le moment."),
                      width="stretch")
        an = ss.get("_an")
        if an is not None:
            st.markdown("**Exporter les informations de la CE personnalisée**")
            boutons_export(an.tableau, "gains_CE", "m_ce")
        else:
            st.button("Exporter les informations de la CE personnalisée", key="m_ce_vide",
                      on_click=notifier, args=("info", "Rien à exporter pour le moment."),
                      width="stretch")
    with c4:
        st.markdown('<div class="lab" style="padding-top:8px; text-align:right;">Thème :</div>',unsafe_allow_html=True)
    with _:
        st.radio("Thème", list(THEMES), key="theme",label_visibility="collapsed", horizontal=True)
    with c2.popover("Aide"):
        st.button("À propos de DimCE", key="m_apropos", on_click=notifier,
                  args=("apropos", None), width="stretch")


def zone_haut():
    run = en_cours()
    with st.container(border=True, key="gb_eco"):
        st.markdown('<div class="gb-title">Données économiques</div>', unsafe_allow_html=True)
        c = st.columns([0.85, 1.7, 1.25, 2.3, 0.75, 2.2, 0.75, 2.6])
        c[0].markdown('<div class="lab">Fournisseur :</div>', unsafe_allow_html=True)
        c[1].selectbox("Fournisseur", d.FOURNISSEURS, key="fournisseur",
                       label_visibility="collapsed", disabled=run)
        c[2].markdown(f'<div class="lab">(tarifs {html.escape(str(ss.tarif_date))})</div>',
                      unsafe_allow_html=True)
        c[3].markdown('<div class="lab">Prix vente CE → conso (€/kWh) :</div>',
                      unsafe_allow_html=True)
        c[4].text_input("Prix vente", key="f_prix_vente", label_visibility="collapsed",
                        disabled=run)
        c[5].markdown('<div class="lab">Prix achat CE ← prod (€/kWh) :</div>',
                      unsafe_allow_html=True)
        c[6].text_input("Prix achat", key="f_prix_achat", label_visibility="collapsed",
                        disabled=run)
        c[7].checkbox("Partage dans un même bâtiment", key="partage", disabled=run)


# --------------------------------------------------------------------------- #
# Onglet Simulation CE
# --------------------------------------------------------------------------- #
def champ(label, cle, disabled=False):
    """Étiquette + champ numérique (QFormLayout + Champ)."""
    a, b = st.columns([3, 1.15])
    a.markdown(f'<div class="lab">{html.escape(label)}</div>', unsafe_allow_html=True)
    b.text_input(label, key=cle, label_visibility="collapsed", disabled=disabled)


def boite_titre(titre):
    st.markdown(f'<div class="gb-title">{html.escape(titre)}</div>', unsafe_allow_html=True)


def figure_vide():
    fig = Figure(figsize=(9.5, 4.2))
    fig.add_subplot(111)
    return fig


def figure_opti(res, num):
    fig = Figure(figsize=(9.5, 4.2))
    ax = fig.add_subplot(111)
    d.tracer_optimisation(res, num, ax=ax)
    if num < 3:
        fig.tight_layout()
    else:
        fig.subplots_adjust(left=0.1, right=0.6)
    return fig


def html_resultats(res):
    lignes = [("Au maximum d'énergie vendue", None),
              ("Nombre de consommateurs", "nb_max"),
              ("Énergie produite vendue à la CE", "part_max"),
              ("Gain par consommateur (€/an)", "gc_max"),
              ("Gain par producteur (€/an)", "gp_max"),
              ("À l'optimum", None),
              ("Nombre de consommateurs", "nb_opti"),
              ("Gain par consommateur (€/an)", "gc_opti"),
              ("Gain par producteur (€/an)", "gp_opti")]
    v = {k: "?" for _, k in lignes if k}
    if res is not None:
        s, o = res.ligne_surplus_max, res.ligne_opti
        v.update(nb_max=str(res.nb_conso_surplus_max), part_max=f"{s['Surplus Vendu CE']:.2%}",
                 gc_max=f"{s['Gain conso.']:.2f}", gp_max=f"{s['Gain prod.']:.2f}",
                 nb_opti=str(res.nb_conso_opti), gc_opti=f"{o['Gain conso.']:.2f}",
                 gp_opti=f"{o['Gain prod.']:.2f}")
    rows = []
    for txt, cle in lignes:
        if cle is None:
            rows.append(f'<tr><td colspan="2" class="titre">{html.escape(txt)}</td></tr>')
        else:
            rows.append(f'<tr><td>{html.escape(txt)}</td>'
                        f'<td class="v"><span class="rouge">{v[cle]}</span></td></tr>')
    return ('<div class="gb-html"><div class="gb-title">Résultats</div>'
            f'<table class="res">{"".join(rows)}</table></div>')


def onglet_simulation():
    run = en_cours()
    rapide = ss.mode == "rapide"
    gauche, droite = st.columns([1, 2.35])

    with gauche:
        with st.container(border=True, key="gb_type"):
            boite_titre("Type de simulation")
            st.radio("Type de simulation", ["rapide", "perso"], key="mode",
                     format_func=lambda x: "Simulation rapide" if x == "rapide"
                     else "Simulation sur CE personnalisée",
                     label_visibility="collapsed", disabled=run)

        with st.container(border=True, key="gb_prod"):
            boite_titre("Producteur")
            a, b = st.columns([3, 1.15])
            a.markdown('<div class="lab">Type de production</div>', unsafe_allow_html=True)
            b.selectbox("Type de production", TYPES, key="type_prod",
                        label_visibility="collapsed", disabled=run or not rapide)
            champ("Puissance totale installée (kW)", "f_puiss", run or not rapide)
            champ("Nombre de producteurs", "f_nbprod", run or not rapide)
            champ("Conso. annuelle d'un producteur (kWh)", "f_conso_prod", run or not rapide)
            try:
                p = lire(ss.f_puiss, 0.1)
                lire(ss.f_nbprod, 1, entier=True)
                txt = f"{fmt(p * d.RENDEMENT[ss.type_prod], 0)} kWh"
            except ValueError:
                txt = "-"
            st.markdown(f"Production annuelle : {txt}")

        with st.container(border=True, key="gb_cons"):
            boite_titre("Consommateurs")
            champ("Conso. annuelle d'un consommateur (kWh)", "f_conso", run)
            champ("Nombre maximum de consommateurs", "f_nbmax", run)

        if st.button("Lancer l'optimisation", key="btn_lancer", disabled=run, width="stretch"):
            preparer_lancement()
        zone_action()
        st.markdown('<div style="height: 20px;"></div>', unsafe_allow_html=True)
        st.button("Configuration par défaut", key="btn_defaut", on_click=defaut,
                  disabled=run, width="stretch")
        st.markdown(html_resultats(ss.res), unsafe_allow_html=True)

    with droite:
        choix = st.selectbox("Graphique", [d.GRAPHIQUES[i] for i in (1, 2, 3, 4)],
                             key="cb_graph", label_visibility="collapsed",
                             disabled=ss.res is None)
        if ss.res is None:
            st.pyplot(figure_vide())
            cols = list(COLS_OPTI[:4]) + ["Gain producteur" if rapide else "Gain prod. principal"]
            st.markdown(table_html(cols, []), unsafe_allow_html=True)
        else:
            num = {v: k for k, v in d.GRAPHIQUES.items()}[choix]
            st.pyplot(figure_opti(ss.res, num))
            cols = list(COLS_OPTI[:4]) + ["Gain producteur" if rapide else "Gain prod. principal"]
            lignes = [(int(r[0]), f"{r[1]:.2%}", f"{r[2]:.2%}", f"{r[3]:.2f} €/an",
                       f"{r[4]:.2f} €/an") for r in ss.res.table.itertuples(index=False)]
            st.markdown(table_html(cols, lignes), unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Onglet Personnaliser la CE
# --------------------------------------------------------------------------- #
def ajouter():
    try:
        nom = str(ss.n_nom).strip()
        if not nom:
            raise ValueError("Veuillez donner un nom au membre.")
        v = {k: lire(ss[f"f_m_{k}"], 0) for _, _, k in CHAMPS_MEMBRE}
    except ValueError as e:
        notifier("erreur", str(e))
        return
    ss.ce = d.ajouter_membre(ss.ce, nom, v["part"], v["usine"], v["admin"], v["sol"],
                             v["eol"], v["bio"], v["pbat"], v["cbat"])
    ss.n_nom = ""
    for _, dv, k in CHAMPS_MEMBRE:
        ss[f"f_m_{k}"] = dv
    ss.ce_ver += 1


def _lignes_selectionnees():
    """Indices des membres dont la case (à gauche de la ligne) est cochée."""
    return [i for i in range(len(ss.ce)) if ss.get(f"sel_ce_{ss.ce_ver}_{i}")]


def demander_suppr_membre():
    idx = _lignes_selectionnees()
    if not idx:
        notifier("info", "Sélectionnez d'abord un membre (case à cocher à gauche de sa ligne).")
        return
    ss["_a_supprimer"] = idx
    texte = ("Voulez-vous supprimer le membre sélectionné ?" if len(idx) == 1
             else f"Voulez-vous supprimer les {len(idx)} membres sélectionnés ?")
    notifier("confirm", (texte, "suppr_membre"))


def suppr_membre():
    idx = [i for i in (ss.pop("_a_supprimer", None) or []) if 0 <= i < len(ss.ce)]
    if idx:
        ss.ce = ss.ce.drop(ss.ce.index[idx]).reset_index(drop=True)
        ss.ce_ver += 1


def suppr_ce():
    ss.ce = d.ce_vide().astype({"Nom": object})
    ss.ce_ver += 1


ACTIONS = {"lancer": demarrer, "suppr_membre": suppr_membre, "suppr_ce": suppr_ce}


def analyse_courante():
    """Équivalent de maj_perso : retourne (analyse|None, infos, message d'erreur|None)."""
    ce = ss.ce
    n = len(ce)
    conso = float(ce[d.COLONNES_CE[1:4]].sum().sum()) if n else 0.0
    prod = float(ce["PuissanceinstalleeBio"].sum() * d.RENDEMENT["Cogen/Biometh."]
                 + ce["PuissanceinstalleeSol"].sum() * d.RENDEMENT["Solaire"]
                 + ce["PuissanceinstalleeEol"].sum() * d.RENDEMENT["Eolien"]) if n else 0.0
    if n == 0 or prod == 0:
        ss["_an"] = None
        return None, (n, conso, prod, 0.0, 0.0), None
    try:
        pv, pa = prix()
        cle = (ce.to_csv(index=False), pv, pa, bool(ss.partage), ss.fournisseur,
               tuple(tarif_vecteur().tolist()))
        if ss.get("_an_cle") == cle and ss.get("_an") is not None:
            an = ss["_an"]
        else:
            an = d.analyser_ce_perso(ce, tarif_vecteur(), prix_vente=pv, prix_achat=pa,
                                     partage_batiment=bool(ss.partage))
            ss["_an"], ss["_an_cle"] = an, cle
    except Exception as e:  # noqa: BLE001
        ss["_an"] = None
        return None, (n, conso, prod, 0.0, 0.0), str(e)
    return an, (n, conso, prod, an.volume_echange, an.volume_injection), None


def _rgb(c) -> str:
    r, g, b = (int(round(255 * v)) for v in c[:3])
    return f"rgb({r},{g},{b})"


def table_html(colonnes, lignes, selection=None, couleurs=None, hauteur=260, hauteur_min=90):
    """Tableau façon QTableWidget (en-tête en gras, lignes alternées, texte centré)."""
    th = "".join(f"<th>{html.escape(str(c))}</th>" for c in colonnes)
    rows = []
    for i, ligne in enumerate(lignes):
        tds = []
        for j, v in enumerate(ligne):
            style = ""
            if j == 0 and couleurs and couleurs.get(v) is not None:
                style = f' style="background:{_rgb(couleurs[v])};color:#fff;font-weight:bold"'
            tds.append(f"<td{style}>{html.escape(str(v))}</td>")
        cls = ' class="sel"' if selection == i else ""
        rows.append(f"<tr{cls}>{''.join(tds)}</tr>")
    # pas de hauteur maximale : toutes les lignes sont affichées (le paramètre `hauteur`
    # est conservé pour compatibilité mais n'est plus utilisé)
    return (f'<div class="qt-wrap" style="min-height:{hauteur_min}px">'
            f'<table class="qt"><thead><tr>{th}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


ENTETE_TH = ("background:var(--head);border:1px solid var(--grid);font-weight:bold;"
             "padding:3px 4px;text-align:center;")


def maj_cellule(i, j):
    """Modification d'une cellule du tableau des membres (équivalent de _edit_cellule)."""
    if not (0 <= i < len(ss.ce)):
        return
    cle = f"{'n' if j == 0 else 'f'}_ce_{i}_{j}"
    nom_col = d.COLONNES_CE[j]
    v = str(ss[cle])
    if j == 0:
        ss.ce.at[i, "Nom"] = v
        return
    try:
        x = float(v.replace(",", "."))
        if x < 0:
            raise ValueError
    except ValueError:
        # la cellule reprend sa valeur au prochain affichage
        notifier("erreur", "Valeur numérique positive attendue.")
        return
    ss.ce.at[i, nom_col] = x


def onglet_perso():
    haut_g, haut_d = st.columns([1, 2.6])

    with haut_g:
        with st.container(border=True, key="gb_membre"):
            boite_titre("Ajouter un membre")
            a, b = st.columns([3, 1.5])
            a.markdown('<div class="lab">Nom</div>', unsafe_allow_html=True)
            b.text_input("Nom", key="n_nom", label_visibility="collapsed")
            for lab, _, k in CHAMPS_MEMBRE:
                champ(lab, f"f_m_{k}")
            st.button("Ajouter membre", key="b_add", on_click=ajouter, width="stretch")

    with haut_d:
        ce = ss.ce
        entetes = ["Nom"] + [ch[0] for ch in CHAMPS_MEMBRE]
        with st.container(border=True, key="ce_zone"):
            larg = [0.3, 1.7] + [1] * 8
            for c, nom in zip(st.columns(larg), [""] + entetes):
                c.markdown(f'<div class="entete-tab" style="{ENTETE_TH}">'
                           f'{html.escape(nom) or "&nbsp;"}</div>',
                           unsafe_allow_html=True)
            for i in range(len(ce)):
                cols = st.columns(larg)
                cols[0].checkbox(f"Sélectionner le membre {i + 1}",
                                 key=f"sel_ce_{ss.ce_ver}_{i}", label_visibility="collapsed")
                for j, nom_col in enumerate(d.COLONNES_CE):
                    cle = f"{'n' if j == 0 else 'f'}_ce_{i}_{j}"
                    val = ce[nom_col].iloc[i]
                    ss[cle] = str(val) if j == 0 else f"{val:g}"
                    cols[j + 1].text_input(entetes[j], key=cle, label_visibility="collapsed",
                                           on_change=maj_cellule, args=(i, j))
            if len(ce) == 0:
                st.markdown('<div style="height: 20px;"></div>', unsafe_allow_html=True)
                st.caption("Aucun membre : ajoutez-en avec le formulaire de gauche ou "
                           "importez un fichier CE.")
        b = st.columns(4)
        b[0].button("Effacer le membre", key="b_del", on_click=demander_suppr_membre,
                    width="stretch")
        b[1].button("Effacer la CE", key="b_clr", on_click=notifier,
                    args=("confirm", ("Voulez-vous supprimer cette CE ?", "suppr_ce")),
                    width="stretch")
        b[2].button("Importer Fichier CE", key="b_imp", on_click=notifier,
                    args=("import", None), width="stretch")
        b[3].button("Exporter Fichier CE", key="b_exp", on_click=notifier,
                    args=("export", "ce"), width="stretch")
        st.caption("Astuce : cliquez sur une cellule pour la modifier (validez avec Entrée). "
                   "Pour effacer un ou plusieurs membres, cochez la case au début de leur "
                   "ligne puis cliquez sur « Effacer le membre ».")

    an, (n, conso, prod, vol, rest), erreur = analyse_courante()
    infos = [("Nombre de membres : ", str(n)), ("Consommation totale : ", f"{fmt(conso, 0)} kWh"),
             ("Production totale : ", f"{fmt(prod, 0)} kWh"),
             ("Volume total échangé CE : ", f"{fmt(vol, 0)} kWh"),
             ("Volume injecté : ", f"{fmt(rest, 0)} kWh")]
    corps = "".join(f'<span>{html.escape(t)}</span><span class="clair">{html.escape(v)}</span>'
                    for t, v in infos)
    st.markdown('<div class="gb-html"><div class="gb-title">Informations sur la CE</div>'
                f'<div class="info-ligne">{corps}</div></div>', unsafe_allow_html=True)
    if erreur:
        st.error(erreur)
    st.markdown('<div style="height: 20px;"></div>', unsafe_allow_html=True)
    bas_g, bas_d = st.columns(2)
    with bas_g:
        if an is None:
            st.pyplot(figure_vide())
        else:
            fig = Figure(figsize=(7, 4.2))
            ax = fig.add_subplot(111)
            couleurs = d.tracer_ce_mensuelle(an, ax=ax)
            fig.subplots_adjust(left=0.10, right=0.98, top=0.90, bottom=0.12)
            st.pyplot(fig)
    with bas_d:
        if an is None:
            st.markdown(table_html(COLS_GAIN, [], hauteur=420, hauteur_min=130),
                        unsafe_allow_html=True)
        else:
            lignes = []
            for _, r in an.tableau.iterrows():
                lignes.append((
                    r["Nom"], f"{r['Autosuffisance (%)']:.2f}%", f"{r['Autoconsommation (%)']:.2f}%",
                    f"{r['Achat CE (kWh)']:.0f} kWh ({r['Achat CE (%)']:.2f}%) "
                    f"{r['Achat CE (€)']:.0f} €",
                    f"{r['Surplus vendu CE (kWh)']:.0f} kWh ({r['Surplus vendu CE (%)']:.2f}%) "
                    f"{r['Surplus vendu CE (€)']:.0f} €",
                    f"{r['Gain grâce à la CE (€)']:.0f} €"))
            st.markdown(table_html(COLS_GAIN, lignes, couleurs=couleurs, hauteur=420,
                                   hauteur_min=130), unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Onglet Tarifs
# --------------------------------------------------------------------------- #
def maj_tarif(i):
    f = ss.fournisseur
    cle = f"f_tar_{i}"
    try:
        x = float(str(ss[cle]).replace(",", "."))
    except ValueError:
        x = 0.0
    ss.tarif_table.iloc[i, ss.tarif_table.columns.get_loc(f)] = x
    ss[cle] = f"{x:g}"


def onglet_tarifs():
    st.markdown("Tarifs du fournisseur choisi (cliquez sur une valeur pour la modifier, "
                "valable pour cette session).")
    v = tarif_vecteur()
    postes = list(d.LIGNES_TARIF)[:len(v)]
    entete = ("background:var(--head);border:1px solid var(--grid);font-weight:bold;"
              "padding:3px 8px;text-align:center;")            
    with st.container(border=True, key="tarifs_zone"):
        a, b = st.columns([4, 1.2])
        a.markdown(f'<div class="entete-tab" style="{entete}">Poste</div>',
                   unsafe_allow_html=True)
        b.markdown(f'<div class="entete-tab" style="{entete}">Valeur</div>',
                   unsafe_allow_html=True)
        a.markdown('<div style="height: 20px;"></div>', unsafe_allow_html=True)
        b.markdown('<div style="height: 20px;"></div>', unsafe_allow_html=True)
        for i, (nom, x) in enumerate(zip(postes, v)):
            ss[f"f_tar_{i}"] = f"{x:g}"          # toujours synchronisé avec le tableau
            a, b = st.columns([4, 1.2])
            a.markdown(f'<div class="lab">{html.escape(str(nom))}</div>', unsafe_allow_html=True)
            b.text_input(str(nom), key=f"f_tar_{i}", label_visibility="collapsed",
                         on_change=maj_tarif, args=(i,))


# --------------------------------------------------------------------------- #
# Programme principal
# --------------------------------------------------------------------------- #
def main():
    init_etat()
    collecter_job()
    st.markdown(css_theme(ss.theme) + css_icones(), unsafe_allow_html=True)
    barre_menu()
    zone_haut()
    t1, t2, t3 = st.tabs(["Simulation CE", "Personnaliser la CE", "Tarifs"])
    # Ordre d'exécution : tarifs modifiés puis CE personnalisée lus avant la simulation.
    with t3:
        onglet_tarifs()
    with t2:
        onglet_perso()
    with t1:
        onglet_simulation()
    afficher_dialogue()


main()
