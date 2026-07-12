import tkinter as tk
import math
import requests
import time

# --- 1. CONFIGURATION DE L'API ET DE LA ZONE PRÉCISE (SAINT-SIMON) ---
CX, CY = 175, 175
MA_LAT = 43.5595314  # Ta position précise
MA_LON = 1.3773522   # Ta position précise
ECHELLE = 150        # Zoom autour de chez toi

derniere_maj_api = 0
liste_avions = []
MODE_SELECTIONNE = "LIVE" 
erreur_api = False
clignotement = True

# --- NOUVEAU : INITIALISATION DES 4 AVIONS DE SIMULATION FIXES ---
# On définit 4 indicatifs constants avec des rayons de virage et des vitesses angulaires différentes
AVIONS_SIMULES_FIXES = [
    {"callsign": "AFR312", "rayon_geo": 0.15, "angle_vol": 0.0,   "vitesse_vol": 0.002, "alt": "FL120", "vit": "250kt"},
    {"callsign": "BAW44A", "rayon_geo": 0.28, "angle_vol": 1.5,   "vitesse_vol": 0.001, "alt": "FL340", "vit": "420kt"},
    {"callsign": "EJU18TK", "rayon_geo": 0.42, "angle_vol": 3.14, "vitesse_vol": 0.0015, "alt": "FL080", "vit": "180kt"},
    {"callsign": "KLM88Y", "rayon_geo": 0.55, "angle_vol": 4.7,   "vitesse_vol": 0.0008, "alt": "FL290", "vit": "380kt"}
]

# Structure pour conserver l'état graphique des 4 avions simules entre les switchs
for avion in AVIONS_SIMULES_FIXES:
    avion.update({"lat": MA_LAT, "lon": MA_LON, "plot": None, "texte1": None, "texte2": None, "intensite": 0, "history_plots": [], "historique": []})

def gerer_trajectoires_simulation():
    """ Fait avancer les 4 avions fixes sur des trajectoires circulaires permanentes """
    for avion in AVIONS_SIMULES_FIXES:
        # On fait progresser l'angle de vol de l'appareil
        avion["angle_vol"] += avion["vitesse_vol"]
        if avion["angle_vol"] > 2 * math.pi:
            avion["angle_vol"] -= 2 * math.pi
            
        # Calcul de la nouvelle position GPS en fonction de l'angle (effet de boucle)
        avion["lat"] = MA_LAT + avion["rayon_geo"] * math.sin(avion["angle_vol"])
        avion["lon"] = MA_LON + avion["rayon_geo"] * math.cos(avion["angle_vol"]) * 1.4 # Facteur 1.4 pour compenser l'étirement de la longitude
        
    return AVIONS_SIMULES_FIXES

def recuperer_avions_vrais():
    global erreur_api
    url = f"http://opensky-network.org/api/states/all?lamin={MA_LAT-0.6}&lamax={MA_LAT+0.6}&lomin={MA_LON-0.6}&lomax={MA_LON+0.6}"
    try:
        reponse = requests.get(url, timeout=3)
        if reponse.status_code == 200:
            donnees = reponse.json()
            avions_pistes = []
            if donnees.get("states"):
                for vol in donnees["states"]:
                    callsign = vol[1].strip() if vol[1] else "INCONNU"
                    longitude = vol[5]
                    latitude = vol[6]
                    altitude_baro = vol[7]
                    vitesse = vol[9]
                    
                    fl = int((altitude_baro * 3.28084) / 100) if altitude_baro else 0
                    vit_noeuds = int(vitesse * 1.94384) if vitesse else 0
                    
                    if longitude and latitude:
                        avions_pistes.append({
                            "callsign": callsign,
                            "lat": latitude,
                            "lon": longitude,
                            "alt": f"FL{fl}",
                            "vit": f"{vit_noeuds}kt",
                            "plot": None,
                            "texte1": None,
                            "texte2": None,
                            "intensite": 0,
                            "history_plots": [],
                            "historique": []
                        })
                erreur_api = False
                return avions_pistes
            else:
                erreur_api = False
                return []
    except Exception:
        pass
    
    erreur_api = True
    return None

def geo_vers_pixels(lat_avion, lon_avion):
    delta_lon = lon_avion - MA_LON
    delta_lat = lat_avion - MA_LAT
    x = CX + int(delta_lon * ECHELLE)
    y = CY - int(delta_lat * ECHELLE)
    return x, y

def nettoyer_graphismes_avions(liste_a_nettoyer):
    for avion in liste_a_nettoyer:
        if avion["plot"]: radar.delete(avion["plot"])
        if avion["texte1"]: radar.delete(avion["texte1"])
        if avion["texte2"]: radar.delete(avion["texte2"])
        for h_p in avion["history_plots"]:
            radar.delete(h_p)
        avion["plot"] = None
        avion["texte1"] = None
        avion["texte2"] = None
        avion["history_plots"].clear()
        avion["historique"].clear()

def basculer_mode():
    global MODE_SELECTIONNE, derniere_maj_api
    
    if MODE_SELECTIONNE == "LIVE":
        nettoyer_graphismes_avions(liste_avions) # On nettoie le live
        MODE_SELECTIONNE = "SIMUL"
        bouton_mode.config(text="MODE: SIMUL", bg="#331a00", fg="orange")
        radar.itemconfig(label_statut, text="OPENSKY: OFF", fill="orange")
    else:
        nettoyer_graphismes_avions(AVIONS_SIMULES_FIXES) # On nettoie la simu
        MODE_SELECTIONNE = "LIVE"
        bouton_mode.config(text="MODE: LIVE", bg="#002200", fg="#00ff00")
        radar.itemconfig(label_statut, text="OPENSKY: ON", fill="#00ff00")
        
    derniere_maj_api = 0 

# --- 2. INITIALISATION DE L'INTERFACE GRAPHIQUE ---
fenetre = tk.Tk()
fenetre.title("Console Radar Tactique - ADS-B")
fenetre.resizable(False, False)

zone_controles = tk.Frame(fenetre, bg="black")
zone_controles.pack(fill="x")

bouton_mode = tk.Button(zone_controles, text="MODE: LIVE", font=("Consolas", 8, "bold"),
                        bg="#002200", fg="#00ff00", bd=1, relief="groove",
                        activebackground="#003300", activeforeground="#00ff00",
                        command=basculer_mode)
bouton_mode.pack(anchor="w", padx=5, pady=3)

radar = tk.Canvas(fenetre, width=350, height=350, bg="black", highlightthickness=0)
radar.pack()

# Sérigraphie
radar.create_oval(25, 25, 325, 325, outline="#003300", width=1)
radar.create_oval(75, 75, 275, 275, outline="#003300", width=1)
radar.create_oval(125, 125, 225, 225, outline="#003300", width=1)
radar.create_line(25, 175, 325, 175, fill="#003300", dash=(4, 4))
radar.create_line(175, 25, 175, 325, fill="#003300", dash=(4, 4))

# Portées à 45°
cos45 = 0.7071
radar.create_text(175 + int(50 * cos45), 175 - int(50 * cos45), text="20 km", fill="#004400", font=("Arial", 6), anchor="center")
radar.create_text(175 + int(100 * cos45), 175 - int(100 * cos45), text="40 km", fill="#004400", font=("Arial", 6), anchor="center")
radar.create_text(175 + int(150 * cos45), 175 - int(150 * cos45), text="60 km", fill="#004400", font=("Arial", 6), anchor="center")

# Boussole
radar.create_text(175, 15, text="N", fill="#006600", font=("Arial", 8, "bold"), anchor="center")
radar.create_text(175, 335, text="S", fill="#006600", font=("Arial", 8, "bold"), anchor="center")
radar.create_text(340, 175, text="E", fill="#006600", font=("Arial", 8, "bold"), anchor="center")
radar.create_text(10, 175, text="O", fill="#006600", font=("Arial", 8, "bold"), anchor="center")

radar.create_line(171, 175, 179, 175, fill="green")
radar.create_line(175, 171, 175, 179, fill="green")

label_erreur = radar.create_text(175, 175, fill="red", font=("Arial", 10, "bold"), text="", justify="center")
label_statut = radar.create_text(10, 340, anchor="w", fill="green", font=("Consolas", 8, "bold"), text="OPENSKY: ---")
label_compteur = radar.create_text(340, 340, anchor="e", fill="green", font=("Consolas", 8, "bold"), text="TRACKS: 00")

faisceau = radar.create_line(175, 175, 175, 25, fill="#00ff00", width=2)
angle = 0

# --- 3. BOUCLE D'ANIMATION PRINCIPALE ---
def mettre_a_jour_radar():
    global angle, derniere_maj_api, liste_avions, erreur_api, clignotement
    
    # 3.1 Balayage
    angle = angle + 0.04
    if angle > 2 * math.pi:
        angle = 0
        clignotement = not clignotement
        
    bout_x = 175 + 150 * math.cos(angle)
    bout_y = 175 + 150 * math.sin(angle)
    radar.coords(faisceau, 175, 175, bout_x, bout_y)
    
    # 3.2 Recalcul des trajectoires de simulation (à CHAQUE cycle pour la fluidité)
    if MODE_SELECTIONNE == "SIMUL":
        cibles_actives = gerer_trajectoires_simulation()
        erreur_api = False
    else:
        # En mode LIVE, on interroge l'API toutes les 10 secondes
        temps_actuel = time.time()
        if temps_actuel - derniere_maj_api > 10 or derniere_maj_api == 0:
            maj_avions = recuperer_avions_vrais()
            if maj_avions is not None:
                nettoyer_graphismes_avions(liste_avions)
                liste_avions = maj_avions
            derniere_maj_api = temps_actuel
        cibles_actives = liste_avions

    # 3.3 Rafraîchissement des bandeaux techniques bas d'écran
    if MODE_SELECTIONNE == "LIVE" and erreur_api:
        nettoyer_graphismes_avions(liste_avions)
        msg = "ALERTE: SENSORS OFFLINE\n(API TIMEOUT)" if clignotement else ""
        radar.itemconfig(label_erreur, text=msg)
        radar.itemconfig(label_compteur, text="TRACKS: --", fill="red")
        radar.itemconfig(label_statut, text="OPENSKY: OFF", fill="red")
        cibles_actives = []
    else:
        radar.itemconfig(label_erreur, text="")
        nb_avions = len(cibles_actives)
        radar.itemconfig(label_compteur, text=f"TRACKS: {nb_avions:02d}", fill="green")
        if MODE_SELECTIONNE == "LIVE":
            radar.itemconfig(label_statut, text="OPENSKY: ON", fill="#00ff00")

    # 3.4 Dessin des pistes actives (Réelles ou Simulées)
    for avion in cibles_actives:
        x, y = geo_vers_pixels(avion["lat"], avion["lon"])
        
        angle_avion = math.atan2(y - 175, x - 175)
        if angle_avion < 0:
            angle_avion += 2 * math.pi
            
        if abs(angle - angle_avion) < 0.1:
            avion["intensite"] = 255
            # Évite d'accumuler des points d'historique identiques si l'avion bouge lentement
            if not avion["historique"] or avion["historique"][-1] != (x, y):
                avion["historique"].append((x, y))
                if len(avion["historique"]) > 8: # Traînée légèrement plus longue pour mieux voir les boucles
                    avion["historique"].pop(0)
        else:
            avion["intensite"] = max(25, avion["intensite"] - 0.8)
            
        couleur_hex = f"#00{int(avion['intensite']):02x}00"
        
        if avion["plot"] is None:
            avion["plot"] = radar.create_rectangle(x-3, y-3, x+3, y+3, fill=couleur_hex, outline="")
            avion["texte1"] = radar.create_text(x+8, y-8, anchor="w", font=("Arial", 7, "bold"))
            avion["texte2"] = radar.create_text(x+8, y+2, anchor="w", font=("Arial", 7))
            
        radar.coords(avion["plot"], x-3, y-3, x+3, y+3)
        radar.itemconfig(avion["plot"], fill=couleur_hex)
        
        radar.coords(avion["texte1"], x+8, y-8)
        radar.itemconfig(avion["texte1"], text=avion["callsign"], fill=couleur_hex)
        
        telemetrie = f"{avion['alt']} {avion['vit']}"
        radar.coords(avion["texte2"], x+8, y+2)
        radar.itemconfig(avion["texte2"], text=telemetrie, fill=couleur_hex)
        
        for h_p in avion["history_plots"]:
            radar.delete(h_p)
        avion["history_plots"].clear()
        
        for hx, hy in avion["historique"]:
            hp = radar.create_oval(hx-1, hy-1, hx+1, hy+1, fill=couleur_hex, outline="")
            avion["history_plots"].append(hp)

    fenetre.after(20, mettre_a_jour_radar)

# --- 4. LANCEMENT ---
mettre_a_jour_radar()
fenetre.mainloop()