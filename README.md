# PitStop

Une bibliothèque Windows pour lancer ses ports PC (recomp) de jeux Switch 2, avec un seul écran de réglages pour tous
les jeux, inspiré de Mario Kart World. PitStop ne contient aucun jeu, aucune musique et aucune image de jeu.

## Installer

1. Télécharge `PitStop.exe` (onglet Releases) et mets-le dans un dossier `PitStop` à côté de tes dossiers de jeux :

   ```
   Mes jeux\
     PitStop\PitStop.exe
     Mario Kart World\        (mkw.exe, mkw.ini...)
     Donkey Kong Bananza\
     Zelda Ocarina Of Time Remake\
   ```

   Si PitStop ne trouve aucun jeu, il te demande où est ce dossier.
2. Manette Stadia : mets stadia-vigem dans `Bureau\stadia-vigem\stadia-vigem-x64.exe` (ou change
   `controller_helper` dans `games.json`). PitStop le démarre tout seul.

## Musique et jaquette de chaque jeu

Mets-les dans le dossier du jeu :

| Fichier | Rôle |
|---|---|
| `music.wav` (ou `.mp3`, `.ogg`) | musique jouée quand le jeu est sélectionné. Sans elle : un son par défaut. |
| `cover.png` (ou `.jpg`, `.webp`) | jaquette. Tu peux aussi la choisir depuis PitStop (Y sur l'écran Réglages). |

Un autre emplacement marche aussi : le fichier nommé dans `"music"` de `games.json`, à côté des dossiers de jeux.

## Ajouter un jeu

Chaque jeu est une entrée de `games.json` (dossier, exe, fichier de réglages, réglages proposés). Un `games.json` posé
à côté de `PitStop.exe` remplace celui inclus dans l'exe.

## Construire l'exe

```
pip install pywebview pyinstaller
python test_pitstop.py
pyinstaller --onefile --noconsole --name PitStop --icon pitstop.ico --add-data "index.html;." --add-data "games.json;." --add-data "pitstop.ico;." pitstop.py
```

Windows 10/11 avec le runtime WebView2 (déjà présent sur Windows 11).
