import tkinter as tk
import math
import random

# 1. Configuration de la fenêtre principale
fenetre = tk.Tk()
fenetre.title("Console Radar Tactique - ADS-B")
fenetre.geometry("400x400")

# 2. Zone de dessin (Canvas noir)
radar = tk.Canvas(fenetre, width=350, height=350, bg="black")
radar.pack(pady=20)

# 3. Grille fixe de l'écran tactique
radar.create_oval(25, 25, 325, 325, outline="green", width=2)
radar.create_oval(75, 75, 275, 275, outline="green", width=1)
radar.create_oval(125, 125, 225, 225, outline="green", width=1)
radar.create_line(25, 175, 325, 175, fill="green", dash=(4, 4))
radar.create_line(175, 25, 175, 325, fill="green", dash=(4, 4))

# Faisceau de balayage tournant
faisceau = radar.create_line(175, 175, 175, 25, fill="#00ff00", width=2)

# --- Base de données des cibles (Multi-cibles + Télémétrie + Historique) ---
liste_avions = [
    {"callsign": "AFR442", "x": 60,  "y": 120, "vx": 0.3, "vy": 0.1,  "alt": 320, "vit": 460, "intensite": 15, "historique": []},
    {"callsign": "BAW119", "x": 280, "y": 80,  "vx": -0.2, "vy": 0.2, "alt": 180, "vit": 320, "intensite": 15, "historique": []},
    {"callsign": "KLM77X", "x": 100, "y": 260, "vx": 0.4, "vy": -0.1, "alt": 250, "vit": 410, "intensite": 15, "historique": []}
]

# Initialisation graphique des objets pour chaque avion
for avion in liste_avions:
    # Le plot principal
    avion["plot"] = radar.create_rectangle(avion["x"]-3, avion["y"]-3, avion["x"]+3, avion["y"]+3, fill="#001500", outline="")
    # Étiquette ligne 1 (Callsign)
    avion["texte1"] = radar.create_text(avion["x"]+10, avion["y"]-12, text="", fill="#001500", font=("Courier", 8, "bold"), anchor="w")
    # Étiquette ligne 2 (Télémétrie)
    avion["texte2"] = radar.create_text(avion["x"]+10, avion["y"]-2, text="", fill="#001500", font=("Courier", 7), anchor="w")
    
    # Création des 4 points d'historique (traînée)
    avion["history_plots"] = []
    for _ in range(4):
        p = radar.create_oval(avion["x"]-1, avion["y"]-1, avion["x"]+1, avion["y"]+1, fill="#001500", outline="")
        avion["history_plots"].append(p)

angle = 0  

# Fonction d'animation principale du système radar
def mettre_a_jour_radar():
    global angle
    
    # Rotation du faisceau de balayage
    angle = angle + 0.04
    if angle > 2 * math.pi:
        angle = 0
        
    bout_x = 175 + 150 * math.cos(angle)
    bout_y = 175 + 150 * math.sin(angle)
    radar.coords(faisceau, 175, 175, bout_x, bout_y)
    
    for avion in liste_avions:
        # Déplacement physique de l'appareil
        avion["x"] += avion["vx"]
        avion["y"] += avion["vy"]
        
        # Gestion des sorties d'écran (réinjection aléatoire)
        if avion["x"] < 25 or avion["x"] > 325 or avion["y"] < 25 or avion["y"] > 325:
            avion["x"] = random.randint(60, 290)
            avion["y"] = random.randint(60, 290)
            avion["historique"] = [] 
            
        # Repositionnement graphique de la cible et des blocs de données
        radar.coords(avion["plot"], avion["x"]-3, avion["y"]-3, avion["x"]+3, avion["y"]+3)
        radar.coords(avion["texte1"], avion["x"]+10, avion["y"]-12)
        radar.coords(avion["texte2"], avion["x"]+10, avion["y"]-2)
        
        # Calcul trigonométrique de l'angle de l'avion par rapport au centre
        dx = avion["x"] - 175
        dy = avion["y"] - 175
        angle_avion = math.atan2(dy, dx)
        if angle_avion < 0:
            angle_avion += 2 * math.pi
            
        difference_angle = abs(angle - angle_avion)
        
        # Logique de rémanence améliorée
        if difference_angle < 0.1:
            if avion["intensite"] < 220: # Évite les doublons de coordonnées pendant le même flash
                avion["historique"].insert(0, (avion["x"], avion["y"]))
                if len(avion["historique"]) > 4:
                    avion["historique"].pop()
            avion["intensite"] = 255 # Éclat maximum au passage du faisceau
        else:
            # --- RÉGLAGE DE LA PERSISTANCE ---
            # On retire seulement 0.8 au lieu de 2 pour ralentir la disparition.
            # On bloque le minimum à 25 pour laisser un fond vert "fantôme" permanent.
            avion["intensite"] = max(25, avion["intensite"] - 0.8)
            
        # Conversion de l'intensité dynamique en couleur Hexadécimale verte
        couleur_hex = f"#00{int(avion['intensite']):02x}00"
        radar.itemconfig(avion["plot"], fill=couleur_hex)
        
        # Mise à jour et affichage du bloc de données tactiques
        radar.itemconfig(avion["texte1"], text=avion["callsign"], fill=couleur_hex)
        telemetrie = f"FL{avion['alt']} {avion['vit']}kt"
        radar.itemconfig(avion["texte2"], text=telemetrie, fill=couleur_hex)
            
        # Gestion et affichage des points de traînée (History dots)
        for i, h_plot in enumerate(avion["history_plots"]):
            if i < len(avion["historique"]):
                hx, hy = avion["historique"][i]
                radar.coords(h_plot, hx-1, hy-1, hx+1, hy+1)
                
                # Calcul de la couleur de la traînée (dégradée selon l'âge du point)
                facteur_vitesse = (4 - i) / 4
                intensite_h = int(avion["intensite"] * facteur_vitesse * 0.7)
                couleur_h_hex = f"#00{max(20, intensite_h):02x}00"
                
                radar.itemconfig(h_plot, fill=couleur_h_hex)
            else:
                radar.itemconfig(h_plot, fill="#000000")

    # Cadencement de la boucle (approx. 33 images par seconde)
    fenetre.after(30, mettre_a_jour_radar)

# 5. Lancement de la machine
mettre_a_jour_radar()
fenetre.mainloop()