# Goodbye scan_0042.pdf : mes PDF se renomment tout seuls, avec LangGraph & Gemini AI

28 décembre 2026 · Renaud Harduin · [English version](Goodbye-scan-0042-my-PDFs-now-rename-themselves-with-LangGraph-and-Gemini-AI.md)

## Le besoin : retrouver un PDF rien qu’à son nom

Je reçois beaucoup de PDF : des factures, des documents scannés, etc. Le jour où j’en cherche un, je tombe sur une liste de `scan_0042.pdf`, `scan_0043.pdf`, `scan_0044.pdf`. Il faut les ouvrir un par un.

Mon besoin était simple : retrouver mes PDF facilement, ne serait-ce que par leur nom. C’est de là qu’est né SenseDoc AI.

| Avant | Après |
| --- | --- |
| `scan_0042.pdf` | `2026 11 14 Renaud invoice electricity.pdf` |

Tout est dans le nom : la date de la facture, la personne concernée, puis les mots-clés, du plus au moins important. Le texte des images devient aussi cherchable : une recherche de « water heater » retrouve désormais cette facture d’électricité, alors que ces mots ne figuraient que dans une image.

Voici le résultat, vu dans l’Explorateur Windows, sur les quatre factures de mon mini-sample. Ce sont des données fictives, que j’ai générées par IA pour la démonstration.

| Avant | Après |
| --- | --- |
| ![Explorateur Windows : scan_0042.pdf à scan_0045.pdf](images/windows-avant.png) | ![Explorateur Windows : les quatre factures renommées par date, prénom et mots-clés](images/windows-apres.png) |

J’avais une seconde motivation : explorer les moteurs d’IA agentique. J’ai donc construit l’outil avec LangGraph, plutôt qu’avec un simple script.

## LangGraph : des nœuds, des arêtes et un état partagé

[LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) sert à orchestrer un traitement sous forme de graphe. Il combine dans un même graphe des étapes codées à la main et des étapes confiées à un modèle d’IA. Trois notions suffisent pour démarrer :

- **L’état** : les données qui circulent d’une étape à l’autre.
- **Les nœuds** : des fonctions Python. Chacune lit l’état et renvoie seulement ce qu’elle y ajoute ou modifie.
- **Les arêtes** : l’ordre des étapes, avec des conditions si besoin.

### Un exemple simple

Cet exemple est adapté d’un [exemple de la documentation LangGraph](https://docs.langchain.com/oss/python/langgraph/workflows-agents). Le modèle écrit une blague, une fonction Python cherche une chute, et le modèle améliore le texte s’il n’y en a pas. La fonction `llm` représente l’appel au modèle de votre choix.

![Graphe de l’exemple : ecrire, puis verifier ; sans chute, la blague passe par ameliorer avant la fin](images/exemple-langgraph.png)

Le même graphe, en Python :

```python
from typing import TypedDict
from langgraph.graph import END, START, StateGraph

class State(TypedDict, total=False):
    sujet: str
    blague: str

def ecrire(state: State) -> dict:
    return {"blague": llm(f"Écris une blague courte sur : {state['sujet']}")}

def verifier(state: State) -> str:
    return "ok" if "?" in state["blague"] or "!" in state["blague"] else "à revoir"

def ameliorer(state: State) -> dict:
    return {"blague": llm(f"Ajoute une chute à cette blague : {state['blague']}")}

graphe = StateGraph(State)
graphe.add_node("ecrire", ecrire)
graphe.add_node("ameliorer", ameliorer)
graphe.add_edge(START, "ecrire")
graphe.add_conditional_edges("ecrire", verifier, {"ok": END, "à revoir": "ameliorer"})
graphe.add_edge("ameliorer", END)

app = graphe.compile()
for etape in app.stream({"sujet": "les factures"}):
    print(etape)
```

Tout y est déjà : deux nœuds qui appellent l’IA, une décision prise par du code ordinaire, et un état qui passe de l’un à l’autre. `app.stream` affiche ce que chaque nœud a produit.

### Face aux autres outils

La différence tient surtout à la façon de décrire le travail : un graphe, des événements ou une équipe d’agents.

| Outil | Approche | Quand y penser |
| --- | --- | --- |
| [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) | Graphe explicite : nœuds, arêtes, état | Garder la main sur chaque étape |
| [CrewAI](https://docs.crewai.com/en/introduction) | Équipes d’agents autonomes (Crews), pilotées par des Flows | Répartir un travail ouvert entre plusieurs rôles |
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | Peu d’abstractions : agents, délégation, garde-fous | Construire vite un assistant doté d’outils |
| [LlamaIndex Workflows](https://developers.llamaindex.ai/python/llamaagents/workflows/) | Étapes déclenchées par des événements | Interroger ses documents (RAG) |
| [Microsoft Agent Framework](https://learn.microsoft.com/en-us/agent-framework/overview/) | Agents et workflows en graphe ; successeur d’AutoGen et de Semantic Kernel | Travailler en .NET ou dans l’écosystème Microsoft |

La dernière colonne est ma lecture, d’après leur documentation : je n’ai pratiqué que LangGraph sur ce projet. Son approche me convenait, car mes étapes sont connues.

SenseDoc AI n’est pas un agent autonome qui décide librement de ses actions. C’est un *workflow* déterministe dans lequel certaines étapes sont confiées à un LLM. C’est justement cette combinaison qui m’intéressait : conserver le contrôle du processus tout en utilisant l’IA là où les règles classiques atteignent leurs limites.

## SenseDoc AI : douze nœuds, dont quatre qui parlent à Gemini

Chaque PDF traverse le même graphe. La plupart des nœuds sont du code ordinaire ; seuls quatre font appel à l’IA.

![Les douze nœuds de SenseDoc AI ; Analyser, Recomposer, Corriger et Normaliser peuvent appeler Gemini](images/graphe-sensedoc.png)

Pour un document courant, deux appels suffisent : **Analyser** lit le texte et propose des mots-clés, puis **Normaliser** les rapproche du dictionnaire. **Recomposer** n’appelle Gemini que pour un texte très long, découpé en morceaux. **Corriger** n’intervient que si la réponse est inexploitable.

La date et les prénoms ne dépendent pas de Gemini. Du code Python les cherche dans le texte, les prénoms à partir d’une liste que je tiens moi-même.

### Les nœuds, un par un

Le code ci-dessous est volontairement simplifié : il montre la logique, pas la gestion des erreurs ni tous les réglages. Les fonctions comme `gemini`, `lire_les_images` ou `trouver_la_date` cachent les détails techniques. Le [code complet](https://github.com/renaudharduin/sense-doc-ai/blob/main/src/sensedoc/graph.py) est dans le dépôt.

Tout part de l’état, la fiche que les nœuds se transmettent et complètent :

```python
class Etat(TypedDict, total=False):
    fichier: Path             # le PDF de départ
    deja_traite: bool
    pdf: Any                  # le document ouvert
    texte: str
    propositions: list        # une liste de mots-clés par morceau de texte
    mots_cles: list[str]
    valide: bool
    corrige: bool
    nom: str                  # le nouveau nom
```

**1. Vérifier le nom.** Un fichier dont le nom commence déjà par une date n’a pas besoin d’être traité.

```python
def verifier_nom(etat):
    return {"deja_traite": commence_par_une_date(etat["fichier"].name)}
```

**2. Extraire.** Le nœud ouvre le PDF et récupère le texte déjà présent.

```python
def extraire(etat):
    pdf = pymupdf.open(etat["fichier"])
    return {"pdf": pdf, "texte": "\n".join(page.get_text() for page in pdf)}
```

**3. OCR.** Tesseract lit le texte des images, qui s’ajoute au précédent.

```python
def ocr(etat):
    return {"texte": etat["texte"] + lire_les_images(etat["pdf"])}
```

**4. Analyser, avec Gemini.** Gemini propose des mots-clés à partir du seul document. Un texte très long est découpé, avec un appel par morceau.

```python
def analyser(etat):
    morceaux = decouper(etat["texte"])
    return {"propositions": [gemini(PROMPT_ANALYSE, morceau) for morceau in morceaux]}
```

**5. Recomposer, avec Gemini si besoin.** Avec un seul morceau, il n’y a rien à faire. Sinon, Gemini choisit les mots-clés qui représentent l’ensemble.

```python
def recomposer(etat):
    propositions = etat["propositions"]
    if len(propositions) == 1:
        return {"mots_cles": propositions[0]}
    return {"mots_cles": gemini(PROMPT_RECOMPOSITION, propositions)}
```

**6. Valider.** Du code ordinaire contrôle la réponse de l’IA : il faut de un à cinq mots-clés.

```python
def valider(etat):
    return {"valide": 1 <= len(etat["mots_cles"]) <= 5}
```

**7. Corriger, avec Gemini.** Si la réponse est inexploitable, on repose la question une seule fois. `corrige` garde la trace de cet essai.

```python
def corriger(etat):
    return {"mots_cles": gemini(PROMPT_ANALYSE, etat["texte"]), "corrige": True}
```

**8. Normaliser, avec Gemini.** Gemini rapproche les mots-clés du dictionnaire, sans revoir le document. Un remplacement n’est accepté que s’il existe vraiment dans le dictionnaire.

```python
def normaliser(etat):
    proposes = etat["mots_cles"]
    ramenes = gemini(PROMPT_NORMALISATION, {"proposés": proposes, "connus": dictionnaire})
    return {"mots_cles": [
        ramene if ramene in dictionnaire else propose
        for propose, ramene in zip(proposes, ramenes)
    ]}
```

**9. Nommer.** Le code cherche la date et les prénoms dans le texte, puis assemble le nom.

```python
def nommer(etat):
    texte = etat["texte"]
    elements = [trouver_la_date(texte), *trouver_les_prenoms(texte), *etat["mots_cles"]]
    return {"nom": " ".join(elements) + ".pdf"}
```

**10. Temporiser.** Une pause facultative avant d’écrire le fichier. Le nœud n’ajoute rien à l’état.

```python
def temporiser(etat):
    time.sleep(DELAI)
    return {}
```

**11. Publier.** Le PDF est enregistré sous son nouveau nom, et les mots-clés inconnus rejoignent le dictionnaire.

```python
def publier(etat):
    etat["pdf"].save(DOSSIER_SORTIE / etat["nom"])
    dictionnaire.extend(mot for mot in etat["mots_cles"] if mot not in dictionnaire)
    return {}
```

**12. Clore.** Le dernier nœud ferme le document et note le résultat, même si le PDF a été ignoré.

```python
def clore(etat):
    if "pdf" in etat:
        etat["pdf"].close()
    print(etat["fichier"].name, "→", etat.get("nom", "ignoré ou en échec"))
    return {}
```

### L’assemblage

Les nœuds ne se connaissent pas entre eux : c’est le graphe qui les relie. On les déclare d’abord :

```python
graphe = StateGraph(Etat)
for noeud in [verifier_nom, extraire, ocr, analyser, recomposer, valider,
              corriger, normaliser, nommer, temporiser, publier, clore]:
    graphe.add_node(noeud.__name__, noeud)
```

On trace ensuite les chemins qui ne changent jamais :

```python
graphe.add_edge(START, "verifier_nom")
graphe.add_edge("extraire", "ocr")
graphe.add_edge("ocr", "analyser")
graphe.add_edge("analyser", "recomposer")
graphe.add_edge("recomposer", "valider")
graphe.add_edge("corriger", "valider")       # la boucle : on contrôle à nouveau
graphe.add_edge("normaliser", "nommer")
graphe.add_edge("nommer", "temporiser")
graphe.add_edge("temporiser", "publier")
graphe.add_edge("publier", "clore")
graphe.add_edge("clore", END)
```

Restent les deux décisions. Une fonction lit l’état et renvoie le nom du nœud suivant :

```python
def apres_verification(etat):
    return "clore" if etat["deja_traite"] else "extraire"

def apres_validation(etat):
    if etat["valide"]:
        return "normaliser"
    return "clore" if etat.get("corrige") else "corriger"

graphe.add_conditional_edges("verifier_nom", apres_verification, ["clore", "extraire"])
graphe.add_conditional_edges("valider", apres_validation, ["normaliser", "corriger", "clore"])
```

Il ne reste qu’à compiler le graphe et à lui confier un PDF :

```python
app = graphe.compile()
app.invoke({"fichier": Path("sample/scan_0042.pdf")})
```

C’est là que LangGraph m’a paru le plus parlant : chaque nœud reste court, et toute la logique du parcours se lit au même endroit. Dans la vraie version, une erreur dans n’importe quel nœud mène aussi à **Clore**, ce qui évite qu’un PDF abîmé bloque les suivants.

### Le trajet de `scan_0042.pdf`

Voici ce que les nœuds utiles ont produit sur cette facture d’électricité fictive, avec `gemini-2.5-flash` et un dictionnaire de départ réduit à `invoice` et `hotel` :

![Animation : scan_0042.pdf traverse le graphe et devient 2026 11 14 Renaud invoice electricity.pdf](images/trajet-scan-0042.gif)

| Nœud | Résultat |
| --- | --- |
| Extraire | 1 page, 698 caractères natifs |
| OCR | 983 caractères, avec le texte lu dans l’image |
| **Analyser** (Gemini) | `invoice`, `electricity` |
| Valider | Réponse valide |
| **Normaliser** (Gemini) | `invoice` est déjà connu, `electricity` est nouveau |
| Nommer | `2026 11 14 Renaud invoice electricity.pdf` |
| Publier | PDF créé, `electricity` ajouté au dictionnaire |

Chaque nœud écrit aussi son début, sa durée et son résultat dans un journal. Si un nom me surprend, je vois quelle étape l’a produit (extrait allégé) :

```text
scan_0042.pdf | OCR | fin | 0.572 s | 983 caractères
scan_0042.pdf | Analyser | fin | 0.631 s | réponse reçue
scan_0042.pdf | Valider | fin | 0.000 s | valide
scan_0042.pdf | Normaliser | fin | 5.860 s | ramenés : aucun
```

Les 5,9 secondes de Normaliser viennent surtout d’une pause volontaire : j’impose 6 secondes entre deux appels pour ménager le quota de Gemini.

## Retour d’expérience : si je lui dis quoi chercher, il le trouve

Ma découverte la plus utile est venue d’un essai raté : j’avais donné tout de suite à Gemini ma liste de mots-clés avec le document. L’idée paraissait logique : une recherche supervisée, pour obtenir toujours le même vocabulaire.

Le résultat était trompeur. Gemini trouvait ce que je lui disais de chercher, même quand cela n’avait rien à voir avec le document. Lors d’un essai, il n’a renvoyé que le mot-clé appris sur le PDF précédent. J’ai changé de modèle et reformulé le prompt : le biais est resté. Sans la liste, ses propositions décrivaient bien le contenu.

J’ai donc séparé le travail en deux temps :

1. **Chercher sans superviser.** Gemini voit le document, mais pas ma liste. Il décrit ce qu’il lit.
2. **Confronter au dictionnaire.** Gemini voit la liste et ses propres propositions, mais plus le document. Il remplace un mot par son équivalent connu, s’il existe.

Un mot sans équivalent n’est pas jeté : il rejoint le dictionnaire, qui s’enrichit au fil de l’eau. Le code vérifie aussi que ce second appel n’invente rien : un remplacement n’est accepté que s’il figure dans la liste.

### Ce que cela donne sur quatre factures

Parti de deux mots-clés, le dictionnaire en compte neuf après quatre PDF :

| PDF | Mots-clés proposés | Après comparaison | Mots appris |
| --- | --- | --- | --- |
| Électricité | invoice, electricity | inchangés | electricity |
| Garage | invoice, car, repair, maintenance | inchangés | car, repair, maintenance |
| Hôtel | invoice, hotel, stay, restaurant | inchangés | stay, restaurant |
| Vélo | invoice, bicycle, repair, service | **service → maintenance** | bicycle |

La dernière ligne montre l’intérêt de la méthode : `service` est devenu `maintenance`, un mot appris deux factures plus tôt. Une recherche de « maintenance » retrouve donc la facture du garage et celle du vélo.

Tout n’est pas parfait. `stay` n’apporte pas grand-chose à côté de `hotel`, et rien ne l’empêche d’entrer dans le dictionnaire. Je peux le relire et le nettoyer à la main : c’est un simple fichier texte.

## Essayer sur le mini-sample

Le dépôt contient quatre factures fictives, que j’ai générées par IA, et leur configuration : comptez moins d’une minute de traitement une fois l’outil installé.

Il faut Python 3.11 ou plus récent, Git, une [clé API Gemini](https://aistudio.google.com/apikey) et Tesseract avec la langue anglaise. Sous Windows, dans PowerShell :

```powershell
# 1. Installer Tesseract, s'il manque
winget install --id UB-Mannheim.TesseractOCR --exact

# 2. Récupérer et installer SenseDoc AI
git clone https://github.com/renaudharduin/sense-doc-ai
cd sense-doc-ai
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install .

# 3. Indiquer la clé Gemini et les données de Tesseract
$env:GEMINI_API_KEY = '<votre clé API Gemini>'
$env:TESSDATA_PREFIX = 'C:\Program Files\Tesseract-OCR\tessdata'

# 4. Lancer sur les quatre factures
.\.venv\Scripts\python.exe -m sensedoc.cli --config config.mini-sample.toml
```

La commande se termine par un bilan :

```text
Traitement terminé. Échecs : 0. Appels Gemini : 8. Refus de quota : 0. Durée : 43.2 s.
```

Les PDF renommés et le journal `sensedoc.log` sont dans `test-output/mini-sample`. Les originaux de `sample` ne changent pas.

Quatre fichiers pilotent l’essai :

| Fichier | Rôle |
| --- | --- |
| `config.mini-sample.toml` | Dossiers, langue de l’OCR, modèle Gemini |
| `names.mini-sample.toml` | Prénoms à repérer : Paul et Renaud |
| `keywords.mini-sample.toml` | Dictionnaire de départ : `invoice` et `hotel` |
| `prompts.mini-sample.toml` | Consignes envoyées à Gemini |

Un second lancement ignore les PDF déjà traités. Pour repartir de zéro, supprimez les résultats et rétablissez le dictionnaire :

```powershell
Remove-Item -Recurse test-output\mini-sample
git restore keywords.mini-sample.toml
```

### Vos noms seront un peu différents des miens

Gemini ne répond pas toujours la même chose. Voici deux essais avec les mêmes fichiers et les mêmes réglages :

| PDF | Premier essai | Second essai |
| --- | --- | --- |
| `scan_0042.pdf` | 2026 11 14 Renaud invoice electricity | 2026 11 14 Renaud invoice electricity utility energy bill |
| `scan_0043.pdf` | 2026 12 03 Paul invoice car repair maintenance | 2026 12 03 Paul invoice car repair service maintenance |
| `scan_0044.pdf` | 2026 12 20 Renaud invoice hotel stay restaurant | 2026 12 20 Renaud invoice hotel accommodation restaurant breakfast |
| `scan_0045.pdf` | 2026 12 22 invoice bicycle repair maintenance | 2026 12 22 invoice repair bicycle electricity workshop |

La date, le prénom et les mots-clés essentiels sont stables ; les mots secondaires varient. John n’apparaît pas sur la facture du vélo, car il n’est pas dans ma liste de prénoms.

Le second essai montre aussi une limite : pour le vélo électrique, la comparaison au dictionnaire a remplacé `electric` par `electricity`, appris sur la facture d’électricité. Travailler en deux temps réduit le biais, sans l’éliminer.

## Ce que j’en retiens

**Un petit projet peut rendre un vrai service au quotidien.** Je cherche un document par sa date, une personne ou un sujet, sans l’ouvrir.

**Cet outil est transposable à d’autres usages.** Il me rend service pour mes factures, mais le principe vaut aussi pour des contrats, des courriers ou des comptes rendus. L’essentiel de l’adaptation se fait dans de simples fichiers texte : les prénoms, le dictionnaire et les prompts.

**Ce n’est pas si difficile à mettre en œuvre.** Le code tient en un millier de lignes de Python. Le plus délicat n’a pas été de brancher l’IA, mais de comprendre ce qu’il ne fallait pas lui montrer.

**LangGraph est un peu surdimensionné ici, et je l’assume.** Un script aurait pu enchaîner ces étapes. Mais ce projet m’a montré concrètement à quoi sert LangGraph :

- enchaîner des nœuds et choisir le suivant selon le résultat ;
- faire passer les informations d’une étape à l’autre ;
- garder une trace de chaque étape, car tout passe par des nœuds bien délimités.

Au final, j’ai un produit qui tourne de manière autonome sur mon PC Windows. Installé comme service, il surveille un dossier et renomme les PDF qui y arrivent. Seule l’analyse sort du PC : le texte des documents est envoyé à l’API Gemini, un point à peser avant d’y déposer des documents sensibles.

Le code est disponible sur [GitHub](https://github.com/renaudharduin/sense-doc-ai), sous licence AGPL-3.0.
