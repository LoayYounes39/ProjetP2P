
#!/usr/bin/env python3

import socket
import sys
from urllib.parse import urlparse


class HttpRequest:
    """Construit et envoie une requête HTTP au serveur."""

    def __init__(self, url):
        # Extraire le nom d'hôte, le port et le chemin depuis l'URL
        parsed = urlparse(url)

        self.host = parsed.hostname
        self.port = parsed.port or 80
        self.path = parsed.path or "/"

        # Ajouter les paramètres de l'URL s'ils existent
        if parsed.query:
            self.path += "?" + parsed.query

    def send(self, sockClient):
        # Construire une requête HTTP GET
        request = "GET " + self.path + " HTTP/1.1\r\n"
        request += "Host: " + self.host + "\r\n"
        request += "Connection: close\r\n\r\n"

        # Envoyer la requête au serveur
        sockClient.sendall(request.encode())


class HttpResponse:
    """Stocke les informations de la réponse HTTP."""

    def __init__(self, status, headers, body):
        self.status = status
        self.headers = headers
        self.body = body


class HttpParser:
    """Reçoit et analyse la réponse HTTP du serveur."""

    def __init__(self, sockClient):
        self.sock = sockClient

    def parse(self):
        data = b""

        # Lire les données jusqu'à la fin des en-têtes HTTP
        while b"\r\n\r\n" not in data:
            bloc = self.sock.recv(4096)

            if not bloc:
                raise ConnectionError("Réponse HTTP incomplète")

            data += bloc

        # Séparer les en-têtes du corps de la réponse
        headers, _, body = data.partition(b"\r\n\r\n")
        lines = headers.decode("iso-8859-1").split("\r\n")

        # Extraire le code de statut HTTP
        status = int(lines[0].split()[1])

        # Rechercher la taille du contenu dans les en-têtes
        longueur = 0

        for line in lines[1:]:
            if line.lower().startswith("content-length:"):
                longueur = int(line.split(":")[1])

        # Continuer la réception jusqu'à obtenir tout le fichier
        while len(body) < longueur:
            bloc = self.sock.recv(4096)

            if not bloc:
                raise ConnectionError("Téléchargement incomplet")

            body += bloc

        # Créer un objet contenant les informations de la réponse
        return HttpResponse(status, headers, body[:longueur])


class FileService:
    """Enregistre le fichier reçu sur la machine cliente."""

    def __init__(self, filename):
        self.filename = filename

    def save(self, content):
        # Ouvrir le fichier en mode binaire et enregistrer son contenu
        with open(self.filename, "wb") as file:
            file.write(content)


def main():
    # Créer une requête à partir de l'URL fournie en argument
    request = HttpRequest(sys.argv[1])

    # Établir une connexion TCP avec le serveur
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sockClient:
        sockClient.connect((request.host, request.port))

        # Envoyer la requête HTTP
        request.send(sockClient)

        # Recevoir et analyser la réponse du serveur
        parser = HttpParser(sockClient)
        response = parser.parse()

    # Vérifier que le serveur a répondu avec le statut 200 OK
    if response.status != 200:
        sys.exit("Erreur HTTP : " + str(response.status))

    # Déterminer le nom du fichier à partir de l'URL
    filename = request.path.split("/")[-1] or "index.html"

    # Enregistrer le contenu reçu dans un fichier
    service = FileService(filename)
    service.save(response.body)

    print("Téléchargement terminé :", filename)


if __name__ == "__main__":
    main()
