import os
import time
import re
import json
import requests
from pypresence import Presence
from threading import Thread
from functools import lru_cache

CONFIG_FILE = "config.json"
ROBLOX_LOG_DIR = os.path.expandvars(r"%localappdata%\Roblox\logs")
JOIN_REGEX = re.compile(r"! Joining game '.*?' place (\d+)")
STUDIO_REGEX = re.compile(r"PlaceId:?\s*(\d+)|placeId=(\d+)|teleportData\.PlaceId\s*=\s*(\d+)", re.IGNORECASE)

session = requests.Session()

def load_config():
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'w') as f:
            json.dump({
                "client_id": "VOTRE_CLIENT_ID_ICI",
                "roblox_user_id": "VOTRE_USER_ID_ROBLOX_ICI"
            }, f, indent=4)
        print(f"Fichier {CONFIG_FILE} créé. Veuillez le configurer avec votre Client ID Discord et votre User ID Roblox.")
        exit(1)
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

def get_latest_log_file():
    if not os.path.exists(ROBLOX_LOG_DIR):
        return None
    latest_file = None
    max_time = 0
    try:
        with os.scandir(ROBLOX_LOG_DIR) as entries:
            for entry in entries:
                if entry.is_file() and entry.name.endswith(".log"):
                    mtime = entry.stat().st_mtime
                    if mtime > max_time:
                        max_time = mtime
                        latest_file = entry.path
    except Exception:
        pass
    return latest_file

@lru_cache(maxsize=128)
def fetch_game_info(place_id):
    try:
        url = f"https://apis.roblox.com/universes/v1/places/{place_id}/universe"
        res = session.get(url, timeout=5)
        if res.status_code != 200:
            return None
        universe_id = res.json().get("universeId")

        url_details = f"https://games.roblox.com/v1/games?universeIds={universe_id}"
        res_details = session.get(url_details, timeout=5)
        game_name = "Roblox"
        if res_details.status_code == 200:
            data = res_details.json().get("data", [])
            if data:
                game_name = data[0].get("name", "Roblox")
        
        url_icon = f"https://thumbnails.roblox.com/v1/places/gameicons?placeIds={place_id}&returnPolicy=PlaceHolder&size=512x512&format=Png&isCircular=false"
        res_icon = session.get(url_icon, timeout=5)
        icon_url = None
        if res_icon.status_code == 200:
            data = res_icon.json().get("data", [])
            if data:
                icon_url = data[0].get("imageUrl")
                
        return {"name": game_name, "icon": icon_url}
    except Exception as e:
        print(f"Erreur API Roblox: {e}")
        return None

@lru_cache(maxsize=1)
def fetch_user_headshot(user_id):
    if not user_id or user_id == "VOTRE_USER_ID_ROBLOX_ICI":
        return None
    try:
        url = f"https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds={user_id}&size=150x150&format=Png&isCircular=false"
        res = session.get(url, timeout=5)
        if res.status_code == 200:
            data = res.json().get("data", [])
            if data:
                return data[0].get("imageUrl")
    except Exception as e:
        print(f"Erreur avatar: {e}")
    return None

@lru_cache(maxsize=1)
def fetch_username(user_id):
    if not user_id or user_id == "VOTRE_USER_ID_ROBLOX_ICI":
        return "Joueur"
    try:
        url = f"https://users.roblox.com/v1/users/{user_id}"
        res = session.get(url, timeout=5)
        if res.status_code == 200:
            data = res.json()
            return data.get("displayName", data.get("name", "Joueur"))
    except Exception as e:
        print(f"Erreur username: {e}")
    return "Joueur"

class RobloxRPC:
    def __init__(self, config):
        self.config = config
        self.client_id = config.get("client_id")
        self.user_id = config.get("roblox_user_id")
        self.rpcs = []
        self.connected = False
        self.is_studio = False
        self.server_type = ""
        self.current_place_id = None
        self.game_info = None
        self.user_icon = fetch_user_headshot(self.user_id)
        self.username = fetch_username(self.user_id)
        
        self.start_time = None
        self.custom_rpc_data = {}

    def connect(self):
        if not self.connected:
            self.rpcs = []
            for i in range(10):
                try:
                    rpc = Presence(self.client_id, pipe=i)
                    rpc.connect()
                    self.rpcs.append(rpc)
                    print(f"Connecté à Discord RPC (pipe {i}).")
                except Exception:
                    pass
            
            if self.rpcs:
                self.connected = True
            else:
                print("Erreur: Impossible de se connecter aux clients Discord.")

    def disconnect(self):
        if self.connected:
            for rpc in self.rpcs:
                try:
                    rpc.clear()
                    rpc.close()
                except:
                    pass
            self.rpcs = []
            self.connected = False
            print("Déconnecté de Discord RPC.")

    def update_presence(self):
        if not self.connected or not self.current_place_id:
            return

        kwargs = {
            "large_image": "roblox_studio" if self.is_studio else "roblox",
            "large_text": "Roblox Studio" if self.is_studio else "Roblox",
            "small_image": self.user_icon if self.user_icon else "roblox",
            "small_text": self.username,
            "start": self.start_time
        }

        if self.game_info:
            kwargs["details"] = f"Développe: {self.game_info['name']}" if self.is_studio else self.game_info['name']
            if self.game_info["icon"] and not self.is_studio:
                kwargs["large_image"] = self.game_info["icon"]
            kwargs["large_text"] = self.game_info["name"]
            if not self.is_studio and self.server_type:
                kwargs["state"] = self.server_type
            
        if self.custom_rpc_data:
            if "details" in self.custom_rpc_data:
                kwargs["details"] = self.custom_rpc_data["details"]
            if "state" in self.custom_rpc_data:
                kwargs["state"] = self.custom_rpc_data["state"]
            if "largeImage" in self.custom_rpc_data and "clear" not in self.custom_rpc_data.get("largeImage", {}):
                kwargs["large_image"] = self.custom_rpc_data["largeImage"].get("assetId", kwargs["large_image"])
                kwargs["large_text"] = self.custom_rpc_data["largeImage"].get("hoverText", kwargs["large_text"])
            if "smallImage" in self.custom_rpc_data and "clear" not in self.custom_rpc_data.get("smallImage", {}):
                kwargs["small_image"] = self.custom_rpc_data["smallImage"].get("assetId", kwargs["small_image"])
                kwargs["small_text"] = self.custom_rpc_data["smallImage"].get("hoverText", kwargs["small_text"])
            if "timeStart" in self.custom_rpc_data:
                kwargs["start"] = self.custom_rpc_data["timeStart"]
            if "timeEnd" in self.custom_rpc_data:
                kwargs["end"] = self.custom_rpc_data["timeEnd"]

        success_count = 0
        for rpc in self.rpcs:
            try:
                rpc.update(**kwargs)
                success_count += 1
            except Exception as e:
                pass
                
        if success_count > 0:
            print(f"Discord RPC mis à jour : {kwargs.get('details')} - {kwargs.get('state', '')}")
        else:
            self.connected = False

    def handle_log_line(self, line):
        if self.is_studio:
            match = STUDIO_REGEX.search(line)
            if match:
                place_id = next(g for g in match.groups() if g)
                if place_id != self.current_place_id:
                    print(f"Ouverture du jeu sur Studio avec Place ID: {place_id}")
                    self.current_place_id = place_id
                    self.custom_rpc_data = {}
                    self.start_time = int(time.time())
                    self.game_info = fetch_game_info(place_id)
                    self.connect()
                    self.update_presence()
            return

        is_private = any(k in line for k in ["joinGamePostPrivateServer", "privateServerLinkCode", "privateServerId", "PrivateServer"])
        is_public = any(k in line for k in ["joinGamePostGameInstance", "joinGamePostSharedInstance"])
        
        if is_private:
            if self.server_type != "Serveur Privé":
                self.server_type = "Serveur Privé"
                if self.current_place_id:
                    self.update_presence()
        elif is_public:
            if self.server_type != "Serveur Public":
                self.server_type = "Serveur Public"
                if self.current_place_id:
                    self.update_presence()

        join_match = JOIN_REGEX.search(line)
        if join_match:
            place_id = join_match.group(1)
            if place_id != self.current_place_id:
                print(f"Rejoint le jeu avec Place ID: {place_id} ({self.server_type})")
                self.current_place_id = place_id
                self.custom_rpc_data = {}
                self.start_time = int(time.time())
                self.game_info = fetch_game_info(place_id)
                self.connect()
                self.update_presence()
            return

        if "[BloxstrapRPC]" in line:
            try:
                json_str = line.split("[BloxstrapRPC]", 1)[1].strip()
                data = json.loads(json_str)
                self.custom_rpc_data.update(data)
                self.update_presence()
            except Exception:
                pass

        if "Game disconnected" in line or "LeaveGame" in line:
            print("Déconnexion du jeu détectée.")
            self.current_place_id = None
            self.disconnect()

def main():
    config = load_config()
    print("Démarrage du RPC Roblox optimisé...")
    
    rpc_manager = RobloxRPC(config)
    current_log_file = get_latest_log_file()
    if current_log_file:
        rpc_manager.is_studio = "_Studio_" in current_log_file
    
    if not current_log_file:
        print("Aucun fichier de log Roblox trouvé. En attente...")
    else:
        print(f"Surveillance du log: {current_log_file}")

    last_log_check = time.time()
    f = open(current_log_file, 'r', encoding='utf-8', errors='ignore') if current_log_file else None
    
    try:
        while True:
            if time.time() - last_log_check > 5:
                latest = get_latest_log_file()
                if latest and latest != current_log_file:
                    print(f"Nouveau fichier de log détecté: {latest}")
                    current_log_file = latest
                    rpc_manager.is_studio = "_Studio_" in current_log_file
                    if f: f.close()
                    f = open(current_log_file, 'r', encoding='utf-8', errors='ignore')
                    rpc_manager.disconnect()
                    rpc_manager.current_place_id = None
                last_log_check = time.time()
                
            if f:
                where = f.tell()
                line = f.readline()
                if not line:
                    time.sleep(0.5)
                    f.seek(where)
                else:
                    rpc_manager.handle_log_line(line)
            else:
                time.sleep(2)
                
    except KeyboardInterrupt:
        print("Fermeture...")
        rpc_manager.disconnect()

if __name__ == "__main__":
    main()
