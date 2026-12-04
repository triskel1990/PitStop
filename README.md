# PitStop

**Créé par The king 3** · © 2026

Une bibliothèque Windows pour lancer vos ports PC (« recomp ») de jeux Switch 2, avec **un seul écran de réglages
pour tous les jeux**, utilisable à la manette, au clavier ou à la souris. Interface en français, inspirée de
Mario Kart World.

**PitStop ne contient aucun jeu, aucune musique et aucune image de jeu.** Il lance des programmes déjà présents sur
votre PC. Utilisez-le uniquement avec des jeux que vous possédez. Projet personnel, sans lien avec Nintendo ; les
noms de jeux sont des marques de leurs propriétaires.

## Ce que fait PitStop

- Affiche vos jeux installés sous forme de tuiles, avec leur jaquette, leur couleur et leur musique.
- Propose les réglages graphiques de chaque jeu dans le même écran, et les écrit dans le fichier de configuration du
  jeu : seules les lignes concernées changent, le reste et les commentaires sont conservés.
- Au lancement, affiche un écran de chargement qui masque la console et les écrans de démarrage jusqu'à la première
  image du jeu.
- Donne à la fenêtre du jeu l'icône et le nom de PitStop, la passe en plein écran si le réglage le demande, puis
  revient à la bibliothèque quand le jeu se ferme.
- Démarre l'assistant de manette Stadia s'il est présent.

## Prérequis

- Windows 10 ou 11.
- Le runtime **Microsoft Edge WebView2** (déjà présent sur Windows 11).
- Vos ports PC déjà installés et fonctionnels.

## Installation

1. Téléchargez `PitStop.exe` dans l'onglet **Releases** de ce dépôt.
2. Placez-le dans un dossier `PitStop`, à côté de vos dossiers de jeux :

   ```
   Mes jeux\
     PitStop\PitStop.exe
     Mario Kart World\                  mkw.exe, mkw.ini
     Donkey Kong Bananza\               Donkey Kong Bananza.exe, dkb.ini
     Zelda Ocarina Of Time Remake\      bin\hookshot.exe, hookshot_options.ini
   ```

3. Lancez `PitStop.exe`. S'il ne trouve aucun jeu, il vous demande de choisir le dossier qui les contient (`Mes jeux`
   dans l'exemple) et s'en souvient. Seuls les jeux trouvés sont affichés.

## Commandes

| Action | Manette (disposition Xbox) | Clavier |
|---|---|---|
| Se déplacer | Croix ou stick gauche | Flèches |
| Jouer / choisir | A | Entrée ou Espace |
| Réglages du jeu (accueil) | X | X ou Tab |
| Choisir le dossier des jeux (accueil) | Y | Y |
| Changer la jaquette (réglages) | Y | Y |
| Enregistrer et revenir (réglages) | B | Échap ou Retour arrière |
| Enregistrer et jouer (réglages) | Menu (+) | P |
| Quitter PitStop (accueil) | Vue (−) | Q |
| Plein écran / fenêtre | | F11 |

À la souris : un clic sélectionne une tuile, un double-clic la valide.

La première fois, **A** sur un jeu ouvre ses réglages ; ensuite, **A** le lance directement.

## Écran de chargement

Il liste les étapes (vérification des fichiers, réglages, manette, démarrage, préparation). La première fois, la
préparation des shaders peut prendre plusieurs minutes.

- **A** affiche le jeu tout de suite, sans attendre.
- Si le lancement échoue, la raison est écrite à l'écran ; **A** revient à la bibliothèque.
- Au bout de 10 minutes, le jeu est affiché sans attendre davantage.

## Réglages proposés

| Mario Kart World | Donkey Kong Bananza | Zelda Ocarina of Time Remake |
|---|---|---|
| Résolution | Résolution (16:9, 16:10, 21:9, 32:9) | Préréglage qualité |
| Mode d'affichage | Mode d'affichage | Résolution |
| Format d'image | Images par seconde | Mode d'affichage |
| Images par seconde | Synchronisation | Mise à l'échelle (DLSS, FSR) |
| Synchronisation | Mise à l'échelle (FSR, DLSS) | Images par seconde |
| Mise à l'échelle | Qualité DLSS / FSR | Génération d'images |
| Génération d'images | Génération d'images | HDR |
| HDR | HDR | |

Une valeur que vous avez écrite à la main dans un fichier de configuration est conservée et proposée dans la liste.

Au lancement, les réglages absents du fichier sont remplis avec la valeur affichée. `games.json` impose aussi
quelques choix : console masquée pour Donkey Kong Bananza, écran de démarrage passé pour Mario Kart World,
vérification de mise à jour désactivée pour le port de Zelda.

## Manette Stadia

PitStop démarre l'outil `stadia-vigem`, qui fait passer la manette Stadia pour une manette Xbox. Emplacement
attendu :

```
%USERPROFILE%\Desktop\stadia-vigem\stadia-vigem-x64.exe
```

Pour un autre emplacement, changez `controller_helper` dans `games.json`. Sans cet outil, PitStop reste utilisable
avec une manette Xbox, le clavier ou la souris.

## Musique et jaquette

Placez ces fichiers dans le dossier du jeu :

| Fichier | Rôle |
|---|---|
| `music.wav` (ou `.mp3`, `.ogg`) | Musique jouée quand le jeu est sélectionné. |
| `cover.png` (ou `.jpg`, `.jpeg`, `.webp`) | Jaquette et fond d'écran du jeu. |

- **Musique** : à défaut, PitStop cherche le fichier nommé dans `"music"` de `games.json`, à côté des dossiers de
  jeux ; à défaut encore, il joue un son doux qu'il génère lui-même. La musique s'arrête quand un jeu passe devant.
- **Jaquette** : vous pouvez aussi la choisir depuis PitStop (écran Réglages, **Y**). Elle est alors copiée dans le
  dossier `covers` à côté de `PitStop.exe`, et passe avant celle du dossier du jeu.

## Ajouter ou modifier un jeu

Chaque jeu est une entrée de la liste `games` dans `games.json`. Un `games.json` posé à côté de `PitStop.exe`
**remplace** celui qui est inclus dans l'exe : partez d'une copie de celui de ce dépôt. Exemple d'entrée :

```json
{
  "id": "monjeu",
  "name": "Mon jeu",
  "folder": "Mon Jeu",
  "exe": "monjeu.exe",
  "config": "monjeu.ini",
  "color": "#3a7bd5",
  "settings": [
    { "key": "fullscreen", "section": "display", "label": "Mode d'affichage", "default": "1",
      "choices": [["Fenêtré", "0"], ["Plein écran", "1"]] }
  ]
}
```

| Champ | Rôle |
|---|---|
| `id`, `name` | Identifiant unique et nom affiché. |
| `folder`, `exe` | Dossier du jeu (dans le dossier des jeux) et programme à lancer (dans ce dossier). |
| `config` | Fichier de réglages du jeu (lignes `clé = valeur`, avec ou sans sections). |
| `settings` | Réglages proposés : `key`, `section` (facultative), `label`, `help`, `default`, `choices`. |
| `color`, `icon` | Couleur de la tuile ; image de secours dans le dossier du jeu. |
| `music` | Fichier musical placé à côté des dossiers de jeux. |
| `env` | Variables d'environnement données au jeu. |
| `ready_log`, `ready_text` | Journal du jeu et texte qui signale sa première image (fin du chargement). |
| `exit_text` | Texte du journal signalant que le jeu retourne à son propre accueil : PitStop le ferme. |
| `fullscreen_if` | `["clé", ["valeurs"]]` : PitStop force le plein écran sans bordure si le réglage vaut l'une d'elles. |
| `launch_ini` | Réglages imposés à chaque lancement : `[["section", "clé", "valeur"]]`. |

Les valeurs de réglage sont limitées à 40 caractères : lettres, chiffres et `_ . : + -`.

## Vos données

| Fichier ou dossier | Contenu |
|---|---|
| `state.json` (à côté de l'exe) | Jeux déjà réglés et dossier des jeux choisi. |
| `covers\` (à côté de l'exe) | Jaquettes choisies depuis PitStop. |
| `%LOCALAPPDATA%\PitStop` | Données de la fenêtre WebView2. |

L'interface est servie par PitStop à sa propre fenêtre, sur votre PC uniquement (`127.0.0.1`). PitStop ne contacte
aucun serveur sur Internet.

## En cas de problème

| Message | Que faire |
|---|---|
| « Aucun jeu trouvé » | Choisissez le dossier qui contient les dossiers de jeux ; vérifiez les noms des dossiers et des programmes ci-dessus. |
| « fichier du jeu introuvable » | Le programme du jeu a été déplacé ou renommé. |
| « … est déjà lancé » | Fermez le jeu (au besoin avec le Gestionnaire des tâches), puis relancez. |
| « … s'est fermé pendant le chargement » | Le jeu a quitté tout seul : lancez-le hors de PitStop pour voir son erreur. |
| « Manette : stadia-vigem introuvable » | Placez l'outil à l'emplacement indiqué, ou corrigez `controller_helper`. |
| PitStop ne peut pas ouvrir sa fenêtre | Installez le runtime Microsoft Edge WebView2. |

## Pour les développeurs

| Fichier | Rôle |
|---|---|
| `pitstop.py` | Programme principal : bibliothèque, fichiers de réglages, lancement, petit serveur local. |
| `wintools.py` | Fonctions Windows : fenêtres, plein écran, processus du jeu. |
| `index.html` | Interface (accueil, réglages, chargement). |
| `games.json` | Description des jeux. |
| `make_icon.py`, `pitstop.ico` | Icône de l'application. |
| `test_pitstop.py` | Auto-vérification ; les trois jeux doivent être installés. Elle ne modifie pas leurs fichiers. |

Lancer depuis les sources :

```
pip install pywebview
python pitstop.py --windowed
```

Construire l'exe (il se trouve ensuite dans `dist\`) :

```
pip install pywebview pyinstaller
python test_pitstop.py
pyinstaller --onefile --noconsole --name PitStop --icon pitstop.ico --version-file version.txt --add-data "index.html;." --add-data "games.json;." --add-data "pitstop.ico;." pitstop.py
```
