# Mini-sample pas à pas : quatre factures renommées par SenseDoc AI

Notes de travail pour l'article. Essai réel du 28 décembre 2026 avec la vraie API Gemini, code du projet non modifié. Les factures sont fictives.

## Résultat

| Entrée | Sortie |
|---|---|
| `scan_0042.pdf` | `2026 11 14 Renaud invoice electricity.pdf` |
| `scan_0043.pdf` | `2026 12 03 Paul invoice car repair maintenance.pdf` |
| `scan_0044.pdf` | `2026 12 20 Renaud invoice hotel stay restaurant.pdf` |
| `scan_0045.pdf` | `2026 12 22 invoice bicycle repair maintenance.pdf` |

Bilan de la CLI : Échecs : 0. Appels Gemini : 8. Refus de quota : 0. Durée : 43.1 s.

Nom produit = date de la facture + prénoms connus + mots-clés.

## Réglages

| Fichier | Contenu |
|---|---|
| `config.mini-sample.toml` | entrée `sample`, sortie `test-output/mini-sample`, OCR `eng`, `gemini-2.5-flash`, 6 s minimum entre deux appels |
| `names.mini-sample.toml` | Paul, Renaud |
| `keywords.mini-sample.toml` | `invoice`, `hotel` |
| `prompts.mini-sample.toml` | prompts en anglais ; exclut noms, dates, montants, filigranes |

Commande (la clé est lue dans `GEMINI_API_KEY`) :

```bash
python -m sensedoc.cli --config config.mini-sample.toml
```

## Pas à pas

Les étapes instantanées sans effet ici sont omises : Vérifier le nom, Recomposer (un seul morceau), Temporiser (0 s), Clore. Corriger n'a jamais été appelé. Les durées des appels Gemini incluent l'attente imposée de 6 s entre deux appels.

### `scan_0042.pdf`

| Étape | Durée | Ce qui s'est passé |
|---|---|---|
| Extraire | 0,002 s | 1 page(s), 698 caractères natifs |
| OCR | 0,572 s | 983 caractères au total (texte natif + texte lu dans les images) |
| Analyser (Gemini, appel 1) | 0,631 s | propose `invoice`, `electricity` |
| Valider | 0,000 s | valide |
| Normaliser (Gemini, appel 2) | 5,860 s | ramenés : aucun |
| Nommer | 0,000 s | `2026 11 14 Renaud invoice electricity.pdf` ; mots-clés appris : electricity |
| Publier | 0,001 s | publié |

<details><summary>Texte envoyé à Gemini (retours à la ligne de l’OCR regroupés)</summary>

```text
sample_electricity
Fictional electricity supplier
INVOICE
No. SE-2026-0042
Invoice date
14 November 2026
Billing period
14 September to 13 November 2026
Customer ref.
EX-000-042
Plan
Peak / off-peak, 6 kVA
Renaud
12 Lightbulb Street
00000 Sampletown
Hello Renaud,
Here is your electricity invoice. You used 698 kWh over the billing period.
Item
Quantity
Unit price
Amount
Electricity, peak hours
412 kWh
€0.2000
€82.40
Electricity, off-peak hours
286 kWh
€0.1500
€42.90
Standing charge
2 months
€15.00
€30.00
Subtotal
€155.30
VAT 20%
€31.06
Total due
€186.36
Please pay by 5 December 2026
Your meter reading
Fictional document created to demonstrate SenseDoc AI. No commercial or accounting value. Usage over one year (kWh)
METER No. 7042-118
Peak hours
24730 kWh
760
ee
Off-peak hours
480
AAO y
Maximum power
Nov-Jan
Jan-Mar
Mar-May
May-Jul
Jul-Sep
Sep-Nov
5.8 kVA
ee
:
Note: Renaud, check the water heater,
@ Technician reading
it also runs during peak hours.
```

</details>

### `scan_0043.pdf`

| Étape | Durée | Ce qui s'est passé |
|---|---|---|
| Extraire | 0,001 s | 1 page(s), 0 caractères natifs |
| OCR | 1,418 s | 805 caractères au total (texte natif + texte lu dans les images) |
| Analyser (Gemini, appel 1) | 4,708 s | propose `invoice`, `car`, `repair`, `maintenance` |
| Valider | 0,000 s | valide |
| Normaliser (Gemini, appel 2) | 6,234 s | ramenés : aucun |
| Nommer | 0,000 s | `2026 12 03 Paul invoice car repair maintenance.pdf` ; mots-clés appris : car, repair, maintenance |
| Publier | 0,001 s | publié |

<details><summary>Texte envoyé à Gemini (retours à la ligne de l’OCR regroupés)</summary>

```text
sample_garage
INVOICE
Fictional car repair shop
No. SG-2026-0043
eS
Date:
3 December 2026
Paul
Vehicle: city car, XX-000-XX
8 Crankshaft Road
Mileage: 68,420 km
00000 Sampletown
Hello Paul, here are the details of your car service.
Item
Quantity
Unit price
Amount
Oil and filter change
Al
€89.00
€89.00
Front brake pads
il
€74.00
€74.00
Summer tyre 195/55 R16
2
€68.50
€137.00
Labour (hours)
5
€60.00
€90.00
Subtotal
€390.00
VAT 20%
€78.00
Paid by card
Total
€468.00
Vehicle check
Front brakes
Replaced
Rear brakes
60% worn, keep an eye on them
Battery
Good condition
Front tyres
Replaced
Workshop note: Paul, replace the timing belt
before 80,000 km.
Fictional document created to demonstrate SenseDoc Al. No commercial or accounting value.
```

</details>

### `scan_0044.pdf`

| Étape | Durée | Ce qui s'est passé |
|---|---|---|
| Extraire | 0,002 s | 1 page(s), 608 caractères natifs |
| OCR | 0,684 s | 924 caractères au total (texte natif + texte lu dans les images) |
| Analyser (Gemini, appel 1) | 5,007 s | propose `invoice`, `hotel`, `stay`, `restaurant` |
| Valider | 0,000 s | valide |
| Normaliser (Gemini, appel 2) | 6,384 s | ramenés : aucun |
| Nommer | 0,000 s | `2026 12 20 Renaud invoice hotel stay restaurant.pdf` ; mots-clés appris : stay, restaurant |
| Publier | 0,001 s | publié |

<details><summary>Texte envoyé à Gemini (retours à la ligne de l’OCR regroupés)</summary>

```text
sample_hotel
Fictional seaside hotel
INVOICE
No. SH-2026-0044
Invoice date
20 December 2026
Stay
18 to 20 December 2026
Booking ref.
EX-000-044
Room
214, sea view
Renaud
12 Lightbulb Street
00000 Sampletown
Hello Renaud,
Here is the invoice for your two-night stay with breakfast.
Item
Quantity
Unit price
Amount
Double room
2 nights
€110.00
€220.00
Breakfast
2
€12.50
€25.00
Restaurant, see receipt
1
€55.00
€55.00
Subtotal
€300.00
VAT 10%
€30.00
Total due
€330.00
Paid by card
Restaurant receipt and front desk note
Fictional document created to demonstrate SenseDoc AI. No commercial or accounting value. sample_hotel RESTAURANT
Table 7 - Room 214
Mushroom risotto
18.00
Front desk note:
Grilled sea bass
24.00
Renaud left his umbrella
Sparkling
water
5.00
:
eee
in room 214.
Lemon tart
8.00
SEES
ee ee
Kept at reception
TOTAL EUR
55.00
until 31 January.
Charged to the room
Thank you, Renaud!
```

</details>

### `scan_0045.pdf`

| Étape | Durée | Ce qui s'est passé |
|---|---|---|
| Extraire | 0,002 s | 1 page(s), 589 caractères natifs |
| OCR | 0,564 s | 858 caractères au total (texte natif + texte lu dans les images) |
| Analyser (Gemini, appel 1) | 5,263 s | propose `invoice`, `bicycle`, `repair`, `service` |
| Valider | 0,000 s | valide |
| Normaliser (Gemini, appel 2) | 5,728 s | ramenés : service → maintenance |
| Nommer | 0,000 s | `2026 12 22 invoice bicycle repair maintenance.pdf` ; mots-clés appris : bicycle |
| Publier | 0,001 s | publié |

<details><summary>Texte envoyé à Gemini (retours à la ligne de l’OCR regroupés)</summary>

```text
sample_bikeshop
Fictional bicycle shop
INVOICE
No. SB-2026-0045
Invoice date
2026-12-22
Service
Electric bike repair
Customer ref.
EX-000-045
Collected
22 December 2026
John
27 Pedal Lane
00000 Sampletown
Hello John,
Here is the invoice for the repair of your electric bike.
Item
Quantity
Unit price
Amount
Brake pads, pair
2
€18.00
€36.00
Chain replacement
1
€34.00
€34.00
Labour
1.5 hours
€40.00
€60.00
Subtotal
€130.00
VAT 20%
€26.00
Total due
€156.00
Paid by card
Workshop tag and mechanic note
Fictional document created to demonstrate SenseDoc AI. No commercial or accounting value. WORKSHOP TAG No. 318
Bike
City bike, blue
:
Mechanic note:
Frame number
XB-000-318
:
John, the rear light
Battery eal
ee
is loose. Bring it back
Distance
2,340 km
and we will fix it
Tyre pressure
4.5 bar
free of charge.
Next service
June 2027
```

</details>

## Le dictionnaire qui apprend

Parti de 2 mots-clés, il en compte 9 à la fin : `invoice`, `hotel`, puis `electricity`, `car`, `repair`, `maintenance`, `stay`, `restaurant`, `bicycle`.

L'effet se voit sur `scan_0045.pdf` : Gemini propose `service`, et la normalisation le remplace par `maintenance`, appris deux PDF plus tôt sur la facture du garage.

## Vérifications

| PDF | Expression cherchée | Trouvée dans l'original | Trouvée dans la sortie | Rendu visuel identique |
|---|---|---|---|---|
| `scan_0042.pdf` | water heater | non | oui | oui |
| `scan_0043.pdf` | timing belt | non | oui | oui |
| `scan_0044.pdf` | umbrella | non | oui | oui |
| `scan_0045.pdf` | loose | non | oui | oui |

- Les quatre originaux sont intacts (mêmes empreintes SHA-256 avant et après).
- Deuxième lancement : aucun PDF retraité, aucun appel Gemini. Traitement terminé. Échecs : 0. Appels Gemini : 0. Refus de quota : 0. Durée : 0.0 s.

## Limites observées

- **John n'apparaît pas** dans le nom de `scan_0045.pdf` : il n'est pas dans `names.mini-sample.toml`. C'est le comportement voulu, la liste est fermée.
- **L'OCR fait des erreurs.** Sur `scan_0043.pdf`, `1.5` heure devient `5` et `1` devient `Al` ou `il`. Sur `scan_0042.pdf`, le relevé heures creuses `18188 kWh` n'est pas lu ; sur `scan_0045.pdf`, « Battery health 91% » est illisible. Aucun effet sur les noms, mais la recherche dans ces PDF en souffre.
- **`car` et `repair` sont deux mots-clés séparés**, alors que le prompt autorise deux mots (`car repair`).
- **`stay` apporte peu** à côté de `hotel`.
- **Un seul essai** : les réponses de Gemini peuvent varier, et l'ordre des PDF compte puisque le dictionnaire grandit en cours de route.

## Annexe : prompt d'analyse

```text
Reply only with a JSON object containing the following field(s): keywords.
"keywords": a list of one to five distinct keywords in English, from most to least important.
Start with the type of document, then what it is about (the service or product concerned).
Each keyword is short (one or two words), singular and lowercase.
Do not use names of people or companies, addresses, dates, amounts or reference numbers.
Ignore watermarks and footer notices.
Document:
<texte du PDF>
```

## Annexe : prompt de normalisation de `scan_0045.pdf`

```text
Reply only with a JSON object {"keywords": [...]}.
Keywords proposed for a document, in order: ["invoice", "bicycle", "repair", "service"]
For each one, if the list below contains a keyword or synonym with the same meaning, replace it with that keyword, written exactly as in the list; otherwise keep it unchanged.
Return the same number of keywords, in the same order.
List:
- invoice
- hotel
- electricity
- car
- repair
- maintenance
- stay
- restaurant
```

Réponse :

```json
{
  "keywords": [
    "invoice",
    "bicycle",
    "repair",
    "maintenance"
  ]
}
```

## Annexe : journal complet du premier lancement

<details><summary>sensedoc.log</summary>

```text
2026-12-28 08:16:35,684 INFO scan_0042.pdf | 274cc009 | Vérifier le nom | début
2026-12-28 08:16:35,684 INFO scan_0042.pdf | 274cc009 | Vérifier le nom | fin | 0.000 s | à traiter
2026-12-28 08:16:35,685 INFO scan_0042.pdf | 274cc009 | Extraire | début
2026-12-28 08:16:35,687 INFO scan_0042.pdf | 274cc009 | Extraire | fin | 0.002 s | 1 page(s), 698 caractères natifs
2026-12-28 08:16:35,687 INFO scan_0042.pdf | 274cc009 | OCR | début
2026-12-28 08:16:36,259 INFO scan_0042.pdf | 274cc009 | OCR | fin | 0.572 s | 983 caractères
2026-12-28 08:16:36,260 INFO scan_0042.pdf | 274cc009 | Analyser | début
2026-12-28 08:16:36,890 INFO scan_0042.pdf | 274cc009 | Analyser | morceau 1/1 | réponse reçue
2026-12-28 08:16:36,890 INFO scan_0042.pdf | 274cc009 | Analyser | fin | 0.631 s | réponse reçue
2026-12-28 08:16:36,891 INFO scan_0042.pdf | 274cc009 | Recomposer | début
2026-12-28 08:16:36,891 INFO scan_0042.pdf | 274cc009 | Recomposer | fin | 0.000 s | un seul morceau
2026-12-28 08:16:36,891 INFO scan_0042.pdf | 274cc009 | Valider | début
2026-12-28 08:16:36,891 INFO scan_0042.pdf | 274cc009 | Valider | fin | 0.000 s | valide
2026-12-28 08:16:36,891 INFO scan_0042.pdf | 274cc009 | Normaliser | début
2026-12-28 08:16:42,752 INFO scan_0042.pdf | 274cc009 | Normaliser | fin | 5.860 s | ramenés : aucun
2026-12-28 08:16:42,752 INFO scan_0042.pdf | 274cc009 | Nommer | début
2026-12-28 08:16:42,753 INFO scan_0042.pdf | 274cc009 | Nommer | fin | 0.000 s | 2026 11 14 Renaud invoice electricity.pdf ; nouveaux mots-clés : electricity
2026-12-28 08:16:42,753 INFO scan_0042.pdf | 274cc009 | Temporiser | début | 0 s avant 2026 11 14 Renaud invoice electricity.pdf
2026-12-28 08:16:42,753 INFO scan_0042.pdf | 274cc009 | Temporiser | fin | 0.000 s | 0 s écoulées avant 2026 11 14 Renaud invoice electricity.pdf
2026-12-28 08:16:42,753 INFO scan_0042.pdf | 274cc009 | Publier | début
2026-12-28 08:16:42,754 INFO scan_0042.pdf | 274cc009 | Publier | fin | 0.001 s | publié
2026-12-28 08:16:42,755 INFO scan_0042.pdf | 274cc009 | Clore | début
2026-12-28 08:16:42,755 INFO scan_0042.pdf | 274cc009 | Clore | fin | 0.000 s | publié : 2026 11 14 Renaud invoice electricity.pdf
2026-12-28 08:16:42,756 INFO scan_0043.pdf | f55be100 | Vérifier le nom | début
2026-12-28 08:16:42,756 INFO scan_0043.pdf | f55be100 | Vérifier le nom | fin | 0.000 s | à traiter
2026-12-28 08:16:42,756 INFO scan_0043.pdf | f55be100 | Extraire | début
2026-12-28 08:16:42,757 INFO scan_0043.pdf | f55be100 | Extraire | fin | 0.001 s | 1 page(s), 0 caractères natifs
2026-12-28 08:16:42,758 INFO scan_0043.pdf | f55be100 | OCR | début
2026-12-28 08:16:44,176 INFO scan_0043.pdf | f55be100 | OCR | fin | 1.418 s | 805 caractères
2026-12-28 08:16:44,177 INFO scan_0043.pdf | f55be100 | Analyser | début
2026-12-28 08:16:48,885 INFO scan_0043.pdf | f55be100 | Analyser | morceau 1/1 | réponse reçue
2026-12-28 08:16:48,885 INFO scan_0043.pdf | f55be100 | Analyser | fin | 4.708 s | réponse reçue
2026-12-28 08:16:48,886 INFO scan_0043.pdf | f55be100 | Recomposer | début
2026-12-28 08:16:48,886 INFO scan_0043.pdf | f55be100 | Recomposer | fin | 0.000 s | un seul morceau
2026-12-28 08:16:48,886 INFO scan_0043.pdf | f55be100 | Valider | début
2026-12-28 08:16:48,886 INFO scan_0043.pdf | f55be100 | Valider | fin | 0.000 s | valide
2026-12-28 08:16:48,886 INFO scan_0043.pdf | f55be100 | Normaliser | début
2026-12-28 08:16:55,120 INFO scan_0043.pdf | f55be100 | Normaliser | fin | 6.234 s | ramenés : aucun
2026-12-28 08:16:55,121 INFO scan_0043.pdf | f55be100 | Nommer | début
2026-12-28 08:16:55,121 INFO scan_0043.pdf | f55be100 | Nommer | fin | 0.000 s | 2026 12 03 Paul invoice car repair maintenance.pdf ; nouveaux mots-clés : car, repair, maintenance
2026-12-28 08:16:55,121 INFO scan_0043.pdf | f55be100 | Temporiser | début | 0 s avant 2026 12 03 Paul invoice car repair maintenance.pdf
2026-12-28 08:16:55,122 INFO scan_0043.pdf | f55be100 | Temporiser | fin | 0.000 s | 0 s écoulées avant 2026 12 03 Paul invoice car repair maintenance.pdf
2026-12-28 08:16:55,122 INFO scan_0043.pdf | f55be100 | Publier | début
2026-12-28 08:16:55,123 INFO scan_0043.pdf | f55be100 | Publier | fin | 0.001 s | publié
2026-12-28 08:16:55,124 INFO scan_0043.pdf | f55be100 | Clore | début
2026-12-28 08:16:55,124 INFO scan_0043.pdf | f55be100 | Clore | fin | 0.000 s | publié : 2026 12 03 Paul invoice car repair maintenance.pdf
2026-12-28 08:16:55,124 INFO scan_0044.pdf | bda8064f | Vérifier le nom | début
2026-12-28 08:16:55,125 INFO scan_0044.pdf | bda8064f | Vérifier le nom | fin | 0.000 s | à traiter
2026-12-28 08:16:55,125 INFO scan_0044.pdf | bda8064f | Extraire | début
2026-12-28 08:16:55,127 INFO scan_0044.pdf | bda8064f | Extraire | fin | 0.002 s | 1 page(s), 608 caractères natifs
2026-12-28 08:16:55,127 INFO scan_0044.pdf | bda8064f | OCR | début
2026-12-28 08:16:55,811 INFO scan_0044.pdf | bda8064f | OCR | fin | 0.684 s | 924 caractères
2026-12-28 08:16:55,812 INFO scan_0044.pdf | bda8064f | Analyser | début
2026-12-28 08:17:00,819 INFO scan_0044.pdf | bda8064f | Analyser | morceau 1/1 | réponse reçue
2026-12-28 08:17:00,819 INFO scan_0044.pdf | bda8064f | Analyser | fin | 5.007 s | réponse reçue
2026-12-28 08:17:00,820 INFO scan_0044.pdf | bda8064f | Recomposer | début
2026-12-28 08:17:00,820 INFO scan_0044.pdf | bda8064f | Recomposer | fin | 0.000 s | un seul morceau
2026-12-28 08:17:00,820 INFO scan_0044.pdf | bda8064f | Valider | début
2026-12-28 08:17:00,820 INFO scan_0044.pdf | bda8064f | Valider | fin | 0.000 s | valide
2026-12-28 08:17:00,820 INFO scan_0044.pdf | bda8064f | Normaliser | début
2026-12-28 08:17:07,204 INFO scan_0044.pdf | bda8064f | Normaliser | fin | 6.384 s | ramenés : aucun
2026-12-28 08:17:07,205 INFO scan_0044.pdf | bda8064f | Nommer | début
2026-12-28 08:17:07,205 INFO scan_0044.pdf | bda8064f | Nommer | fin | 0.000 s | 2026 12 20 Renaud invoice hotel stay restaurant.pdf ; nouveaux mots-clés : stay, restaurant
2026-12-28 08:17:07,206 INFO scan_0044.pdf | bda8064f | Temporiser | début | 0 s avant 2026 12 20 Renaud invoice hotel stay restaurant.pdf
2026-12-28 08:17:07,206 INFO scan_0044.pdf | bda8064f | Temporiser | fin | 0.000 s | 0 s écoulées avant 2026 12 20 Renaud invoice hotel stay restaurant.pdf
2026-12-28 08:17:07,206 INFO scan_0044.pdf | bda8064f | Publier | début
2026-12-28 08:17:07,207 INFO scan_0044.pdf | bda8064f | Publier | fin | 0.001 s | publié
2026-12-28 08:17:07,208 INFO scan_0044.pdf | bda8064f | Clore | début
2026-12-28 08:17:07,208 INFO scan_0044.pdf | bda8064f | Clore | fin | 0.000 s | publié : 2026 12 20 Renaud invoice hotel stay restaurant.pdf
2026-12-28 08:17:07,209 INFO scan_0045.pdf | b1828faf | Vérifier le nom | début
2026-12-28 08:17:07,209 INFO scan_0045.pdf | b1828faf | Vérifier le nom | fin | 0.000 s | à traiter
2026-12-28 08:17:07,209 INFO scan_0045.pdf | b1828faf | Extraire | début
2026-12-28 08:17:07,211 INFO scan_0045.pdf | b1828faf | Extraire | fin | 0.002 s | 1 page(s), 589 caractères natifs
2026-12-28 08:17:07,211 INFO scan_0045.pdf | b1828faf | OCR | début
2026-12-28 08:17:07,775 INFO scan_0045.pdf | b1828faf | OCR | fin | 0.564 s | 858 caractères
2026-12-28 08:17:07,776 INFO scan_0045.pdf | b1828faf | Analyser | début
2026-12-28 08:17:13,039 INFO scan_0045.pdf | b1828faf | Analyser | morceau 1/1 | réponse reçue
2026-12-28 08:17:13,039 INFO scan_0045.pdf | b1828faf | Analyser | fin | 5.263 s | réponse reçue
2026-12-28 08:17:13,039 INFO scan_0045.pdf | b1828faf | Recomposer | début
2026-12-28 08:17:13,039 INFO scan_0045.pdf | b1828faf | Recomposer | fin | 0.000 s | un seul morceau
2026-12-28 08:17:13,040 INFO scan_0045.pdf | b1828faf | Valider | début
2026-12-28 08:17:13,040 INFO scan_0045.pdf | b1828faf | Valider | fin | 0.000 s | valide
2026-12-28 08:17:13,040 INFO scan_0045.pdf | b1828faf | Normaliser | début
2026-12-28 08:17:18,768 INFO scan_0045.pdf | b1828faf | Normaliser | fin | 5.728 s | ramenés : service → maintenance
2026-12-28 08:17:18,768 INFO scan_0045.pdf | b1828faf | Nommer | début
2026-12-28 08:17:18,769 INFO scan_0045.pdf | b1828faf | Nommer | fin | 0.000 s | 2026 12 22 invoice bicycle repair maintenance.pdf ; nouveaux mots-clés : bicycle
2026-12-28 08:17:18,769 INFO scan_0045.pdf | b1828faf | Temporiser | début | 0 s avant 2026 12 22 invoice bicycle repair maintenance.pdf
2026-12-28 08:17:18,769 INFO scan_0045.pdf | b1828faf | Temporiser | fin | 0.000 s | 0 s écoulées avant 2026 12 22 invoice bicycle repair maintenance.pdf
2026-12-28 08:17:18,769 INFO scan_0045.pdf | b1828faf | Publier | début
2026-12-28 08:17:18,771 INFO scan_0045.pdf | b1828faf | Publier | fin | 0.001 s | publié
2026-12-28 08:17:18,771 INFO scan_0045.pdf | b1828faf | Clore | début
2026-12-28 08:17:18,771 INFO scan_0045.pdf | b1828faf | Clore | fin | 0.000 s | publié : 2026 12 22 invoice bicycle repair maintenance.pdf
2026-12-28 08:17:18,771 INFO bilan | Échecs : 0. Appels Gemini : 8. Refus de quota : 0. Durée : 43.1 s.
```

</details>
