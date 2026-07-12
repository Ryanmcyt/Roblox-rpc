# Roblox Custom Discord RPC

Un script Python léger, rapide et optimisé pour afficher votre activité Roblox sur Discord (Rich Presence), en recréant les fonctionnalités de Bloxstrap, de manière totalement indépendante.

## 🌟 Fonctionnalités

- **Léger et Très Optimisé** : Utilise une lecture asynchrone des logs et une gestion en cache des requêtes réseau pour ne consommer quasiment aucune ressource en arrière-plan.
- **Support Multi-Clients** : Met à jour la présence sur tous les clients Discord ouverts (Discord Normal, PTB, Canary).
- **Affichage Dynamique** : Affiche automatiquement le nom du jeu, son icône, et le temps de jeu.
- **Avatar Intégré** : Affiche la miniature de votre propre skin Roblox ainsi que votre pseudo (DisplayName) en bas à droite de la présence.
- **Support de BloxstrapRPC** : Totalement compatible avec le système de logs `[BloxstrapRPC]`. Les jeux envoyant des données personnalisées (comme votre niveau, état de la partie, images custom) s'afficheront exactement comme prévu !

## 🚀 Installation

1. Assurez-vous d'avoir installé **Python** (version 3.7 ou supérieure).
2. Clonez ce dépôt ou téléchargez les fichiers.
3. Installez les dépendances nécessaires en ouvrant un terminal dans ce dossier :
   ```bash
   pip install -r requirements.txt
   ```

## ⚙️ Configuration

Au premier lancement, le script génèrera un fichier `config.json`. Vous devez le modifier avec vos informations :

```json
{
    "client_id": "VOTRE_CLIENT_ID_DISCORD",
    "roblox_user_id": "VOTRE_USER_ID_ROBLOX"
}
```

- **client_id** : L'ID de votre application Discord créée sur le [Discord Developer Portal](https://discord.com/developers/applications). 
- **roblox_user_id** : Votre ID de joueur Roblox (trouvable dans l'URL de votre profil Roblox). Le script s'en servira pour récupérer votre pseudo et votre icône.

> 💡 **Astuce :** Ajoutez une image nommée `roblox` dans les *Rich Presence Assets* de votre application Discord pour qu'elle serve d'icône par défaut quand un jeu n'a pas d'image.

## 💻 Utilisation

Lancez simplement le script avant (ou pendant) votre session Roblox :

```bash
python roblox_rpc.py
```

Le script s'exécutera discrètement en console. Dès que vous rejoindrez une partie, votre statut Discord se mettra à jour automatiquement !

---
*Ce projet a été créé pour offrir une alternative open-source et indépendante aux RPC intégrés ou liés à des launchers alternatifs.*
