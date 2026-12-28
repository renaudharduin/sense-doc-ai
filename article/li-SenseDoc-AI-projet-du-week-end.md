# Goodbye scan_0042.pdf : mes PDF se renomment tout seuls, avec LangGraph & Gemini AI

scan_0042.pdf. scan_0043.pdf. scan_0044.pdf.

Le jour où je cherche une facture, je dois les ouvrir une par une.

J'en ai fait un projet du week-end, avec deux objectifs : régler ce petit problème et comprendre enfin à quoi servent les moteurs d'IA agentique.

Le résultat s'appelle SenseDoc AI. Il lit chaque PDF, y compris le texte des images, puis le renomme :

scan_0042.pdf\
→ 2026 11 14 Renaud invoice electricity.pdf

| Avant | Après |
| --- | --- |
| ![Explorateur Windows : scan_0042.pdf à scan_0045.pdf](images/windows-avant.png) | ![Explorateur Windows : les quatre factures renommées par date, prénom et mots-clés](images/windows-apres.png) |

L'animation montre son trajet, étape par étape.

<img src="images/trajet-scan-0042.gif" alt="Animation : scan_0042.pdf traverse le graphe et devient 2026 11 14 Renaud invoice electricity.pdf" width="420">

Ma plus belle découverte est venue d'un essai raté.

Au départ, je donnais à Gemini le document et ma liste de mots-clés. Il trouvait ce que je lui disais de chercher, même sans rapport avec le document.

En cherchant pourquoi, j'ai compris une chose qui me servira bien au-delà de ce projet : la façon de poser la question oriente la réponse.

J'ai donc posé deux questions au lieu d'une :

1. Que dit ce document ? (sans lui montrer ma liste)
2. Ces mots ont-ils un équivalent dans ma liste ? (sans lui remontrer le document)

Depuis, les noms décrivent bien mieux le contenu. Et l'outil enrichit son vocabulaire au fil des PDF.

Ce que j'ai appris :

🔹 Partir d'un vrai irritant. Un problème que je connais bien, c'est un résultat que je sais juger.

🔹 Un essai raté est une piste. C'est lui qui m'a mené à la bonne méthode.

🔹 Bien utiliser l'IA, c'est aussi choisir ce qu'on ne lui montre pas.

🔹 L'IA n'a pas à tout faire. Sur 12 étapes, 4 peuvent appeler Gemini. Le reste est du code ordinaire.

🔹 Un outil surdimensionné peut être un bon professeur. Un script aurait suffi, mais LangGraph m'a appris à enchaîner des étapes, à partager un état et à garder une trace de tout.

Aujourd'hui, l'outil tourne tout seul sur mon PC et me rend service. Le principe est transposable à des contrats, des courriers ou des comptes rendus.

L'article complet :\
https://github.com/renaudharduin/sense-doc-ai/blob/main/article/Adieu-scan-0042-mes-PDF-se-renomment-tout-seuls-avec-LangGraph-et-Gemini-AI.md

Le code est dans le même dépôt, en libre accès.

(Les factures de la démo sont fictives, générées par IA.)

Et vous, quel essai raté vous a le plus appris ?

#IA #LangGraph #Python #Automatisation #ApprendreEnFaisant
