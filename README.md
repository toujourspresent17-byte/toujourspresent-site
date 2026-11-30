# Site Toujours Présent — www.toujourspresent.com

Site statique généré par `build.py` (Python standard, aucune dépendance) et déployé par Vercel à chaque push sur `main`.

## Blog
Un article = un fichier Markdown dans `content/blog/` :

```
---
title: "Titre de l'article"
description: "Résumé de 150 caractères pour Google"
date: 2026-12-01
slug: titre-de-l-article
author: Laksman Sivaruban
---

Texte en Markdown : ## sous-titres, listes, **gras**, [liens](https://…), ![image](/photos/…).
```

La page `/blog/<slug>/`, la liste `/blog/`, le sitemap et les données structurées Google sont générés automatiquement.

Déploiement automatique : chaque push sur `main` est mis en ligne par Vercel (projet « tp »).
