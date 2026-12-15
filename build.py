"""Builds the Toujours Présent site v3 (static HTML). Run: python3 build.py
Dedicated pages are written here; secondary pages reuse the text of the former site, kept in legacy/."""

import html
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "public"
OLD = ROOT / "legacy"
SITE = "https://www.toujourspresent.com"
PHONE, PHONE_HREF = "07 83 47 65 70", "+33783476570"
MAIL = "contact@toujourspresent.com"
FORMSPREE = "https://hook.eu1.make.com/l2argoofx87aq6wngde6s58ja92gzhre"  # Make -> Zoho (08/12/2026), ancien : formspree.io/f/xjgdajpe
e = html.escape

NAV = [("/particuliers/", "Particuliers"), ("/residences-secondaires/", "Résidences secondaires"),
       ("/coproprietes/", "Copropriétés"), ("/bureaux/", "Bureaux"), ("/nautique/", "Nautique"), ("/blog/", "Blog")]
MARQUEE = ["Réservation en ligne", "Ménage à domicile", "Canapés et matelas", "Jardinage", "Petit bricolage", "Résidences secondaires", "Copropriétés", "Bureaux", "Bateaux", "Hottes de restaurants", "Nettoyages obligatoires", "Multi-sites", "Rapport photo à chaque passage", "Prix nets, sans TVA",
           "Port des Minimes · La Rochelle", "Audit gratuit", "Un interlocuteur unique"]

BUSINESS = {
    "@context": "https://schema.org", "@type": "LocalBusiness", "@id": f"{SITE}/#entreprise", "name": "Toujours Présent",
    "url": SITE, "telephone": PHONE_HREF, "email": MAIL, "image": f"{SITE}/logo.jpg", "logo": f"{SITE}/logo.jpg",
    "priceRange": "€€", "currenciesAccepted": "EUR",
    "address": {"@type": "PostalAddress", "streetAddress": "Port des Minimes", "addressLocality": "La Rochelle",
                "postalCode": "17000", "addressRegion": "Nouvelle-Aquitaine", "addressCountry": "FR"},
    "areaServed": [{"@type": "City", "name": c} for c in ("La Rochelle", "Aytré", "Lagord", "Périgny", "Puilboreau",
                   "Châtelaillon-Plage", "Dompierre-sur-Mer", "Sainte-Soulle", "Île de Ré", "Rochefort", "Royan", "Niort")],
    "sameAs": ["https://www.instagram.com/toujourspresent.larochelle/", "https://www.facebook.com/1220730244448333",
               "https://www.linkedin.com/company/147040607/"],
    "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Services Toujours Présent", "itemListElement": [
        {"@type": "Offer", "itemOffered": {"@type": "Service", "name": n, "url": f"{SITE}{u}"}} for n, u in (
            ("Ménage, repassage, jardinage, petit bricolage et aide informatique à domicile", "/particuliers/"),
            ("Surveillance et entretien de résidences secondaires, ménage de locations saisonnières", "/residences-secondaires/"),
            ("Nettoyage de canapés, matelas et tapis à domicile", "/canapes-matelas-tapis/"),
            ("Nettoyage de parties communes de copropriétés", "/coproprietes/"),
            ("Nettoyage de bureaux et de cabinets médicaux", "/bureaux/"),
            ("Nettoyage et préparation de bateaux pour professionnels", "/nautique/"),
            ("Intendance de résidences", "/residences/"),
            ("Nettoyage de résidences services seniors", "/blog/nettoyage-residence-seniors-la-rochelle/"),
            ("Remise en état de logements entre deux locataires", "/blog/remise-en-etat-logement-entre-locataires-la-rochelle/"))]},
    "description": "Entreprise multiservices au Port des Minimes, à La Rochelle : ménage, repassage, jardinage, petit bricolage "
                   "et aide informatique à domicile, surveillance de résidences secondaires, nettoyage de copropriétés, "
                   "de bureaux et de bateaux professionnels. "
                   "Photos avant / après après chaque passage, prix nets.",
}


SEO = {
 "/": ("Nettoyage et ménage à La Rochelle | Toujours Présent", "Entreprise de nettoyage à La Rochelle : ménage à domicile, copropriétés, bureaux, bateaux, hottes. Photos après chaque passage, prix nets, devis gratuit."),
 "/particuliers/": ("Femme de ménage à domicile à La Rochelle | Toujours Présent", "Ménage et repassage 28 €/h, passage de 2 h à 56 €, jardinage et petit bricolage à La Rochelle. Le même intervenant chaque semaine, prix nets."),
 "/residences-secondaires/": ("Ménage Airbnb et résidence secondaire à La Rochelle", "Ménage entre deux locations dès 55 €, veille de résidence secondaire dès 49 €/mois, remise des clés. La Rochelle et Île de Ré, photos à chaque passage."),
 "/coproprietes/": ("Nettoyage de copropriétés à La Rochelle | Toujours Présent", "Entretien des parties communes à La Rochelle dès 125 €/mois : même intervenant, fiche de passage et rapport photo au syndic. Audit gratuit."),
 "/bureaux/": ("Nettoyage de bureaux à La Rochelle | Toujours Présent", "Ménage de bureaux à La Rochelle dès 95 €/mois, hors de vos horaires, avec photos après chaque passage. Première prestation offerte."),
 "/nautique/": ("Nettoyage de bateau à La Rochelle | Toujours Présent", "Nettoyage et entretien de bateaux au Port des Minimes : dès 80 €, formules dès 65 €/mois, remise flotte, rapport photo par bateau."),
 "/canapes-matelas-tapis/": ("Nettoyage canapé, matelas et tapis à La Rochelle", "Nettoyage de canapé à domicile dès 75 €, matelas dès 70 €, tapis 55 €, par injection-extraction. La Rochelle et Île de Ré, prix confirmés sur photo."),
 "/hottes-restaurants/": ("Dégraissage de hotte à La Rochelle | Toujours Présent", "Dégraissage de hotte et de conduit pour restaurants à La Rochelle dès 180 €, hors service, avec photos et attestation de nettoyage."),
 "/nettoyages-obligatoires/": ("Nettoyages obligatoires à La Rochelle | Toujours Présent", "Hottes de cuisine, locaux poubelles, réservoirs d'eau : les nettoyages imposés par la réglementation, réalisés à La Rochelle avec attestation."),
 "/multi-sites/": ("Ménage multi-sites, un seul interlocuteur | Toujours Présent", "Réseaux d'agences et franchises : un seul interlocuteur pour le ménage de tous vos sites, entreprises locales sélectionnées, preuve photo."),
 "/devenir-partenaire/": ("Entreprise de nettoyage : devenez partenaire", "Entreprises de nettoyage de Nouvelle-Aquitaine : recevez des clients multi-sites qualifiés, commission de 10 % sur les contrats signés."),
 "/reserver/": ("Réserver un ménage à La Rochelle | Toujours Présent", "Réservez en 2 minutes un ménage, un grand ménage, un nettoyage de canapé ou de matelas à La Rochelle. Rappel sous 24 h, prix nets."),
 "/contact/": ("Devis nettoyage gratuit à La Rochelle | Toujours Présent", "Audit propreté gratuit de 20 minutes à La Rochelle et alentours, devis sous 24 à 48 heures. Particuliers, copropriétés, bureaux, bateaux."),
 "/nettoyage-vitres-la-rochelle/": ("Nettoyage de vitres à La Rochelle | Toujours Présent", "Nettoyage de vitres sans traces à La Rochelle pour particuliers, commerces et bureaux, dès 90 €. Photos avant / après, prix nets."),
 "/nettoyage-fin-de-chantier-la-rochelle/": ("Nettoyage fin de chantier à La Rochelle", "Nettoyage de fin de chantier à La Rochelle dès 250 € : poussière, traces de peinture, vitres, sols. Photos avant / après, devis sous 48 h."),
 "/menage-fin-de-bail-la-rochelle/": ("Ménage de fin de bail à La Rochelle | Toujours Présent", "Ménage de fin de bail à La Rochelle : studio 150 €, T2 210 €, T3 280 €. Logement rendu propre pour l'état des lieux, photos à l'appui."),
}


def page(path: str, title: str, desc: str, body: str, extra_head: str = "") -> None:
    title, desc = SEO.get(path, (title, desc))
    url = SITE + path
    nav = "".join(f'<a href="{h}"{" aria-current=page" if path.startswith(h) else ""}>{e(t)}</a>' for h, t in NAV)
    marquee = "".join(f"<span>{e(m)}</span>" for m in MARQUEE * 2)
    doc = f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/media/hero.jpg">
<meta property="og:locale" content="fr_FR">
<meta property="og:type" content="website">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<meta name="theme-color" content="#0e1c31">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Anton&family=DM+Sans:wght@400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css">
<script type="application/ld+json">{json.dumps(BUSINESS, ensure_ascii=False)}</script>
{extra_head}
</head>
<body>
<header class="top"><div class="wrap">
  <a class="brand" href="/"><img src="/logo.jpg" alt="Logo Toujours Présent"><span>Toujours Présent</span></a>
  <button class="burger" aria-label="Menu" onclick="document.querySelector('.nav').classList.toggle('open')">☰</button>
  <nav class="nav">{nav}</nav>
  <a class="btn btn-coral btn-small" href="/reserver/">Réserver</a>
</div></header>
<div class="marquee" aria-hidden="true"><div class="marquee-track">{marquee}</div></div>
<main>
{body}
</main>
<footer><div class="wrap">
  <div class="cols">
    <div><div class="big">Toujours<br>Présent</div>
      <p>Un contrat. Un interlocuteur. Un passage prouvé.</p>
      <a href="tel:{PHONE_HREF}"><b>{PHONE}</b></a><a href="mailto:{MAIL}">{MAIL}</a>
      <p class="muted">Port des Minimes, La Rochelle</p></div>
    <div><h4>Prestations</h4><a href="/particuliers/">Particuliers</a><a href="/residences-secondaires/">Résidences secondaires</a><a href="/canapes-matelas-tapis/">Canapés, matelas, tapis</a><a href="/reserver/">Réserver en ligne</a><a href="/coproprietes/">Copropriétés</a><a href="/bureaux/">Bureaux & cabinets</a>
      <a href="/nautique/">Nautique B2B</a><a href="/residences/">Résidences</a><a href="/tarifs/">Tarifs</a></div>
    <div><h4>Entreprise</h4><a href="/histoire/">Qui sommes-nous</a><a href="/avantages/">Avantages</a>
      <a href="/ecologie/">Engagement écologique</a><a href="/partenaires/">Partenaires</a><a href="/zone/">Zone d'intervention</a><a href="/histoire/">Qui sommes-nous</a></div>
    <div><h4>Ressources</h4><a href="/blog/">Blog</a><a href="/checklist/">Checklist audit</a>
      <a href="/contact/">Demander un audit</a><a href="/avis/">Avis clients</a></div>
  </div>
  <div class="legal"><span>© 2026 Toujours Présent · Entreprise individuelle · SIRET 984 964 957 00018 ·
    TVA non applicable, art. 293 B du CGI</span>
    <span><a style="display:inline" href="/mentions-legales/">Mentions légales</a> ·
    <a style="display:inline" href="/cgv/">CGV</a></span></div>
</div></footer>
<a class="fab" href="https://wa.me/{PHONE_HREF.lstrip('+')}" aria-label="WhatsApp">✆</a>
<script src="/assets/site.js" defer></script>
</body>
</html>
"""
    target = OUT / path.lstrip("/") / "index.html" if path.endswith("/") else OUT / path.lstrip("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(doc, encoding="utf-8")


# ---------- shared blocks ----------
def ba(before: str, after: str, caption: str) -> str:
    return f"""<figure style="margin:0"><div class="ba">
  <img src="{before}" alt="Avant : {e(caption)}" loading="lazy">
  <img class="after" src="{after}" alt="Après : {e(caption)}" loading="lazy">
  <span class="lbl l">AVANT</span><span class="lbl r">APRÈS</span><div class="bar"></div>
  <input type="range" min="0" max="100" value="50" aria-label="Comparer avant et après : {e(caption)}">
</div><figcaption class="ba-cap">{e(caption)}</figcaption></figure>"""


BEFORE_AFTER = ('<div class="ba-grid">'
                + ba("/photos/cockpit-avant.jpg", "/photos/cockpit-apres.jpg", "Coffre de cockpit")
                + ba("/photos/evier-avant.jpg", "/photos/evier-apres.jpg", "Évier inox")
                + ba("/photos/poutre-avant.jpg", "/photos/poutre-apres.jpg", "Joints et profilés")
                + "</div>")


def reel(name: str) -> str:
    return (f'<div class="reel"><video src="/media/{name}.mp4" poster="/media/{name}.jpg" muted loop playsinline '
            f'preload="none" data-autoplay></video></div>')


def faq(items) -> str:
    return '<div class="faq">' + "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>"
                                         for q, a in items) + "</div>"


def faq_schema(items) -> str:
    data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


def cta(title="Un audit gratuit, sans engagement", text="20 minutes sur place. Un devis sous 24 à 48 heures."):
    return f"""<section class="cta-band"><div class="wrap">
  <h2 class="display">{e(title)}</h2><p>{e(text)}</p>
  <div class="ctas"><a class="btn btn-white" href="/contact/">Demander mon audit</a>
  <a class="btn btn-line" href="tel:{PHONE_HREF}">Appeler le {PHONE}</a></div>
</div></section>"""


def page_head(eyebrow: str, title: str, lead: str = "") -> str:
    return (f'<section class="page-head"><div class="wrap"><span class="eyebrow">{e(eyebrow)}</span>'
            f'<h1 class="display">{title}</h1>{f"<p>{e(lead)}</p>" if lead else ""}</div></section>')


FAQ_HOME = [
    ("Vos prix incluent-ils la TVA ?", "Toujours Présent est en franchise de TVA (article 293 B du CGI) : le prix du devis est "
     "le prix final, sans 20 % à ajouter. Pour une copropriété ou un cabinet médical, qui ne récupèrent pas la TVA, la différence est réelle."),
    ("Comment savoir que le passage a eu lieu ?", "Chaque passage se termine par des photos avant/après et un compte-rendu envoyés le jour même."),
    ("Et si le travail n'est pas au niveau ?", "Nous revenons, sans frais."),
    ("Faut-il s'engager ?", "L'audit et le devis sont gratuits et sans engagement. Le contrat se résilie avec un mois de préavis."),
    ("Où intervenez-vous ?", "La Rochelle et son agglomération (Lagord, Aytré, Périgny, Puilboreau, Nieul, Châtelaillon), l'Île de Ré et Rochefort. Pour les professionnels, jusqu'à Royan et Niort."),
    ("Quels documents fournissez-vous ?", "Notre numéro SIRET figure sur chaque devis ; les documents administratifs vous sont transmis sur simple demande."),
]
FAQ_COPRO = [
    ("Le prix du devis est-il le prix final pour la copropriété ?", FAQ_HOME[0][1]),
    ("Que reçoit le gestionnaire après chaque passage ?", "Un rapport avec les photos avant et après, et les anomalies vues sur "
     "place : ampoule, fuite, dégradation, encombrants."),
    ("Faut-il passer en assemblée générale ?", "Le ménage des parties communes relève du budget prévisionnel. Nous remettons un "
     "devis par résidence, prêt à présenter au conseil syndical."),
    ("Qui intervient dans l'immeuble ?", "Toujours la même personne, qui connaît l'immeuble et ses accès."),
    ("Et pendant les absences ?", "Un remplaçant de confiance prend le relais, et le gestionnaire est prévenu avant."),
]


# ---------- dedicated pages ----------
def home():
    services = [
        ("01", "Chez vous", "Ménage, repassage, jardinage, petit bricolage, aide informatique. Le même intervenant, chaque semaine.", "/particuliers/"),
        ("02", "Résidences secondaires", "Surveillance avec photos, ouverture et fermeture de saison, ménage avant votre arrivée ou entre deux locations.", "/residences-secondaires/"),
        ("03", "Canapés, matelas, tapis", "Nettoyage en profondeur chez vous, par injection-extraction. Prix fixes, dès 45 €.", "/canapes-matelas-tapis/"),
        ("04", "Copropriétés", "Halls, escaliers, ascenseurs, locaux poubelles. Le gestionnaire reçoit la preuve de chaque passage.", "/coproprietes/"),
        ("05", "Bureaux & cabinets", "Bureaux, cabinets médicaux, coworkings. Passages hors horaires, produits éco-certifiés.", "/bureaux/"),
        ("06", "Nautique B2B", "Nettoyage, préparation et surveillance de flottes pour concessionnaires et loueurs.", "/nautique/"),
        ("07", "Restaurants", "Dégraissage des hottes, filtres et conduits, hors service. Photos et attestation de nettoyage. Dès 180 €.", "/hottes-restaurants/"),
        ("08", "Nettoyages obligatoires", "Hottes, locaux poubelles, réservoirs d'eau, cuisines : les nettoyages imposés par la réglementation, avec attestation.", "/nettoyages-obligatoires/"),
        ("09", "Plusieurs sites", "Réseaux d'agences, franchises, gestionnaires : un seul interlocuteur pour tous vos sites.", "/multi-sites/"),
    ]
    cards = "".join(f'<a class="card" href="{h}"><span class="num">{n}</span><h3>{e(t)}</h3><p>{e(d)}</p>'
                    f'<span class="go">Découvrir →</span></a>' for n, t, d, h in services)
    body = f"""
<section class="hero"><div class="wrap">
  <div>
    <span class="eyebrow">Port des Minimes · La Rochelle</span>
    <h1 class="display">Votre maison, vos biens,<br>entre de bonnes mains. <em>Prouvé.</em></h1>
    <p class="lead">Ménage, jardinage, petit bricolage et aide informatique chez vous. Surveillance de votre résidence secondaire. Entretien de copropriétés, de bureaux et de bateaux. Un seul interlocuteur, un compte rendu après chaque passage, des prix nets.</p>
    <div class="ctas"><a class="btn btn-coral" href="/contact/">Demander un devis gratuit</a>
      <a class="btn btn-line" href="tel:{PHONE_HREF}">{PHONE}</a></div>
    <div class="meta"><span>✓ Audit gratuit de 20 min</span><span>✓ Devis sous 24-48 h</span><span>✓ On revient si ce n'est pas au niveau</span></div>
  </div>
  <div class="phone-frame"><video src="/media/hero.mp4" poster="/media/hero.jpg" autoplay muted loop playsinline></video>
    <span class="tag">Sur le terrain, aux Minimes</span></div>
</div></section>

<section class="block"><div class="wrap">
  <div class="head"><span class="eyebrow">Nos prestations</span><h2 class="display">Un contrat. Un interlocuteur. Un passage prouvé.</h2></div>
  <div class="cards">{cards}</div>
</div></section>

<section class="block dark"><div class="wrap">
  <div class="head"><span class="eyebrow">Avant / après</span><h2 class="display">Faites glisser. Jugez vous-même.</h2>
    <p class="muted">Vraies photos de chantier, même angle, avant et après.</p></div>
  {BEFORE_AFTER}
</div></section>

<section class="block"><div class="wrap story">
  <div class="portrait"><video src="/media/ig/vrai/V5-visite-apres-passage.mp4" poster="/media/visite-apres-passage.jpg" controls playsinline preload="none"></video></div>
  <div>
    <span class="eyebrow">Qui sommes-nous</span>
    <h2 class="display">Bien faire,<br>et le prouver.</h2>
    <p>Sur le terrain, les prestataires sont trop souvent invisibles. On ne sait pas qui vient, ni si le passage a eu lieu, ni à qui parler quand quelque chose cloche.</p>
    <p>Toujours Présent est né de ce constat. Le nom n'est pas un slogan : c'est l'engagement d'un interlocuteur unique, joignable, qui connaît chaque site et répond personnellement de la qualité du travail. Sur le terrain, votre interlocuteur est entouré de collaborateurs de confiance, formés à la même méthode : si l'un est absent, un remplaçant est prévu et vous êtes prévenu.</p>
    <div class="pillars">
      <div class="pillar"><b>Un interlocuteur</b>Le même, du devis au dernier passage, avec une équipe de collaborateurs de confiance.</div>
      <div class="pillar"><b>Une preuve</b>Photos et compte-rendu après chaque passage.</div>
      <div class="pillar"><b>Une garantie</b>Pas au niveau : on revient, sans frais.</div>
      <div class="pillar"><b>Un engagement</b>Produits bio certifiés, soutien à la SNSM.</div>
    </div>
  </div>
</div></section>

<section class="block marine"><div class="wrap">
  <div class="head"><span class="eyebrow">Sur Instagram</span><h2 class="display">Le travail se voit.</h2></div>
  <div class="reels">{reel("05-meme-evier-meme-robinet")}{reel("01-cockpit-transformation")}{reel("08-chandeliers-inox-miroir")}{reel("07-la-ou-personne-ne-regarde")}</div>
</div></section>

<section class="block"><div class="wrap">
  <div class="head"><span class="eyebrow">Ils nous font confiance</span><h2 class="display">Des pros du port.</h2></div>
  <div class="trust"><span>Catway</span><span>Cat &amp; Go</span></div>
  <div class="numbers">
    <div><b>1</b>interlocuteur pour tous vos sites</div>
    <div><b>0 €</b>de TVA ajoutée à votre devis</div>
    <div><b>24-48 h</b>pour recevoir votre devis</div>
    <div><b>100 %</b>des passages documentés en photo</div>
  </div>
</div></section>

<section class="block dark"><div class="wrap">
  <div class="head"><span class="eyebrow">Comment ça marche</span><h2 class="display">Quatre étapes, aucune surprise.</h2></div>
  <div class="steps">
    <div class="step"><b>Audit gratuit</b>20 minutes sur place : accès, surfaces, points sensibles.</div>
    <div class="step"><b>Devis</b>Sous 24 à 48 heures, prix net, sans TVA à ajouter.</div>
    <div class="step"><b>Passages</b>Toujours la même personne, au rythme convenu.</div>
    <div class="step"><b>Preuve</b>Photos et compte-rendu le jour même. Pas conforme : on revient.</div>
  </div>
</div></section>

<section class="block"><div class="wrap">
  <div class="head"><span class="eyebrow">Avis clients</span><h2 class="display">Ils en parlent.</h2></div>
  {avis_cards(3)}
  <p style="text-align:center;margin-top:24px"><a class="btn btn-line" href="/avis/">Tous les avis</a> <a class="btn btn-coral" href="{e(AVIS['lien_avis_google'])}" rel="noopener">★ Laisser un avis</a></p>
</div></section>

{liens_services()}
<section class="block"><div class="wrap" style="max-width:860px">
  <div class="head"><span class="eyebrow">Questions fréquentes</span><h2 class="display">Ce qu'on nous demande.</h2></div>
  {faq(FAQ_HOME)}
</div></section>
{cta()}"""
    page("/", "Ménage à domicile et multiservices à La Rochelle · Toujours Présent",
         "Ménage, repassage, jardinage, petit bricolage, aide informatique à domicile, résidences secondaires, copropriétés "
         "et bureaux à La Rochelle. Un interlocuteur, compte rendu après chaque passage, prix nets.", body, faq_schema(FAQ_HOME))


def service(path, eyebrow, title, lead, intro_items, reels_names, faq_items, seo_title, seo_desc, extra=""):
    lis = "".join(f'<div class="pillar"><b>{e(t)}</b>{e(d)}</div>' for t, d in intro_items)
    body = f"""
{page_head(eyebrow, title, lead)}
<section class="block"><div class="wrap story">
  <div>
    <span class="eyebrow">Ce que nous prenons en charge</span>
    <div class="pillars" style="grid-template-columns:1fr">{lis}</div>
    <p style="margin-top:28px"><a class="btn btn-coral" href="/contact/">Demander un audit gratuit</a></p>
  </div>
  <div class="reels" style="grid-template-columns:1fr 1fr">{"".join(reel(n) for n in reels_names)}</div>
</div></section>
{extra}
<section class="block dark"><div class="wrap">
  <div class="head"><span class="eyebrow">Avant / après</span><h2 class="display">Faites glisser.</h2></div>
  {BEFORE_AFTER}
</div></section>
<section class="block"><div class="wrap" style="max-width:860px">
  <div class="head"><span class="eyebrow">Questions fréquentes</span><h2 class="display">En clair.</h2></div>
  {faq(faq_items)}
</div></section>
{cta()}"""
    page(path, seo_title, seo_desc, body, faq_schema(faq_items))


def services():
    service("/coproprietes/", "Syndics · conseils syndicaux", "Copropriétés &amp;<br>parties communes",
            "Halls, escaliers, ascenseurs, locaux poubelles, parkings. Un interlocuteur qui connaît chaque immeuble, et la preuve de chaque passage pour le gestionnaire.",
            [("Halls, escaliers et paliers", "Sols, rampes, portes, boîtes aux lettres."),
             ("Ascenseurs et vitrages", "Cabine, portes, miroirs, vitrages communs."),
             ("Locaux poubelles et containers", "Nettoyage du local, sortie et rentrée des bacs."),
             ("Parkings, caves, locaux vélos", "Balayage et entretien régulier."),
             ("Remise en état", "Après travaux, déménagement ou dégât."),
             ("Un devis prêt pour votre AG", "Après un audit gratuit de 20 minutes, devis détaillé sous 48 h, à joindre tel quel à la convocation."),
             ("Une équipe de confiance", "Un interlocuteur unique et des collaborateurs formés à notre méthode. En cas d'absence, un remplaçant est prévu et vous êtes prévenu.")],
            ["05-meme-evier-meme-robinet", "07-la-ou-personne-ne-regarde"], FAQ_COPRO,
            "Nettoyage de copropriétés à La Rochelle · Toujours Présent",
            "Entretien des parties communes pour syndics : halls, escaliers, ascenseurs, locaux poubelles. Rapport photo "
            "après chaque passage, prix nets sans TVA. Audit gratuit.")
    service("/bureaux/", "Tertiaire", "Bureaux, cabinets<br>&amp; coworkings",
            "Locaux professionnels, cabinets médicaux, coworkings, concessions. Passages hors horaires d'ouverture, produits éco-certifiés, première prestation offerte.",
            [("Entretien courant", "Sols, poussières, poubelles, sanitaires."),
             ("Points de contact désinfectés", "Poignées, interrupteurs, accueil, salle d'attente."),
             ("Cuisine et salles de réunion", "Passage renforcé selon l'usage."),
             ("Vitrerie intérieure", "En option, selon le nombre d'ouvertures."),
             ("Intervention ponctuelle", "Remise en état, fin de bail, événement.")],
            ["06-interieur-apres-passage", "08-chandeliers-inox-miroir"],
            [FAQ_HOME[0], FAQ_HOME[1], ("Intervenez-vous en dehors des heures d'ouverture ?",
              "Oui : tôt le matin, le soir ou le week-end, selon vos contraintes d'accès."), FAQ_HOME[3]],
            "Nettoyage de bureaux à La Rochelle · Toujours Présent",
            "Entretien de bureaux, cabinets médicaux et coworkings à La Rochelle. Produits éco-certifiés, rapport photo, "
            "prix nets sans TVA. Première prestation offerte.")
    service("/nautique/", "Concessionnaires · loueurs · chantiers", "Conciergerie<br>nautique B2B",
            "Surveillance, nettoyage, préparation et livraison de bateaux. Un interlocuteur pour toute la flotte, au Port des Minimes et dans les ports voisins.",
            [("Abonnement par bateau", "Formules Vigilance, Sérénité ou Prestige, de 2 visites par mois à une visite par semaine."),
             ("Remise flotte", "Dégressive dès 3 bateaux."),
             ("Préparation avant salon ou livraison", "Mise en valeur, coque, carré, inox."),
             ("Surveillance et contrôle", "Contrôle de cale, signaux d'alerte, photos."),
             ("Réservé aux professionnels", "Concessionnaires, loueurs, chantiers, gestionnaires de flotte."),
             ("Ce que comprend un nettoyage complet", "Pont, cockpit et caillebotis, inox et chandeliers, carré, cuisine, cabines, sanitaires, cale et fonds, avec des photos avant / après de chaque zone."),
             ("En complément de votre atelier", "Mécanique, antifouling et réparation de coque restent le métier du chantier : nous prenons en charge la propreté et la présentation des bateaux.")],
            ["01-cockpit-transformation", "08-chandeliers-inox-miroir"],
            [("Travaillez-vous pour les particuliers ?", "Non : la conciergerie nautique est réservée aux professionnels."),
             FAQ_HOME[1], ("Pouvez-vous préparer une flotte avant un salon ?",
              "Oui, avec un planning par bateau et un compte-rendu photo avant la remise."), FAQ_HOME[2],
             ("Quels sont vos tarifs ?", "Abonnements de 65 à 415 € par mois et par bateau selon la taille et la fréquence, nettoyage complet à la carte de 80 à 175 €, mise en valeur de 90 à 160 €. Prix nets, TVA non applicable, remise flotte jusqu'à 20 %.")],
            "Entretien de bateaux B2B à La Rochelle · Toujours Présent",
            "Nettoyage, préparation et surveillance de bateaux pour concessionnaires, loueurs et chantiers au Port des "
            "Minimes. Rapport photo, remise flotte.")
    service("/residences/", "Logements d'entreprise", "Résidences<br>professionnelles",
            "Intendance de logements d'entreprise, au rythme des arrivées et des départs. Pas de conciergerie pour particuliers.",
            [("Préparation avant arrivée", "Logement prêt, contrôlé, photographié."),
             ("Grand ménage", "Entre deux occupants ou en fin de séjour."),
             ("Visites de contrôle", "Passages réguliers et compte-rendu."),
             ("Coordination", "Lien avec les artisans en cas de besoin."),
             ("Formules sur devis", "L'essentiel, gestion complète, options.")],
            ["06-interieur-apres-passage", "05-meme-evier-meme-robinet"],
            [FAQ_HOME[1], FAQ_HOME[2], FAQ_HOME[3]],
            "Intendance de résidences à La Rochelle · Toujours Présent",
            "Intendance de logements d'entreprise : préparation avant arrivée, grand ménage, visites de contrôle. Rapport photo.")


def price_table(rows):
    trs = "".join(f"<tr><td>{e(a)}</td><td><b>{e(b)}</b></td></tr>" for a, b in rows)
    return (f'<section class="block"><div class="wrap" style="max-width:860px"><div class="head"><span class="eyebrow">Tarifs</span>'
            f'<h2 class="display">Des prix clairs.</h2><p class="muted">Prix nets : TVA non applicable, art. 293 B du CGI. Devis gratuit.</p></div>'
            f'<table style="width:100%;border-collapse:collapse;font-size:1.05rem">{trs}</table></div></section>')


def multiservices():
    service("/particuliers/", "Particuliers · La Rochelle", "Chez vous,<br>on s'occupe de tout",
            "Ménage, repassage, jardinage, petit bricolage, aide informatique. Le même intervenant chaque semaine, un compte rendu après chaque passage, et un seul numéro à appeler.",
            [("Ménage et repassage", "Chaque semaine ou tous les quinze jours, toujours la même personne."),
             ("Petit jardinage", "Tonte, taille de haies, désherbage, ramassage des feuilles."),
             ("Petit bricolage", "Montage de meubles, fixations, petites réparations (interventions de 2 h maximum)."),
             ("Aide informatique", "Ordinateur, tablette, téléphone, démarches en ligne, chez vous et à votre rythme."),
             ("Courses", "Livrées et rangées, en complément du ménage."),
             ("Pour vos parents", "Vous habitez loin ? Vous recevez un message après chaque passage chez eux."),
             ("Une équipe de confiance", "Un interlocuteur unique et des collaborateurs formés à notre méthode. En cas d'absence, un remplaçant est prévu et vous êtes prévenu.")],
            ["05-meme-evier-meme-robinet", "06-interieur-apres-passage"],
            [("Qui vient chez moi ?", "Toujours la même personne, présentée avant le premier passage. Si elle est absente, un remplaçant de confiance vient et vous êtes prévenu."),
             ("Faut-il s'engager ?", "Non : le premier mois sert d'essai, puis le contrat se résilie avec un mois de préavis. Les prestations ponctuelles demandent un acompte de 30 %."),
             ("Fournissez-vous les produits ?", "Oui, produits éco-certifiés compris dans le prix. Nous pouvons aussi utiliser les vôtres."),
             ("Comment savoir que le passage a eu lieu ?", "Un compte rendu vous est envoyé après chaque passage, et à vos proches si vous le souhaitez."),
             ("Où intervenez-vous ?", "La Rochelle, Lagord, Aytré, Périgny, Puilboreau, Nieul, Châtelaillon et l'Île de Ré.")],
            "Ménage à domicile, jardinage, bricolage à La Rochelle · Toujours Présent",
            "Ménage et repassage 28 €/h, jardinage 35 €/h, petit bricolage et aide informatique 40 €/h à La Rochelle. "
            "Même intervenant chaque semaine, compte rendu après chaque passage, prix nets.",
            price_table([("Ménage et repassage : passage de 2 h (chaque semaine ou tous les 15 jours)", "56 € le passage"),
                         ("Ménage et repassage : passage de 3 h", "84 € le passage"),
                         ("Grand ménage d'un appartement", "180 €"),
                         ("Remise en état fin de bail : studio / T2 / T3", "150 € / 210 € / 280 €"),
                         ("Jardin : forfait 2 h (tonte, taille, désherbage)", "70 €"),
                         ("Petit bricolage : intervention 1 h / 2 h (fournitures en plus)", "40 € / 80 €"),
                         ("Aide informatique à domicile : séance d'1 h", "40 €"),
                         ("Canapé, matelas, tapis", "dès 45 € (voir la page dédiée)")]) +
            '<section class="block"><div class="wrap" style="text-align:center"><a class="btn btn-coral" href="/reserver/">Réserver en ligne en 2 minutes</a></div></section>')
    service("/residences-secondaires/", "Propriétaires · Île de Ré · La Rochelle", "Votre résidence<br>secondaire, surveillée",
            "Vous êtes loin, nous sommes à côté. Passages réguliers avec photos, ouverture et fermeture de saison, ménage avant votre arrivée ou entre deux locations.",
            [("Veille avec photos", "Aération, contrôle des fuites et des volets, relevé du courrier, photos envoyées après chaque passage."),
             ("Ouverture et fermeture de saison", "Eau, électricité, aération, ménage rapide, rapport photo."),
             ("Ménage avant votre arrivée", "Lits faits, logement prêt, frigo branché si vous le souhaitez."),
             ("Locations courte durée", "Ménage entre deux séjours, remise des clés, état des lieux photo, linge avec notre blanchisserie partenaire."),
             ("Un problème ?", "Nous vous prévenons tout de suite et coordonnons l'artisan si besoin.")],
            ["06-interieur-apres-passage", "07-la-ou-personne-ne-regarde"],
            [("Quelle zone couvrez-vous ?", "La Rochelle, Châtelaillon et l'Île de Ré (supplément de 15 € par passage pour l'île)."),
             ("Gérez-vous les annonces de location ?", "Non : nous nous occupons du terrain (ménage, clés, état des lieux, linge). Vous gardez la main sur vos annonces et vos revenus."),
             ("Comment confier les clés ?", "Remise en main propre, avec un reçu signé ; les clés sont rangées sans adresse."),
             ("Faut-il s'engager ?", "Les formules de veille se résilient avec un mois de préavis.")],
            "Gardiennage de résidence secondaire et ménage de location à La Rochelle et sur l'Île de Ré",
            "Veille de résidence secondaire avec photos dès 49 €/mois, ouverture et fermeture de saison, ménage entre deux "
            "locations 55 à 75 €. La Rochelle et Île de Ré. Prix nets.",
            price_table([("Veille : 2 passages par mois, avec photos", "49 € / mois"),
                         ("Veille : 1 passage par semaine, avec photos", "89 € / mois"),
                         ("Ouverture ou fermeture de saison (jusqu'à 3 h)", "120 €"),
                         ("Ménage entre deux séjours : T1-T2 / T3", "55 € / 75 €"),
                         ("Remise des clés et état des lieux photo", "20 €"),
                         ("Île de Ré et hors agglomération", "+15 € par passage")]))


def textiles():
    service("/canapes-matelas-tapis/", "Particuliers et professionnels", "Canapés, matelas<br>&amp; tapis",
            "Nettoyage en profondeur chez vous, par injection-extraction : on injecte, on brosse, on aspire la saleté et l'humidité. Taches, odeurs, acariens : votre textile retrouve sa couleur. Prix fixes, sans surprise.",
            [("Canapés et fauteuils", "Tissu et microfibre, assise, dossier, coussins, accoudoirs."),
             ("Matelas", "Nettoyage et assainissement des deux faces si besoin."),
             ("Tapis et moquettes", "Nettoyage en profondeur sur place."),
             ("Sans vous déplacer", "Nous venons avec tout le matériel ; il faut seulement une prise électrique."),
             ("Séchage rapide", "Comptez quelques heures selon la matière et l'aération."),
             ("Le prix est confirmé avant", "Envoyez une photo par WhatsApp : nous confirmons le tarif selon l'état réel.")],
            ["06-interieur-apres-passage", "05-meme-evier-meme-robinet"],
            [("Quelles matières nettoyez-vous ?", "Tissus, microfibres et la plupart des textiles d'ameublement. Pour le cuir, le velours fragile ou une étiquette « nettoyage à sec uniquement », nous vous le disons avant, après photo."),
             ("Toutes les taches partent-elles ?", "La plupart, mais pas toutes : certaines taches anciennes ou décolorations restent. Nous vous prévenons avant de commencer."),
             ("Combien de temps pour sécher ?", "En général quelques heures, selon la matière, la température et l'aération de la pièce."),
             ("Où intervenez-vous ?", "La Rochelle et son agglomération, Châtelaillon et l'Île de Ré (supplément de 15 € pour l'île).")],
            "Nettoyage de canapé, matelas et tapis à domicile à La Rochelle · Toujours Présent",
            "Nettoyage de canapé à domicile à La Rochelle dès 75 €, fauteuil 45 €, matelas dès 70 €, tapis dès 55 €. "
            "Injection-extraction, prix fixes confirmés sur photo. Réservation en ligne.",
            price_table([("Fauteuil", "45 €"), ("Canapé 2 places", "75 €"), ("Canapé 3 places", "95 €"), ("Canapé d'angle", "125 €"),
                         ("Matelas 1 place / 2 places", "70 € / 85 €"), ("Tapis (jusqu'à 4 m²)", "55 €"),
                         ("Île de Ré", "+15 €")]) +
            '<section class="block"><div class="wrap" style="text-align:center"><a class="btn btn-coral" href="/reserver/">Réserver en ligne</a></div></section>')


def hottes():
    service("/hottes-restaurants/", "Restaurants · cuisines professionnelles · La Rochelle", "Hottes &amp; conduits<br>dégraissés, attestés",
            "Dégraissage de la hotte, des filtres et du conduit d'extraction, la nuit ou le jour de fermeture. Photos avant / après sous le même angle et attestation de nettoyage à garder avec votre registre de sécurité.",
            [("Hotte et filtres", "Dégraissage complet de la hotte, des filtres et du plénum."),
             ("Conduit d'extraction", "Nettoyage du conduit sur la longueur accessible, jusqu'à l'extracteur quand c'est possible."),
             ("Sans gêner le service", "Intervention la nuit, tôt le matin ou le jour de fermeture. La cuisine est protégée puis rendue propre."),
             ("La preuve, à chaque fois", "Photos avant / après sous le même angle, envoyées le jour même."),
             ("Une attestation écrite", "Date, équipements traités, état constaté, observations : le document que demandent les assureurs et la commission de sécurité."),
             ("Un rappel avant l'échéance", "Nous vous prévenons quand le prochain nettoyage arrive, vous n'avez plus à y penser.")],
            ["05-meme-evier-meme-robinet", "07-la-ou-personne-ne-regarde"],
            [("Le nettoyage des conduits est-il obligatoire ?", "Les établissements recevant du public doivent faire entretenir leurs installations d'extraction de cuisine, au minimum une fois par an pour les conduits selon le règlement de sécurité, et plus souvent selon l'usage. Votre assureur peut aussi l'exiger."),
             ("Combien ça coûte ?", "Cela dépend de la taille de la hotte, du nombre de filtres et de la longueur du conduit. Envoyez quelques photos : le devis est gratuit."),
             ("Quand intervenez-vous ?", "En dehors du service : la nuit, tôt le matin ou le jour de fermeture."),
             ("Que recevez-vous après le passage ?", "Les photos avant / après et une attestation de nettoyage signée."),
             ("Où intervenez-vous ?", "La Rochelle et son agglomération, Châtelaillon, l'Île de Ré et Rochefort.")],
            "Dégraissage de hotte et conduit de cuisine professionnelle à La Rochelle · Toujours Présent",
            "Nettoyage et dégraissage des hottes, filtres et conduits d'extraction des restaurants à La Rochelle. Intervention hors service, photos avant / après et attestation de nettoyage. Devis gratuit sur photo.",
            '<section class="block"><div class="wrap" style="text-align:center"><p class="muted">Hotte jusqu’à 2 m : 180 € · 2 à 4 m : 260 € · hotte + conduit de moins de 10 m : 390 € · au-delà sur devis. Prix nets, TVA non applicable. Premiers créneaux à partir de janvier 2027.</p>'
            '<a class="btn btn-coral" href="/contact/">Demander un devis gratuit sur photo</a></div></section>')


def pages_reseau():
    service("/nettoyages-obligatoires/", "Restaurants · copropriétés · ERP · La Rochelle", "Les nettoyages<br>imposés par la loi",
            "Certains nettoyages ne sont pas un choix : le règlement de sécurité des établissements recevant du public, le règlement sanitaire départemental ou les règles d'hygiène alimentaire les imposent. Nous les réalisons et nous vous remettons la preuve écrite.",
            [("Hottes, filtres et conduits de cuisine", "Restaurants, cantines, hôtels, EHPAD : entretien régulier des installations d'extraction. Dégraissage hors service, photos avant / après et attestation de nettoyage. Dès 180 €."),
             ("Bacs et locaux poubelles", "Copropriétés et restaurants : bacs et local maintenus propres. Sortie et rentrée des bacs dès 80 € par mois, lavage sur devis."),
             ("Nettoyage de fond des cuisines", "Plan de nettoyage d'hygiène alimentaire : nettoyage complet la nuit ou le jour de fermeture, avec photos."),
             ("Réservoirs et bâches d'eau", "Vidange, nettoyage et désinfection périodiques, avec un laboratoire partenaire pour le contrôle de l'eau. Sur devis."),
             ("La preuve écrite", "Pour chaque intervention : date, zones traitées, état constaté, photos. À conserver pour votre assurance ou un contrôle.")],
            ["07-la-ou-personne-ne-regarde", "05-meme-evier-meme-robinet"],
            [("Ces nettoyages sont-ils vraiment obligatoires ?", "Oui pour plusieurs d'entre eux : l'entretien des installations d'extraction des cuisines dans les établissements recevant du public, le nettoyage des réservoirs d'eau et l'entretien des locaux poubelles selon le règlement sanitaire du département. Les fréquences exactes dépendent de votre établissement : nous vous les indiquons lors de l'audit."),
             ("Que se passe-t-il en cas de contrôle ou de sinistre ?", "Votre assureur ou la commission de sécurité peut vous demander la preuve de l'entretien. Nos attestations datées, avec photos, répondent à cette demande."),
             ("Combien ça coûte ?", "Hotte jusqu'à 2 m : 180 € ; hotte et conduit de moins de 10 m : 390 € ; sortie des bacs : dès 80 € par mois. Le reste sur devis gratuit, souvent sur simple photo."),
             ("Où intervenez-vous ?", "La Rochelle et son agglomération, Châtelaillon, l'Île de Ré et Rochefort.")],
            "Nettoyages obligatoires à La Rochelle : hottes, locaux poubelles, réservoirs · Toujours Présent",
            "Hottes et conduits de cuisine, locaux poubelles, réservoirs d'eau, nettoyage de fond HACCP à La Rochelle : nettoyages imposés par la réglementation, réalisés avec attestation et photos.",
            '<section class="block"><div class="wrap" style="text-align:center"><a class="btn btn-coral" href="/hottes-restaurants/">Voir le dégraissage des hottes</a> <a class="btn btn-line" href="/contact/">Demander un devis gratuit</a></div></section>')
    service("/multi-sites/", "Réseaux d'agences · franchises · gestionnaires", "Plusieurs sites.<br>Un seul interlocuteur.",
            "Vous avez des agences, des cabinets ou des immeubles dans plusieurs villes ? Un seul contrat, un seul interlocuteur, des entreprises locales sélectionnées et la preuve photo de chaque passage, partout.",
            [("Un seul interlocuteur", "Une personne qui suit tous vos sites, répond et règle les problèmes."),
             ("Des entreprises locales sélectionnées", "SIRET, assurance, attestation de vigilance URSSAF et avis vérifiés avant chaque mise en place."),
             ("La même méthode partout", "Même rapport, mêmes photos avant / après, quelle que soit la ville."),
             ("Un remplaçant prévu", "Si un prestataire ne convient pas, nous le remplaçons, sans que vous ayez à chercher."),
             ("Un tableau de bord simple", "Chaque mois : passages réalisés, photos, anomalies signalées.")],
            ["05-meme-evier-meme-robinet", "07-la-ou-personne-ne-regarde"],
            [("Dans quelles villes ?", "Nous démarrons en Nouvelle-Aquitaine (La Rochelle, Rochefort, Royan, Niort, Saintes, Poitiers) et nous étendons le réseau ville par ville."),
             ("Qui fait le ménage sur place ?", "À La Rochelle, Toujours Présent. Ailleurs, une entreprise locale sélectionnée, qui applique notre méthode et nos rapports photo."),
             ("Comment est fixé le prix ?", "Un devis par site, en fonction des surfaces et de la fréquence, regroupé dans un seul contrat."),
             ("Faut-il s'engager ?", "Le contrat se résilie avec un mois de préavis.")],
            "Ménage multi-sites : un seul interlocuteur pour toutes vos agences · Toujours Présent",
            "Réseaux d'agences, franchises, gestionnaires : un seul interlocuteur pour le ménage de tous vos sites, entreprises locales sélectionnées et preuve photo de chaque passage.",
            '<section class="block"><div class="wrap" style="text-align:center"><p class="muted">Vous êtes une entreprise de nettoyage ? <a href="/devenir-partenaire/"><b>Rejoignez le réseau →</b></a></p></div></section>')
    service("/devenir-partenaire/", "Entreprises de nettoyage · artisans", "Recevez des clients,<br>sans les chercher.",
            "Toujours Présent reçoit des demandes d'entreprises qui ont des sites dans plusieurs villes. Nous cherchons des entreprises de nettoyage sérieuses pour les prendre en charge, localement.",
            [("Des clients qualifiés", "Nous transmettons un besoin précis : surfaces, fréquence, horaires. Vous faites le devis."),
             ("Une commission simple", "10 % sur les contrats signés, prévue par un contrat écrit. Rien à payer tant que vous ne signez pas."),
             ("Notre méthode, vos équipes", "Vous intervenez avec vos équipes ; vous envoyez les photos de chaque passage, nous suivons la satisfaction du client."),
             ("Ce que nous demandons", "SIRET actif, assurance RC Pro, attestation de vigilance URSSAF à jour, et l'envie de prouver votre travail.")],
            ["06-interieur-apres-passage", "05-meme-evier-meme-robinet"],
            [("Dans quelles villes cherchez-vous des partenaires ?", "En priorité Rochefort, Royan, Niort, Saintes et Poitiers, puis d'autres villes au fil des demandes."),
             ("Le client signe avec qui ?", "Avec vous, pour votre prestation ; nous restons l'interlocuteur de suivi."),
             ("Comment postuler ?", "Par le formulaire de contact (profil « Entreprise de nettoyage ») ou au 07 83 47 65 70.")],
            "Entreprise de nettoyage : devenez partenaire du réseau Toujours Présent",
            "Entreprises de nettoyage de Nouvelle-Aquitaine : recevez des clients multi-sites qualifiés, contre une commission de 10 % sur les contrats signés.")


def pages_seo():
    service("/nettoyage-vitres-la-rochelle/", "Particuliers · commerces · bureaux", "Des vitres<br>sans traces.",
            "Vitres, baies vitrées, vitrines et cloisons vitrées nettoyées à la raclette, sans traces, à La Rochelle et alentours. Photos avant / après à chaque passage.",
            [("Particuliers", "Fenêtres, baies vitrées, vérandas accessibles sans nacelle."), ("Commerces", "Vitrines intérieures et extérieures, en dehors de vos horaires d'ouverture."),
             ("Bureaux", "Vitres et cloisons vitrées, en passage ponctuel ou régulier."), ("Ce que nous ne faisons pas", "Les vitres en hauteur qui demandent une nacelle ou un cordiste.")],
            ["05-meme-evier-meme-robinet", "07-la-ou-personne-ne-regarde"],
            [("Combien coûte un nettoyage de vitres ?", "À partir de 90 €, selon la surface et l'accès. Devis gratuit sur photo."), ("Intervenez-vous en hauteur ?", "Non : seulement ce qui est accessible sans nacelle ni cordiste."),
             ("Où intervenez-vous ?", "La Rochelle, Lagord, Aytré, Périgny, Puilboreau, Nieul, Châtelaillon et l'Île de Ré.")], "", "")
    service("/nettoyage-fin-de-chantier-la-rochelle/", "Artisans · promoteurs · particuliers", "Fin de chantier :<br>on rend les lieux.",
            "Après les travaux, il reste toujours la poussière de plâtre, les traces de peinture et de joints, les vitres à reprendre. Nous remettons les lieux en état, avec des photos avant / après.",
            [("Poussière de travaux", "Sols, plinthes, rebords, prises et interrupteurs."), ("Traces et résidus", "Peinture, joints, colle, étiquettes sur les vitrages et menuiseries."),
             ("Sanitaires et cuisine", "Remis en état avant l'emménagement ou la livraison."), ("Évacuation légère", "Cartons et protections, hors gravats.")],
            ["06-interieur-apres-passage", "07-la-ou-personne-ne-regarde"],
            [("Combien coûte un nettoyage de fin de chantier ?", "À partir de 250 €, forfait fixé après visite selon la surface et l'état."), ("Sous quel délai ?", "Devis sous 48 heures, intervention en général dans la semaine."),
             ("Enlevez-vous les gravats ?", "Non : seulement les cartons et protections légères.")], "", "")
    service("/menage-fin-de-bail-la-rochelle/", "Locataires · propriétaires · agences", "Ménage de fin de bail,<br>prêt pour l'état des lieux.",
            "Cuisine, sanitaires, sols, vitres intérieures, placards : le logement est rendu propre avant l'état des lieux, avec des photos qui peuvent servir de preuve.",
            [("Cuisine", "Plaques, four, hotte, placards, réfrigérateur."), ("Salle de bain", "Calcaire, joints, robinetterie, miroirs."), ("Sols et vitres", "Tous les sols, vitres intérieures, plinthes."),
             ("Les photos", "Avant / après de chaque pièce, utiles pour l'état des lieux.")],
            ["06-interieur-apres-passage", "05-meme-evier-meme-robinet"],
            [("Combien coûte un ménage de fin de bail ?", "Studio 150 €, T2 210 €, T3 280 €, prix nets."), ("Peut-on réserver en ligne ?", "Oui, sur la page Réserver, en 2 minutes."),
             ("Intervenez-vous pour les agences ?", "Oui, entre deux locataires, avec un rapport photo pour le dossier.")], "", "")


def liens_services():
    L = [("/particuliers/", "Femme de ménage à domicile"), ("/menage-fin-de-bail-la-rochelle/", "Ménage de fin de bail"), ("/canapes-matelas-tapis/", "Nettoyage de canapé, matelas, tapis"),
         ("/nettoyage-vitres-la-rochelle/", "Nettoyage de vitres"), ("/residences-secondaires/", "Ménage Airbnb et résidence secondaire"), ("/coproprietes/", "Nettoyage de copropriétés"),
         ("/bureaux/", "Nettoyage de bureaux"), ("/nautique/", "Nettoyage de bateaux"), ("/hottes-restaurants/", "Dégraissage de hottes"),
         ("/nettoyage-fin-de-chantier-la-rochelle/", "Nettoyage de fin de chantier"), ("/nettoyages-obligatoires/", "Nettoyages obligatoires"), ("/multi-sites/", "Ménage multi-sites")]
    li = "".join(f'<li><a href="{h}">{e(t)} à La Rochelle</a></li>' for h, t in L)
    return (f'<section class="block"><div class="wrap" style="max-width:860px"><div class="head"><span class="eyebrow">Nos services</span>'
            f'<h2 class="display">Nettoyage à La Rochelle</h2></div><ul style="columns:2;line-height:2">{li}</ul></div></section>')


OFFRES = [("Particuliers", ["Ménage et repassage : passage de 2 h (56 €)", "Ménage et repassage : passage de 3 h (84 €)", "Grand ménage d'un appartement (180 €)",
                           "Remise en état fin de bail (150 à 280 €)", "Jardin : forfait 2 h (70 €)", "Petit bricolage : 1 h (40 €)", "Petit bricolage : 2 h (80 €)",
                           "Aide informatique : 1 h (40 €)"]),
          ("Canapés, matelas, tapis", ["Fauteuil (45 €)", "Canapé 2 places (75 €)", "Canapé 3 places (95 €)", "Canapé d'angle (125 €)",
                                       "Matelas 1 place (70 €)", "Matelas 2 places (85 €)", "Tapis jusqu'à 4 m² (55 €)"]),
          ("Résidences secondaires et locations", ["Veille 2 passages/mois (49 €/mois)", "Veille hebdomadaire (89 €/mois)",
                                                   "Ouverture ou fermeture de saison (120 €)", "Ménage entre deux séjours T1-T2 (55 €)",
                                                   "Ménage entre deux séjours T3 (75 €)", "Remise des clés + état des lieux photo (20 €)"]),
          ("Professionnels", ["Audit gratuit (copropriété, bureaux, bateaux)", "Dégraissage hotte et conduit de restaurant (devis sur photo)"])]


def reserver():
    opts = "".join(f'<optgroup label="{e(g)}">' + "".join(f"<option>{e(o)}</option>" for o in items) + "</optgroup>" for g, items in OFFRES)
    body = f"""
{page_head("Réservation en ligne", "Réservez<br>en 2 minutes.", "Choisissez votre prestation, une date et un créneau. Nous vous rappelons ou vous envoyons un SMS pour confirmer.")}
<section class="block"><div class="wrap story" style="align-items:start">
  <form class="form" action="{FORMSPREE}" method="POST">
    <input type="hidden" name="_subject" value="RÉSERVATION en ligne — site Toujours Présent">
    <label class="full">1. Votre prestation
      <select name="prestation" required><option value="">Choisir</option>{opts}</select></label>
    <label>2. Date souhaitée<input name="date" type="date" required></label>
    <label>Créneau
      <select name="creneau" required><option value="">Choisir</option><option>Matin (9 h)</option><option>Après-midi (14 h)</option><option>Peu importe</option></select></label>
    <label class="full">3. Adresse de l'intervention<input name="adresse" required autocomplete="street-address" placeholder="Numéro, rue, ville"></label>
    <label>Fréquence
      <select name="frequence"><option>Une seule fois</option><option>Chaque semaine</option><option>Tous les 15 jours</option><option>Chaque mois</option></select></label>
    <label>Surface ou détail<input name="detail" placeholder="Ex. : T3 de 65 m², canapé d'angle tissu"></label>
    <label>4. Nom et prénom<input name="nom" required autocomplete="name"></label>
    <label>Téléphone<input name="telephone" type="tel" required autocomplete="tel"></label>
    <label class="full">E-mail<input name="email" type="email" required autocomplete="email"></label>
    <label class="full">Accès, animaux, remarques<textarea name="message" rows="4" placeholder="Code, étage, clés à récupérer, animaux…"></textarea></label>
    <label class="full" style="flex-direction:row;align-items:flex-start;gap:10px;font-weight:400"><input type="checkbox" name="accord_rappel" value="oui" required style="margin-top:4px">
      J'accepte d'être rappelé(e) par Toujours Présent au sujet de cette demande.</label>
    <button class="btn btn-coral full" type="submit">Envoyer ma réservation</button>
    <p class="muted full" style="margin:0;font-size:14px">Prix nets (TVA non applicable, art. 293 B du CGI). Le rendez-vous est confirmé par téléphone ou SMS. Pour un canapé ou un matelas, une photo par WhatsApp nous permet de confirmer le prix.</p>
  </form>
  <div>
    <span class="eyebrow">Comment ça se passe</span>
    <div class="pillars" style="grid-template-columns:1fr">
      <div class="pillar"><b>1. Vous réservez</b>Prestation, date, créneau : 2 minutes.</div>
      <div class="pillar"><b>2. Nous confirmons</b>Par téléphone ou SMS, le jour même ou le lendemain.</div>
      <div class="pillar"><b>3. Nous intervenons</b>Toujours la même personne pour les prestations régulières.</div>
      <div class="pillar"><b>4. Vous recevez la preuve</b>Un compte rendu après chaque passage. Pas au niveau : on revient, sans frais.</div>
    </div>
    <p style="margin-top:22px"><a class="btn btn-line" href="https://wa.me/{PHONE_HREF.lstrip('+')}">Envoyer une photo sur WhatsApp</a></p>
    <p><a href="tel:{PHONE_HREF}"><b>{PHONE}</b></a></p>
  </div>
</div></section>"""
    page("/reserver/", "Réserver un ménage, un nettoyage de canapé ou de matelas à La Rochelle · Toujours Présent",
         "Réservation en ligne en 2 minutes : ménage à domicile, grand ménage, canapé, matelas, tapis, jardin, bricolage, "
         "résidence secondaire. Prix fixes, confirmation par téléphone ou SMS.", body)


def merci():
    body = f"""
{page_head("C'est noté", "Merci,<br>on s'en occupe.", "Votre demande est bien arrivée. Nous vous rappelons ou vous envoyons un SMS pour confirmer, en général le jour même.")}
<section class="block"><div class="wrap" style="text-align:center">
  <p>Une urgence ou une photo à envoyer ?</p>
  <p><a class="btn btn-coral" href="tel:{PHONE_HREF}">{PHONE}</a> <a class="btn btn-line" href="https://wa.me/{PHONE_HREF.lstrip('+')}">WhatsApp</a></p>
  <p><a href="/">Retour à l'accueil</a></p>
</div></section>"""
    page("/merci/", "Merci · Toujours Présent", "Votre demande a bien été reçue.", body, '<meta name="robots" content="noindex">')


AVIS = json.loads((ROOT / "content" / "avis.json").read_text(encoding="utf-8"))


def avis_cards(n=None):
    items = AVIS["avis"][:n] if n else AVIS["avis"]
    if not items:
        return '<p class="muted" style="text-align:center">Les premiers avis de nos clients arrivent. Vous êtes client ? Votre avis compte beaucoup pour une entreprise locale.</p>'
    return '<div class="cards">' + "".join(
        f'<div class="card"><span class="num">{"★" * int(a.get("note", 5))}</span><p>« {e(a["texte"])} »</p>'
        f'<span class="go">{e(a["nom"])} · {e(a.get("service", ""))} · {e(a.get("date", ""))}</span></div>' for a in items) + "</div>"


def avis_page():
    note = f'{AVIS["note_google"]}/5 sur Google · {AVIS["nombre_avis"]} avis' if AVIS["nombre_avis"] else "Avis vérifiés sur Google"
    body = f"""
{page_head("Avis clients", "Ce que disent<br>nos clients.", note)}
<section class="block"><div class="wrap">
  {avis_cards()}
  <div style="text-align:center;margin-top:34px">
    <a class="btn btn-coral" href="{e(AVIS['lien_avis_google'])}" rel="noopener">★ Laisser un avis Google</a>
    <p class="muted" style="margin-top:14px">Vous êtes client ? Votre avis aide une entreprise locale à se faire connaître. Merci !</p>
  </div>
</div></section>
{cta("Envie d'essayer ?", "Réservez en ligne en 2 minutes, ou appelez-nous.")}"""
    page("/avis/", "Avis clients · Toujours Présent, La Rochelle", "Les avis de nos clients sur Toujours Présent : ménage à domicile, canapés, copropriétés, bureaux et bateaux à La Rochelle.", body)


def contact():
    body = f"""
{page_head("Audit gratuit", "Parlons de<br>votre site.", "Un formulaire, un rappel sous 24 heures. L'audit dure 20 minutes sur place et ne vous engage à rien.")}
<section class="block"><div class="wrap story" style="align-items:start">
  <form class="form" action="{FORMSPREE}" method="POST">
    <input type="hidden" name="_subject" value="Demande d'audit — site Toujours Présent">
    <label>Vous êtes
      <select name="profil" required><option value="">Choisir</option><option>Particulier</option><option>Propriétaire de résidence secondaire / location</option><option>Syndic / gestionnaire de copropriété</option>
      <option>Conseil syndical</option><option>Bureau / cabinet / coworking</option><option>Concessionnaire / loueur / chantier naval</option>
      <option>Logements d'entreprise</option><option>Entreprise multi-sites</option><option>Restaurant (hotte, cuisine)</option><option>Entreprise de nettoyage (partenaire)</option><option>Autre</option></select></label>
    <label>Société<input name="societe" autocomplete="organization"></label>
    <label>Nom et prénom<input name="nom" required autocomplete="name"></label>
    <label>Téléphone<input name="telephone" type="tel" required autocomplete="tel"></label>
    <label class="full">E-mail<input name="email" type="email" required autocomplete="email"></label>
    <label class="full">Ville et type de site<input name="site" placeholder="Ex. : résidence de 4 étages, La Rochelle"></label>
    <label class="full">Votre besoin<textarea name="message" rows="5"></textarea></label>
    <button class="btn btn-coral full" type="submit">Envoyer ma demande</button>
  </form>
  <div>
    <span class="eyebrow">En direct</span>
    <h2 class="display" style="font-size:48px;margin:10px 0 18px">Un seul numéro.</h2>
    <p><a class="btn btn-coral" href="tel:{PHONE_HREF}">{PHONE}</a></p>
    <p><a href="mailto:{MAIL}">{MAIL}</a><br><a href="https://wa.me/{PHONE_HREF.lstrip('+')}">WhatsApp</a></p>
    <p class="muted">Port des Minimes, La Rochelle. Particuliers : La Rochelle, agglomération et Île de Ré. Professionnels : jusqu'à Rochefort, Royan et Niort.<br><a href="/reserver/"><b>Réserver une prestation en ligne →</b></a></p>
  </div>
</div></section>"""
    page("/contact/", "Demander un audit gratuit · Toujours Présent",
         "Audit propreté gratuit de 20 minutes à La Rochelle et alentours. Devis sous 24 à 48 heures.", body)


# ---------- secondary pages: reuse the current site's text ----------
def from_old(rel: str) -> None:
    src = OLD / rel / "index.html" if rel else OLD / "index.html"
    if not src.exists():
        return
    t = src.read_text(encoding="utf-8")
    main = re.search(r"<main>(.*)</main>", t, re.S)
    if not main:
        return
    m = main.group(1)
    m = re.sub(r"<(script|form|iframe|style)\b.*?</\1>", "", m, flags=re.S | re.I)
    m = re.sub(r"\s(class|style|data-[\w-]+)=\"[^\"]*\"", "", m)
    m = re.sub(r"<(section|div|article)[^>]*>|</(section|div|article)>", "", m)
    h1 = re.search(r"<h1>(.*?)</h1>", m, re.S)
    title_txt = re.sub(r"<[^>]+>", " ", h1.group(1)).strip() if h1 else ""
    if h1:
        m = m.replace(h1.group(0), "", 1)
    old_title = re.search(r"<title>(.*?)</title>", t, re.S)
    old_desc = re.search(r'<meta name="description" content="([^"]*)"', t)
    eyebrow = {"blog": "Blog", "zone": "Zone d'intervention", "en": "English"}.get(rel.split("/")[0], "Toujours Présent")
    body = page_head(eyebrow, e(title_txt) or "Toujours Présent") + f'<div class="wrap prose">{m}</div>' + cta()
    page("/" + rel + "/" if rel else "/", html.unescape(old_title.group(1)) if old_title else title_txt,
         html.unescape(old_desc.group(1)) if old_desc else "", body)


# ---------- blog: one Markdown file per article in content/blog/ ----------
BLOG = ROOT / "content" / "blog"


def _inline(t: str) -> str:
    t = e(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
    return t


def md_to_html(md: str) -> str:
    out, para, lst, ordered = [], [], [], False

    table = []

    def cells(row):
        return [c.strip() for c in row.strip().strip("|").split("|")]

    def flush():
        nonlocal para, lst, table
        if table:
            head, body = cells(table[0]), [cells(r) for r in table[2:]] if len(table) > 1 and set(table[1].replace("|", "").strip()) <= set("-: ") else [cells(r) for r in table[1:]]
            out.append('<div class="table-wrap" style="overflow-x:auto"><table class="prices"><thead><tr>' + "".join(f"<th>{_inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table></div>")
            table = []
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>"); para = []
        if lst:
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{_inline(i)}</li>" for i in lst) + f"</{tag}>"); lst = []
    for raw in md.splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush(); continue
        if line.lstrip().startswith("|"):
            if para or lst:
                flush()
            table.append(line); continue
        if table:
            flush()
        m = re.match(r"^(#{2,4})\s+(.*)", line)
        if m:
            flush(); lvl = len(m.group(1)); out.append(f"<h{lvl}>{_inline(m.group(2))}</h{lvl}>"); continue
        m = re.match(r"^\s*(?:[-*]|(\d+)[.)])\s+(.*)", line)
        if m:
            if para:
                flush()
            ordered = bool(m.group(1)); lst.append(m.group(2)); continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)", line)
        if m:
            flush(); out.append(f'<img src="{e(m.group(2))}" alt="{e(m.group(1))}" loading="lazy">'); continue
        if line.startswith("> "):
            flush(); out.append("<blockquote><p>" + _inline(line[2:]) + "</p></blockquote>"); continue
        para.append(line.strip())
    flush()
    return "\n".join(out)


def read_post(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    meta, body = {}, raw
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw, re.S)
    if m:
        body = m.group(2)
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"').strip("'")
    meta.setdefault("slug", path.stem)
    meta.setdefault("title", path.stem.replace("-", " ").capitalize())
    meta.setdefault("description", "")
    meta.setdefault("date", "2026-01-01")
    meta.setdefault("author", "Toujours Présent")
    meta["html"] = md_to_html(body)
    return meta


def blog():
    posts = sorted((read_post(p) for p in BLOG.glob("*.md")), key=lambda x: x["date"], reverse=True)
    for post in posts:
        url = f"{SITE}/blog/{post['slug']}/"
        schema = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": post["title"],
                  "description": post["description"], "datePublished": post["date"], "mainEntityOfPage": url,
                  "author": {"@type": "Person", "name": post["author"]},
                  "publisher": {"@type": "Organization", "name": "Toujours Présent", "logo": f"{SITE}/logo.jpg"}}
        when = post["date"]
        body = (page_head("Blog", e(post["title"]), post["description"])
                + f'<div class="wrap prose"><p class="muted">{e(post["author"])} · {e(when)}</p>{post["html"]}</div>'
                + cta())
        _t = post.get("seo_title") or (f"{post['title']} · Toujours Présent" if len(post["title"]) <= 42 else post["title"])
        page(f"/blog/{post['slug']}/", _t, post["description"], body,
             f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>')
    cards = "".join(f'<a class="card" href="/blog/{p["slug"]}/"><span class="num">{e(p["date"][8:10] + "/" + p["date"][5:7])}</span>'
                    f'<h3>{e(p["title"])}</h3><p>{e(p["description"])}</p><span class="go">Lire →</span></a>' for p in posts)
    body = (page_head("Blog", "Le journal<br>du terrain.", "Conseils pour syndics, gestionnaires de flotte et bureaux, depuis le Port des Minimes.")
            + f'<section class="block"><div class="wrap"><div class="cards" style="grid-template-columns:repeat(auto-fill,minmax(260px,1fr))">{cards}</div></div></section>'
            + cta())
    page("/blog/", "Blog · Toujours Présent", "Conseils pour syndics, gestionnaires de flotte et bureaux, à La Rochelle.", body)


def tracked_public_files():
    """Files committed inside public/ by outside tools (e.g. AI SEO Crew): kept across rebuilds."""
    try:
        out = subprocess.run(["git", "ls-files", "public"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        names = [n for n in out.splitlines() if n]
    except (OSError, subprocess.CalledProcessError):
        names = [str(p.relative_to(ROOT)) for p in OUT.rglob("*") if p.is_file()] if OUT.exists() else []
    return {n: (ROOT / n).read_bytes() for n in names if (ROOT / n).is_file()}


def main():
    kept = tracked_public_files()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for d in ("assets", "media", "photos"):
        shutil.copytree(ROOT / d, OUT / d)
    for f in ("logo.jpg", "favicon.ico", "icon-192.png", "icon-512.png", "apple-touch-icon.png", "site.webmanifest", "vercel.json", "robots.txt", "llms.txt", "google5870c2e27db977e5.html"):
        if (ROOT / f).exists():
            shutil.copy(ROOT / f, OUT / f)
    keep = {"", "coproprietes", "bureaux", "nautique", "residences", "contact", "particuliers", "residences-secondaires", "canapes-matelas-tapis", "hottes-restaurants", "nettoyages-obligatoires", "multi-sites", "devenir-partenaire", "nettoyage-vitres-la-rochelle", "nettoyage-fin-de-chantier-la-rochelle", "menage-fin-de-bail-la-rochelle", "reserver", "merci", "avis"}
    for p in sorted(OLD.rglob("index.html")):
        rel = str(p.parent.relative_to(OLD)).replace(".", "")
        if rel not in keep and not rel.startswith("blog"):
            from_old(rel)
    home(); services(); multiservices(); textiles(); hottes(); pages_reseau(); pages_seo(); reserver(); merci(); avis_page(); contact(); blog()
    for name, data in kept.items():  # files added by AI SEO Crew, never overwrite a generated page
        dest = ROOT / name
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
    urls = sorted("/" + str(p.parent.relative_to(OUT)).replace(".", "") for p in OUT.rglob("index.html"))
    import datetime as _dt
    today = _dt.date.today().isoformat()
    def lastmod(u):
        m = re.match(r"/blog/([^/]+)", u)
        if m:
            f = BLOG / f"{m.group(1)}.md"
            if f.exists():
                d = re.search(r"^date:\s*([0-9-]{10})", f.read_text(encoding="utf-8"), re.M)
                if d: return d.group(1)
        return today
    sm = "\n".join(f"  <url><loc>{SITE}{u.rstrip('/') + '/' if u != '/' else '/'}</loc><lastmod>{lastmod(u)}</lastmod></url>".replace("//</loc>", "/</loc>")
                   for u in urls)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}\n</urlset>\n')
    print(len(urls), "pages")


if __name__ == "__main__":
    main()
