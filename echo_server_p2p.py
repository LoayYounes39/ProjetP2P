
#!/usr/bin/env python3

import socket
import os
import mimetypes
from urllib.parse import unquote


ROOT = os.path.realpath("./public-html")
PORT = 8080


class HttpRequest:
    """Stocke les informations de la requête HTTP."""

    def __init__(self, method, url, version):
        self.method = method
        self.url = url
        self.version = version


class HttpParser:
    """Reçoit et analyse la requête HTTP du client."""

    def __init__(self, client):
        self.client = client

    def parse(self):
        # Lire les données jusqu'à la fin des en-têtes HTTP
        data = b""

        while b"\r\n\r\n" not in data:
            bloc = self.client.recv(4096)

            if not bloc or len(data) > 65536:
                return None

            data += bloc

        # Extraire la première ligne de la requête
        ligne = data.split(b"\r\n")[0].decode(errors="replace")
        elements = ligne.split()

        # Vérifier la présence de la méthode, de l'URL et de la version
        if len(elements) != 3:
            return None

        # Créer un objet contenant les informations de la requête
        return HttpRequest(elements[0], elements[1], elements[2])


class HttpResponse:
    """Construit et envoie les réponses HTTP au client."""

    def __init__(self, client):
        self.client = client

    def send_headers(self, code, message, headers):
        # Construire la ligne de statut et les en-têtes HTTP
        lignes = [f"HTTP/1.1 {code} {message}"]

        for key, value in headers.items():
            lignes.append(f"{key}: {value}")

        lignes.append("Connection: close")

        # Envoyer les en-têtes au format HTTP
        reponse = "\r\n".join(lignes) + "\r\n\r\n"
        self.client.sendall(reponse.encode())

    def send_error(self, code, message):
        # Préparer le corps de la réponse d'erreur
        body = f"{code} {message}\n".encode()

        headers = {
            "Content-Type": "text/plain",
            "Content-Length": len(body)
        }

        # Envoyer les en-têtes puis le message d'erreur
        self.send_headers(code, message, headers)
        self.client.sendall(body)


class FileService:
    """Gère la recherche et l'envoi des fichiers."""

    def __init__(self, root):
        self.root = root

    def get_path(self, url):
        # Décoder l'URL et construire le chemin du fichier
        relative = unquote(url.split("?")[0]).lstrip("/")
        path = os.path.realpath(os.path.join(self.root, relative))

        # Empêcher l'accès aux fichiers en dehors du dossier partagé
        if os.path.commonpath([self.root, path]) != self.root:
            return None

        # Vérifier que le fichier existe
        if not os.path.isfile(path):
            return None

        return path

    def send_file(self, client, path):
        # Ouvrir le fichier en mode binaire
        with open(path, "rb") as file:

            # Envoyer le contenu par blocs de 65536 octets
            bloc = file.read(65536)

            while bloc:
                client.sendall(bloc)
                bloc = file.read(65536)


def main():
    # Créer le dossier partagé s'il n'existe pas
    os.makedirs(ROOT, exist_ok=True)

    # Créer et configurer le socket TCP du serveur
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as socketServer:
        socketServer.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        socketServer.bind(("", PORT))
        socketServer.listen()

        print(f"Serveur sur le port {PORT}, dossier : {ROOT}")

        # Attendre les connexions des clients
        while True:
            socketVersClient, address = socketServer.accept()

            try:
                with socketVersClient:
                    # Analyser la requête reçue
                    parser = HttpParser(socketVersClient)
                    request = parser.parse()

                    if request is None:
                        continue

                    response = HttpResponse(socketVersClient)
                    service = FileService(ROOT)

                    # Accepter uniquement les méthodes GET et HEAD
                    if request.method not in ("GET", "HEAD"):
                        response.send_error(405, "Method Not Allowed")
                        continue

                    # Vérifier l'existence et l'accessibilité du fichier
                    path = service.get_path(request.url)

                    if path is None:
                        response.send_error(404, "Not Found")
                        continue

                    # Préparer les en-têtes de la réponse HTTP
                    headers = {
                        "Content-Length": os.path.getsize(path),
                        "Content-Type": mimetypes.guess_type(path)[0]
                                        or "application/octet-stream",
                        "Accept-Ranges": "bytes"
                    }

                    response.send_headers(200, "OK", headers)

                    # Envoyer le fichier uniquement pour une requête GET
                    if request.method == "GET":
                        service.send_file(socketVersClient, path)

            except OSError:
                # Ignorer les erreurs liées à une déconnexion du client
                pass


if __name__ == "__main__":
    main()
