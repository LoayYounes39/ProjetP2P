import os
from urllib.parse import unquote


class ClientFileService:
    """Enregistre le fichier reçu sur la machine cliente."""

    def __init__(self, filename):
        """Mémorise le nom du fichier dans lequel le contenu sera enregistré."""
        self.filename = filename

    def save(self, content):
        """Écrit le contenu reçu (en octets) dans le fichier local."""
        with open(self.filename, "wb") as file:
            file.write(content)


class ServerFileService:
    """Gère la recherche et l'envoi des fichiers."""

    def __init__(self, root):
        """Mémorise le dossier racine à partir duquel les fichiers sont servis."""
        self.root = root

    def get_path(self, url):
        """Convertit l'URL en chemin de fichier sécurisé, ou retourne None s'il est invalide ou inexistant."""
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
        """Envoie le contenu du fichier au client par blocs de 65536 octets."""
        with open(path, "rb") as file:
            bloc = file.read(65536)

            while bloc:
                client.sendall(bloc)
                bloc = file.read(65536)

    def parse_range(self, header, size):
         """Retourne (debut, fin) inclus pour 'bytes=debut-fin', ou None si invalide."""

        if not header.startswith("bytes="):
            return None
        # Extraire les bornes de la plage
        debut, fin = header[6:].split("-")

        if not debut.isdigit():
            return None

        debut = int(debut)
        fin = min(int(fin), size - 1) if fin else size - 1

        if debut > fin:
            return None

        return debut, fin

    def send_file(self, client, path, debut=0, longueur=None):
    """Envoie longueur octets du fichier à partir de `debut`, par blocs de 65536."""
d
    with open(path, "rb") as file:
        file.seek(debut)
        restant = longueur or os.path.getsize(path) - debut

        while restant > 0:
            bloc = file.read(65536)
            if not bloc:
                break

            client.sendall(bloc)
            restant -= len(bloc)
