
#!/usr/bin/env python3

import socket
import sys
import os
import mimetypes

from http_parser import ServerHttpParser
from http_response import ServerHttpResponse
from file_service import ServerFileService


ROOT = os.path.realpath("./public-html")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8080


def main():
    """Démarre le serveur HTTP et traite les requêtes GET/HEAD."""

    os.makedirs(ROOT, exist_ok=True)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as socketServer:
        socketServer.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        socketServer.bind(("", PORT))
        socketServer.listen()

        print(f"Serveur sur le port {PORT}, dossier : {ROOT}")

        while True:
            socketVersClient, address = socketServer.accept()

            with socketVersClient:
                response = ServerHttpResponse(socketVersClient)

                try:
                    # 1. Analyse de la requête HTTP
                    parser = ServerHttpParser(socketVersClient)

                    try:
                        request = parser.parse()
                    except (ValueError, UnicodeDecodeError):
                        response.send_error(400, "Bad Request")
                        continue

                    if request is None:
                        response.send_error(400, "Bad Request")
                        continue

                    service = ServerFileService(ROOT)

                    # 2. Vérification de la méthode HTTP
                    if request.method not in ("GET", "HEAD"):
                        response.send_error(405, "Method Not Allowed")
                        continue

                    # 3. Vérification de l'existence du fichier
                    path = service.get_path(request.url)

                    if path is None or not os.path.isfile(path):
                        response.send_error(404, "Not Found")
                        continue

                    # 4. Récupération des informations du fichier
                    taille = os.path.getsize(path)

                    content_type, _ = mimetypes.guess_type(path)

                    if content_type is None:
                        content_type = "application/octet-stream"

                    headers = {
                        "Content-Type": content_type,
                        "Accept-Ranges": "bytes"
                    }

                    # 5. Vérification de l'en-tête Range
                    range_header = request.headers.get("range")

                    if range_header:
                        plage = service.parse_range(range_header, taille)

                        # Plage invalide ou non satisfaisable
                        if plage is None:
                            headers["Content-Range"] = f"bytes */{taille}"
                            response.send_error(
                                416,
                                "Range Not Satisfiable"
                            )
                            continue

                        debut, fin = plage

                        # Vérification supplémentaire des bornes
                        if (
                            taille == 0
                            or debut < 0
                            or fin < debut
                            or fin >= taille
                        ):
                            response.send_error(
                                416,
                                "Range Not Satisfiable"
                            )
                            continue

                        # Réponse partielle
                        code = 206
                        message = "Partial Content"

                        headers["Content-Range"] = (
                            f"bytes {debut}-{fin}/{taille}"
                        )

                    else:
                        # Réponse complète
                        debut = 0
                        fin = taille - 1

                        code = 200
                        message = "OK"

                    # 6. Préparation de la réponse
                    longueur = fin - debut + 1

                    headers["Content-Length"] = longueur

                    response.send_headers(code, message, headers)

                    # 7. Envoi du fichier
                    # HEAD renvoie uniquement les en-têtes
                    if request.method == "GET" and longueur > 0:
                        service.send_file(
                            socketVersClient,
                            path,
                            debut,
                            longueur
                        )

                except OSError:
                    # Déconnexion du client ou erreur réseau
                    pass

                except Exception as erreur:
                    # 500 : erreur interne du serveur
                    print(f"Erreur serveur : {erreur}")

                    try:
                        response.send_error(
                            500,
                            "Internal Server Error"
                        )
                    except OSError:
                        pass


if __name__ == "__main__":
    main()
