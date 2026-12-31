NEURA AI V4 — paquet source Windows
====================================

CONTENU
- neura_ai.py : application de bureau PySide6
- Création de projets Fabric (1.20.1, 1.21.1, 1.21.4)
- Connexion à un fournisseur IA compatible OpenAI Chat Completions
- Génération de fichiers Java/ressources dans le projet
- Compilation Gradle et copie du JAR dans le dossier du projet
- Script de fabrication de l'installateur Inno Setup

IMPORTANT
Ce paquet est le projet source de NEURA AI V4, pas un .exe Setup déjà compilé.
Il n'a pas été testé sur ton PC. Les versions Fabric/Gradle/API peuvent nécessiter des ajustements.
La compilation requiert un JDK compatible avec la version Minecraft et Gradle installé dans le PATH.
La compilation ne garantit pas que le mod fonctionne en jeu : il faut le tester dans Minecraft.
N'ouvre/compile que des projets dont tu connais la provenance.

INSTALLATION POUR LANCER EN MODE PYTHON
1. Installe Python 3.11 ou plus récent.
2. Ouvre PowerShell dans le dossier décompressé.
3. Lance :
   python -m pip install -r requirements.txt
   python neura_ai.py

CRÉER LE SETUP WINDOWS
1. Installe Inno Setup 6.
2. Ajoute le dossier contenant ISCC.exe au PATH.
3. Dans PowerShell, exécute :
   Set-ExecutionPolicy -Scope Process Bypass
   .\build_release.ps1
4. Le résultat attendu est dist\NEURA_AI_Setup.exe.

CONFIGURATION IA
Dans l'onglet Paramètres, saisis l'URL Chat Completions, le nom du modèle et une clé API fournie par ton fournisseur. La clé est stockée localement dans %APPDATA%\NEURA AI\config.json. Ne la partage jamais. Certains fournisseurs facturent les appels API : vérifie les conditions et demande l'accord d'un parent avant toute dépense.

LIMITES V4
- L'IA écrit les fichiers Java et ressources, mais ne modifie pas les fichiers Gradle.
- Pas de lancement Minecraft ni de test automatique en jeu.
- Pas de correction automatique garantie.
- Gradle et le JDK doivent être installés séparément.


FABRICATION AUTOMATIQUE DU SETUP AVEC GITHUB ACTIONS
1. Crée un dépôt GitHub et téléverse le contenu de ce dossier.
2. Ouvre l'onglet Actions du dépôt.
3. Sélectionne "Build NEURA AI Windows installer".
4. Clique sur "Run workflow".
5. Quand le travail est terminé, télécharge l'artefact NEURA_AI_Setup.
L'artefact contient le fichier NEURA_AI_Setup.exe construit sur Windows.
Ne publie jamais ta clé API dans le dépôt.
