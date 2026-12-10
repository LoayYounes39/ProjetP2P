from urllib.parse import urlparse


class ClientHttpRequest:
    """Construit et envoie une requête HTTP au serveur."""

    def __init__(self, url):
        """Extrait l'hôte, le port et le chemin depuis l'URL fournie."""
        parsed = urlparse(url)

        self.host = parsed.hostname
        self.port = parsed.port or 80
        self.path = parsed.path or "/"

        # Ajouter les paramètres de l'URL s'ils existent
        if parsed.query:
            self.path += "?" + parsed.query

    def send(self, sockClient, method="GET", debut=None, fin=None):
        """Construit une requête HTTP (GET ou HEAD, avec Range optionnel) et l'envoie au serveur."""
        request = method + " " + self.path + " HTTP/1.1\r\n"
        request += "Host: " + self.host + "\r\n"

        # Demander uniquement une partie du fichier
        if debut is not None and fin is not None:
            request += f"Range: bytes={debut}-{fin}\r\n"

        request += "Connection: close\r\n\r\n"

        sockClient.sendall(request.encode())


class ServerHttpRequest:
    """Stocke les informations de la requête HTTP reçue."""

    def __init__(self, method, url, version, headers=None):
        """Enregistre la méthode, l'URL, la version HTTP et les en-têtes de la requête."""
        self.method = method
        self.url = url
        self.version = version
        self.headers = headers or {}