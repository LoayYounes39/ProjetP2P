from http_request import ServerHttpRequest
from http_response import ClientHttpResponse


class ClientHttpParser:
    """Reçoit et analyse la réponse HTTP du serveur."""

    def __init__(self, sockClient, head=False):
        """Mémorise le socket client ; head=True si la requête était un HEAD (pas de corps)."""
        self.sock = sockClient
        self.head = head

    def parse(self):
        """Lit la réponse du serveur (en-têtes puis corps) étant donné et retourne un objet ClientHttpResponse."""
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

        status = int(lines[0].split()[1])

        entetes = {}
        for line in lines[1:]:
            cle, valeur = line.split(":", 1)
            entetes[cle.lower()] = valeur.strip()

        longueur = int(entetes.get("content-length", 0))

        if self.head:
            longueur = 0

        while len(body) < longueur:
            bloc = self.sock.recv(4096)

            if not bloc:
                raise ConnectionError("Téléchargement incomplet")

            body += bloc

        return ClientHttpResponse(status, entetes, body[:longueur])


class ServerHttpParser:
    """Reçoit et analyse la requête HTTP du client."""

    def __init__(self, client):
        """Mémorise le socket du client utilisé pour lire la requête."""
        self.client = client

    def parse(self):
        """Lit la requête du client et retourne un objet ServerHttpRequest, ou None si elle est invalide."""
        # Lire les données jusqu'à la fin des en-têtes HTTP
        data = b""

        while b"\r\n\r\n" not in data:
            bloc = self.client.recv(4096)

            if not bloc or len(data) > 65536:
                return None

            data += bloc

        # Séparer la ligne de requête des en-têtes
        lignes = data.split(b"\r\n\r\n")[0].decode(errors="replace").split("\r\n")
        elements = lignes[0].split()

        # Vérifier la présence de la méthode, de l'URL et de la version
        if len(elements) != 3:
            return None

        # Stocker les en-têtes dans un dictionnaire (clés en minuscules)
        entetes = {}
        for ligne in lignes[1:]:
            cle, _, valeur = ligne.partition(":")
            entetes[cle.strip().lower()] = valeur.strip()

        return ServerHttpRequest(elements[0], elements[1], elements[2], entetes)