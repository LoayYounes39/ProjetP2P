#!/usr/bin/env python3
import math
import os
import random
import socket
import sys
import threading

from http_request import ClientHttpRequest
from http_parser import ClientHttpParser
from file_service import ClientFileService

NB_SERVEURS = 3  # Nombre de serveurs à contacter pour le téléchargement
TAILLE_PARTITION = 4096
PORT_BASE = 8080


def demander_entier(message):
    """Demande un entier strictement positif ; retourne None si la saisie est invalide."""
    saisie = input(message).strip()

    if saisie.isdigit() and int(saisie) > 0:
        return int(saisie)

    print("Valeur invalide.")
    return None


def menu():
    """Affiche le menu des choix et retourne les paramètres choisis, ou None si l'utilisateur quitte."""
    choix = {
        "dossier": ".",
        "taille_partition": TAILLE_PARTITION,
        "nombre_blocs": None,
        "nombre_serveurs": NB_SERVEURS,
    }

    while True:
        n = choix["nombre_serveurs"]

        # Rappeler les ports sur lesquels les serveurs doivent être lancés
        ports = f"port {PORT_BASE}" if n == 1 else f"ports {PORT_BASE} à {PORT_BASE + n - 1}"

        # La taille des blocs et leur nombre dépendent l'un de l'autre : un seul des deux est fixé
        taille = f"{choix['taille_partition']} octets" if choix["taille_partition"] else "automatique"
        blocs = choix["nombre_blocs"] or "automatique"

        print("\n--- Menu ---")
        print(f"1. Dossier : {choix['dossier']}")
        print(f"2. Taille d'un bloc : {taille}")
        print(f"3. Nombre de blocs : {blocs}")
        print(f"4. Serveurs : {n} ({ports})")
        print("5. Démarrer")
        print("0. Quitter")

        saisie = input("Choix : ").strip()

        if saisie == "1":
            dossier = input("Dossier : ").strip()
            if dossier:
                choix["dossier"] = dossier
        elif saisie == "2":
            valeur = demander_entier("Taille (octets) : ")
            if valeur:
                choix["taille_partition"] = valeur
                choix["nombre_blocs"] = None
        elif saisie == "3":
            valeur = demander_entier("Nombre de blocs : ")
            if valeur:
                choix["nombre_blocs"] = valeur
                choix["taille_partition"] = None
        elif saisie == "4":
            valeur = demander_entier("Nombre de serveurs : ")
            if valeur:
                choix["nombre_serveurs"] = valeur
        elif saisie == "5":
            return choix
        elif saisie == "0":
            return None
        else:
            print("Choix invalide.")


def telecharger_bloc(request, i, debut, fin, blocs, nombre_serveurs):
    """Télécharge le bloc i ; en cas d'échec, réessaie sur un autre serveur."""
    for _ in range(nombre_serveurs):
        port = PORT_BASE + random.randrange(nombre_serveurs)
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.connect((request.host, port))
                request.send(s, debut=debut, fin=fin)
                reponse = ClientHttpParser(s).parse()
            if reponse.status == 206:
                blocs[i] = reponse.body
                return
        except OSError:
            pass

def main():
    """Télécharge le fichier désigné par l'URL en argument et l'enregistre localement."""
    
    request = ClientHttpRequest(sys.argv[1])

    # Laisser l'utilisateur choisir les paramètres du téléchargement
    choix = menu()
    if choix is None:
        return

    nombre_serveurs = choix["nombre_serveurs"]

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((request.host, request.port))
        request.send(s, method="HEAD")
        reponse = ClientHttpParser(s, head=True).parse()
        
    taille = int(reponse.headers["content-length"])

    # Vérifier que le serveur a répondu avec le statut 200 OK
    if reponse.status != 200:
        sys.exit("Erreur HTTP : " + str(reponse.status))

    # Déterminer le nom du fichier à partir de l'URL, dans le dossier choisi
    os.makedirs(choix["dossier"], exist_ok=True)
    filename = os.path.join(choix["dossier"], request.path.split("/")[-1] or "index.html")

    # La taille des blocs est choisie, ou déduite du nombre de blocs voulu
    taille_partition = choix["taille_partition"]
    if choix["nombre_blocs"]:
        taille_partition = max(1, math.ceil(taille / choix["nombre_blocs"]))

    # Télécharger le fichier en plusieurs blocs 
    nb_blocs = math.ceil(taille / taille_partition)
    blocs = [None] * nb_blocs
    print(f"Téléchargement : {nb_blocs} blocs de {taille_partition} octets depuis {nombre_serveurs} serveur(s)")

    # C'est le client qui décide de la taille des blocs et le début-fin
    threads = []
    for i in range(nb_blocs):
        debut = i * taille_partition
        fin = min(debut + taille_partition, taille) - 1
        t = threading.Thread(target=telecharger_bloc, args=(request, i, debut, fin, blocs, nombre_serveurs))
        t.start()
        threads.append(t)
    for t in threads:
        t.join()

    if None in blocs or sum(len(b) for b in blocs) != taille:
        sys.exit("Téléchargement incomplet")
    ClientFileService(filename).save(b"".join(blocs))

    print("Téléchargement terminé :", filename)


if __name__ == "__main__":
    main()