#!/usr/bin/env python3

import socket
import sys
import os
import mimetypes

from http_parser import ServerHttpParser
from http_response import ServerHttpResponse
from file_service import ServerFileService


ROOT = os.path.realpath("./public-html")
# Si le port 8080 est déjà utilisé, vous pouvez utiliser un autre port
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8080


def main():
    """Démarre le serveur HTTP et traite les requêtes GET/HEAD des clients."""
    # Créer le dossier partagé s'il n'existe pas
    os.makedirs(ROOT, exist_ok=True)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as socketServer:
        socketServer.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        socketServer.bind(("", PORT))
        socketServer.listen()

        print(f"Serveur sur le port {PORT}, dossier : {ROOT}")
        while True:
            socketVersClient, address = socketServer.accept()

            try:
                with socketVersClient:
                    parser = ServerHttpParser(socketVersClient)
                    request = parser.parse()

                    if request is None:
                        continue

                    response = ServerHttpResponse(socketVersClient)
                    service = ServerFileService(ROOT)

                    # Accepter uniquement les méthodes GET et HEAD
                    if request.method not in ("GET", "HEAD"):
                        response.send_error(405, "Method Not Allowed")
                        continue

                    # Vérifier l'existence et l'accessibilité du fichier
                    path = service.get_path(request.url)

                    if path is None:
                        response.send_error(404, "Not Found")
                        continue

                    # Préparer les en-têtes de la réponse HTTP avec la taille du fichier et le range
                    taille = os.path.getsize(path)

                    headers = {
                    "Content-Type": "application/octet-stream",
                    "Accept-Ranges": "bytes"
                    }

                    range_header = request.headers.get("range")

                    if range_header:
                        plage = service.parse_range(range_header, taille)

                        if plage is None:
                            response.send_error(416, "Range Not Satisfiable")
                            continue

                        debut, fin = plage
                        code, message = 206, "Partial Content"
                    else:
                        debut, fin = 0, taille - 1
                        code, message = 200, "OK"

                    headers["Content-Length"] = fin - debut + 1

                    if range_header:
                        headers["Content-Range"] = f"bytes {debut}-{fin}/{taille}"

                    response.send_headers(code, message, headers)

                    if request.method == "GET":
                        service.send_file(socketVersClient, path, debut, fin - debut + 1)
                        
            except OSError:
                # Ignorer les erreurs liées à une déconnexion du client
                pass


if __name__ == "__main__":
    main()
