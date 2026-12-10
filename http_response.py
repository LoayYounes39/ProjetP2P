
class ClientHttpResponse:
    """Stocke les informations de la réponse HTTP reçue."""

    def __init__(self, status, headers, body):
        """Enregistre le code de statut, les en-têtes et le corps de la réponse."""
        self.status = status
        self.headers = headers
        self.body = body


class ServerHttpResponse:
    """Construit et envoie les réponses HTTP au client."""

    def __init__(self, client):
        """Mémorise le socket du client auquel les réponses sont envoyées."""
        self.client = client

    def send_headers(self, code, message, headers):
        """Construit la ligne de statut et les en-têtes HTTP puis les envoie au client."""
        lignes = [f"HTTP/1.1 {code} {message}"]

        for key, value in headers.items():
            lignes.append(f"{key}: {value}")

        lignes.append("Connection: close")

        reponse = "\r\n".join(lignes) + "\r\n\r\n"
        self.client.sendall(reponse.encode())

    def send_error(self, code, message):
        """Envoie au client une réponse d'erreur HTTP avec un court message texte."""
        body = f"{code} {message}\n".encode()

        headers = {
            "Content-Type": "text/plain",
            "Content-Length": len(body)
        }

        self.send_headers(code, message, headers)
        self.client.sendall(body)
