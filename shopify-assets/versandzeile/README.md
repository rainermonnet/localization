# Versandangaben, Versandzeile, Altersfilter

STAND 2026-12-23. Gültig (vom Nutzer bestätigt): 4,99 € Versand, ab 50 € frei, Lagerware 2–4 Tage, sonst 7–10 Tage.

- FAQ-Seite (Page 702728110453): korrigiert (stand auf „ab 40 €"), auch im FAQ-Schema.
- Blogbeitrag „Geschenk für ein Kind kaufen" (Article 1014806348149): korrigiert (stand auf „ab 40 €").
- Versandbedingungen: NICHT änderbar (Recht write_legal_policies fehlt), macht der Nutzer selbst.
- Theme-Kopie „Versandzeile – Entwurf 23.12.2026" (189015196021), unveröffentlicht:
  `snippets/zw-versandzeile.liquid` neu, `sections/zw-hero-neu.liquid` ergänzt (Zeile unter dem Startbild,
  Texte im Abschnitt „ZW Hero" einstellbar, Ferienhinweis endet automatisch am 2027-01-11).

## Altersfilter: Metafeld custom.mindestalter

2026-12-23 korrigiert: 32 Produkte von 0 oder 1 auf 3 gesetzt (Schlagwort „Baby" oder „1+" hatte bei der
Ableitung gegen „3+" gewonnen, bzw. Herstellerangabe grapat.eu ab 36 Monate).
- Schlagworte, Texte und SEO nachgezogen nur bei den fünf Grapat-Artikeln: Murmeln, Mandala Wabe, Insekten, Dein Tag,
  Baby Zwerge & Schale.
- 17 weitere (11 Käthe Kruse, 4 Nanchen, Känguru, Pferdezügel): Schlagworte „Baby"/„1+" entfernt, Texte auf „ab 3 Jahren".
- 8 Mobiles (2 Kraul, 6 Ostheimer): Schlagworte bleiben (Baby-Kategorie), im Text jetzt „Dekoration, kein Spielzeug für
  Kinder unter 3 Jahren".
- Weiter auf 0: Holly Hase Rassel (15833673433461), Nanchen Rüssel (15556017914229); laut Beschreibung ab Geburt.
- Grimms Regenbögen (15568319611253, 15838812537205): Text sagt ab 1 Jahr; Herstellerseite nicht lesbar (Bot-Schutz).

Filterleiste „Wie alt ist das Kind?": `../altersfilter/zw-altersfilter.liquid`, in der Theme-Kopie 189015196021 als
`snippets/zw-altersfilter.liquid`, eingebunden in `sections/main-collection.liquid`. Erscheint erst, wenn der Filter
„Mindestalter (Jahre)" in der App Search & Discovery eingeschaltet ist. Nur lokal mit Beispieldaten getestet,
nicht im echten Shop. Produkte ohne Mindestalter (rund 95) fallen bei gewähltem Alter heraus.
